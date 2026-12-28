import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from email.message import Message
from multiprocessing import get_context
from pathlib import Path
from unittest.mock import patch

from conditional_store import Conflict, etag, publish


def write(root, payload, expected=None, *, authorize=lambda: None, file=False):
    headers = Message()
    if expected is not None:
        headers["If-Match"] = expected
    elif not file:
        headers["If-None-Match"] = "*"
    target = root / ("file" if file else "current")
    try:
        return publish(
            root,
            target,
            {"body": payload, "derived": payload.upper()},
            "body",
            headers,
            authorize,
            create_only=file,
        )
    except Conflict:
        return 412


def race(root, payload, expected, file, barrier):
    barrier.wait(timeout=15)
    return write(root, payload, expected, file=file)


class Conditional(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def read(self):
        folder = self.root / (self.root / "current").read_text()
        body = (folder / "body").read_bytes()
        self.assertEqual((folder / "derived").read_bytes(), body.upper())
        return body

    def test_create_edit_retry(self):
        tag = write(self.root, b"one")
        self.assertEqual(tag, etag(self.read()))
        self.assertEqual(write(self.root, b"other"), 412)
        new = write(self.root, b"two", tag)
        self.assertEqual(new, etag(b"two"))
        self.assertEqual(write(self.root, b"retry", tag), 412)
        self.assertEqual(self.read(), b"two")

    def test_failed_publish_cleanup_retry(self):
        tag = write(self.root, b"one")
        before = set(self.root.iterdir())
        with patch.object(Path, "replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                write(self.root, b"two", tag)
        self.assertEqual(before, set(self.root.iterdir()))
        self.assertEqual(self.read(), b"one")
        self.assertEqual(write(self.root, b"two", tag), etag(self.read()))

    def test_revocation(self):
        def deny():
            raise PermissionError()

        with self.assertRaises(PermissionError):
            write(self.root, b"blocked", authorize=deny)
        self.assertFalse((self.root / "current").exists())
        self.assertEqual(write(self.root, b"allowed"), etag(b"allowed"))

    def test_fail_closed(self):
        for conditions in (
            [],
            [("If-Match", "*")],
            [("If-None-Match", "*")] * 2,
            [("If-Match", etag(b"x")), ("If-None-Match", "*")],
        ):
            headers = Message()
            for name, value in conditions:
                headers[name] = value
            with self.assertRaises(Conflict):
                publish(self.root, self.root / "current", {"body": b"x"}, "body", headers, lambda: None)
        with self.assertRaises(ValueError):
            publish("https://invalid.example", None, {}, "body", Message(), lambda: None)

    def test_shared_workers(self):
        ctx = get_context("spawn")
        with ctx.Manager() as manager, ProcessPoolExecutor(4, mp_context=ctx) as pool:
            for operation in ("create", "edit", "upload"):
                file = operation == "upload"
                match = etag(self.read()) if operation == "edit" else None
                barrier = manager.Barrier(4)
                futures = [
                    pool.submit(race, self.root, (operation + str(n)).encode(), match, file, barrier)
                    for n in range(4)
                ]
                statuses = [f.result(timeout=25) for f in futures]
                self.assertEqual(statuses.count(412), 3)
                actual = (self.root / "file" / "body").read_bytes() if file else self.read()
                self.assertIn(etag(actual), statuses)
                self.assertTrue(actual.startswith(operation.encode()))
        self.assertFalse(list(self.root.glob(".staging-*")))

"""Local pilot only. All writers must share the same POSIX directory and lock."""

import fcntl
import hashlib
import os
import re
import tempfile
from pathlib import Path


class Conflict(Exception):
    pass


def etag(data):
    return '"' + hashlib.sha256(data).hexdigest() + '"'


def publish(
    root,
    pointer,
    files,
    primary,
    headers,
    authorize,
    *,
    draft=None,
    first_only=False,
    scope=None,
    create_only=False,
    mirror=None
):
    """Commit one directory by atomic pointer replacement or create-only rename.

    All paths are server-derived. Read/check after acquiring the lock. No remote
    fallback: these guarantees apply only to this local authoritative store.
    """
    if not isinstance(root, Path) or not root.is_absolute() or not pointer.is_relative_to(root):
        raise ValueError("Local pilot storage required")
    match = headers.get_all("If-Match", [])
    none = headers.get_all("If-None-Match", [])
    if create_only and not none and not match:
        none = ["*"]  # Uppy does not provide a condition. Never overwrite.
    if not (
        (none == ["*"] and not match)
        or (not create_only and not none and len(match) == 1 and re.fullmatch('"[0-9a-f]{64}"', match[0]))
    ):
        raise Conflict
    with (root / ".write.lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        authorize()
        exists = pointer.exists()
        if (first_only or none) and exists:
            raise Conflict
        if match:
            if exists:
                revision = pointer.read_text()
                if not re.fullmatch("[a-f0-9]{32}", revision):
                    raise OSError("Invalid pointer")
                previous = (root / revision / primary).read_bytes()
                if scope:
                    previous = (scope + revision).encode() + previous
            else:
                previous = draft
            if previous is None or match != [etag(previous)]:
                raise Conflict
        with tempfile.TemporaryDirectory(dir=root, prefix=".staging-") as tmp:
            stage = Path(tmp) / "revision"
            stage.mkdir(mode=0o700)
            for name, data in files.items():
                (stage / name).write_bytes(data)
                if (stage / name).read_bytes() != data:
                    raise OSError("Staging readback mismatch")
            tag = etag(files[primary])
            finish = mirror(root, files) if mirror else None
            if create_only:
                stage.rename(pointer)
            else:
                version = os.urandom(16).hex()
                if scope:
                    tag = etag((scope + version).encode() + files[primary])
                next_pointer = Path(tmp) / "next"
                next_pointer.write_text(version)
                stage.rename(root / version)
                try:
                    next_pointer.replace(pointer)
                except OSError:
                    # On local POSIX an unsuccessful replace leaves current intact.
                    (root / version).rename(stage)
                    raise
            if finish:
                finish()
            return tag

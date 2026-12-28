"""Offline validation fixture only. No real credentials, accounts or resources."""

import hashlib
import json
import queue
import re
import sys
import threading
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hs_s3_auth/api"))
from sigv4 import verify_signature_v4  # noqa: E402 - requires the isolated schema or helper path

RID = "a" * 32
BUCKET = "fixture"
KEY = RID + "/.hsmetadata/user_metadata.json"
PATH = "/" + BUCKET + "/" + KEY


def client(url, name):
    return boto3.client(
        "s3",
        endpoint_url=url,
        region_name="us-east-1",
        aws_access_key_id=name,
        aws_secret_access_key="fixture-" + name,
        config=Config(
            signature_version="s3v4",
            proxies={},
            retries={"max_attempts": 0},
            s3={"addressing_style": "path", "payload_signing_enabled": True},
        ),
    )


@contextmanager
def local(handler):
    with HTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, args=(0.05,))
        thread.start()
        try:
            yield server, "http://127.0.0.1:" + str(server.server_port)
        finally:
            server.shutdown()
            thread.join()


class Request(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, code="", body=b"", tag=None):
        if code:
            body = f"<Error><Code>{code}</Code></Error>".encode()
        self.send_response(status)
        if tag:
            self.send_header("ETag", tag)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_object(self):
        if (
            self.path != PATH
            or self.headers.get("x-amz-copy-source")
            or self.headers.get("Transfer-Encoding")
        ):
            return self.reply(403, "AccessDenied")
        size = self.headers.get("Content-Length", "0")
        if not size.isdigit() or len(size) > 6 or int(size) > 65536:
            return self.reply(400, "InvalidArgument")
        body = self.rfile.read(int(size))
        match = re.fullmatch(
            r"AWS4-HMAC-SHA256 Credential=([^/]+)/(\d{8})/us-east-1/s3/aws4_request, "
            r"SignedHeaders=([^,]+), Signature=([a-f0-9]{64})",
            self.headers.get("Authorization", ""),
        )
        if not match or match[1] not in self.accounts:
            return self.reply(403, "AccessDenied")
        name, date, signed, signature = match.groups()
        auth = dict(date=date, region="us-east-1", service="s3", signed_headers=signed, signature=signature)
        digest = hashlib.sha256(body).hexdigest()
        if not verify_signature_v4(
            self.command, PATH, dict(self.headers), {}, digest, "fixture-" + name, auth
        ):
            return self.reply(403, "SignatureDoesNotMatch")
        self.authorized(name, body)

    do_GET = do_PUT = handle_object


class Upstream(Request):
    accounts = {"alice:local"}

    def authorized(self, name, body):
        state = self.server
        if state.fail_read and self.command == "GET":
            state.fail_read = False
            return self.reply(503, "SlowDown")
        if state.deny:
            return self.reply(403, "AccessDenied")
        if self.command == "GET":
            if not state.version:
                return self.reply(404, "NoSuchKey")
            return self.reply(200, body=state.data, tag=state.tag)
        if state.version:
            valid = self.headers.get("If-Match") == state.tag
        else:
            valid = self.headers.get("If-None-Match") == "*"
        if not valid:
            return self.reply(412, "PreconditionFailed")
        state.data = body
        state.version += 1
        state.tag = f'"fixture-{state.version}"'
        self.reply(200, tag=state.tag)


def fields(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate field")
    return dict(pairs)


class Pilot(Request):
    # Mock validated OIDC claims and permission/json/ response. No token exchange.
    accounts = {"author": {"preferred_username": "Alice"}, "reader": {"preferred_username": "Bob"}}
    permissions = {"alice": {"permission": "edit"}, "bob": {"permission": "none"}}

    def authorized(self, name, body):
        user = self.accounts[name]["preferred_username"].casefold()
        if self.permissions[user]["permission"] not in {"owner", "edit"}:
            return self.reply(403, "AccessDenied")
        upstream = self.server.delegates[user]
        try:
            if self.command == "GET":
                result = upstream.get_object(Bucket=BUCKET, Key=KEY)
                return self.reply(200, body=result["Body"].read(), tag=result["ETag"])
            try:
                doc = json.loads(body.decode(), object_pairs_hook=fields)
                if (
                    not isinstance(doc, dict)
                    or set(doc) != {"title"}
                    or not isinstance(doc["title"], str)
                    or not doc["title"].strip()
                ):
                    raise ValueError("expected only a nonempty title")
            except ValueError:
                return self.reply(400, "InvalidArgument")
            match = self.headers.get("If-Match")
            create = self.headers.get("If-None-Match")
            if match and not create and match != "*":
                condition = {"IfMatch": match}
            elif create == "*" and not match:
                condition = {"IfNoneMatch": "*"}
            else:
                return self.reply(400, "InvalidArgument")
            result = upstream.put_object(Bucket=BUCKET, Key=KEY, Body=body, **condition)
        except ClientError as exc:
            return self.reply(
                exc.response["ResponseMetadata"]["HTTPStatusCode"], exc.response["Error"]["Code"]
            )
        tag = result["ETag"]
        self.server.events.put((KEY, tag))
        self.reply(200, tag=tag)


class Merge:
    def __init__(self, upstream, events):
        self.upstream, self.events = upstream, events
        self.done = set()
        self.current = None
        self.retries = 0

    def run(self):
        while (event := self.events.get()) is not None:
            try:
                if event in self.done:
                    continue
                result = self.upstream.get_object(Bucket=BUCKET, Key=event[0])
                data = result["Body"].read()
                if result["ETag"] == event[1]:
                    self.current = {
                        "resource_id": RID,
                        "source": event[1],
                        "title": json.loads(data)["title"],
                    }
                    self.done.add(event)
            except ClientError as exc:
                if exc.response["ResponseMetadata"]["HTTPStatusCode"] >= 500 and not self.retries:
                    self.retries += 1
                    self.events.put(event)
                else:
                    raise
            finally:
                self.events.task_done()


class RoundTrip(unittest.TestCase):
    def test_proxy(self):
        with local(Upstream) as (store, origin), local(Pilot) as (proxy, url):
            store.version = 0
            store.deny = store.fail_read = False
            upstream = client(origin, "alice:local")
            proxy.delegates = {"alice": upstream}
            proxy.events = queue.Queue()
            author, reader = client(url, "author"), client(url, "reader")
            obj = dict(Bucket=BUCKET, Key=KEY)
            original = b'{"title":"first"}'
            tag = author.put_object(**obj, Body=original, IfNoneMatch="*")["ETag"]
            self.assertEqual(proxy.events.qsize(), 1)
            for who, key, body, condition, denied, code in [
                (author, KEY, b"{", tag, False, "InvalidArgument"),
                (author, KEY, b'{"title":1}', tag, False, "InvalidArgument"),
                (author, KEY, b'{"title":"x","owner":"me"}', tag, False, "InvalidArgument"),
                (reader, KEY, original, tag, False, "AccessDenied"),
                (author, KEY.replace("user_", "system_"), original, tag, False, "AccessDenied"),
                (author, KEY, original, '"old"', False, "PreconditionFailed"),
                (author, KEY, original, tag, True, "AccessDenied"),
            ]:
                store.deny = denied
                with self.assertRaises(ClientError) as error:
                    who.put_object(Bucket=BUCKET, Key=key, Body=body, IfMatch=condition)
                self.assertEqual(error.exception.response["Error"]["Code"], code)
                store.deny = False
                self.assertEqual(author.get_object(**obj)["Body"].read(), original)
                self.assertEqual((store.version, proxy.events.qsize()), (1, 1))

            merge = Merge(upstream, proxy.events)
            store.fail_read = True
            proxy.events.put((KEY, tag))
            worker = threading.Thread(target=merge.run, daemon=True)
            worker.start()
            proxy.events.join()
            self.assertEqual((merge.current["title"], merge.retries, len(merge.done)), ("first", 1, 1))
            new = author.put_object(**obj, Body=b'{"title":"second"}', IfMatch=tag)["ETag"]
            proxy.events.join()
            proxy.events.put(None)
            worker.join(2)
            self.assertFalse(worker.is_alive())
            self.assertEqual(merge.current, {"resource_id": RID, "title": "second", "source": new})
            self.assertEqual(len(merge.done), 2)
            print("7 rejected writes preserved revision 1. One retry, duplicate suppressed.", merge.current)


if __name__ == "__main__":
    unittest.main(verbosity=2)

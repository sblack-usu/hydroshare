"""Loopback-only Vue host and mock session bridge to the signed pilot."""

import json
import os
from atlas_local import Atlas
import io
import queue
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from http.server import SimpleHTTPRequestHandler, HTTPServer
from botocore.stub import Stubber
from botocore.exceptions import ClientError
from check import RID, KEY, BUCKET, Pilot, Upstream, local, client
from reference import Reference

DIST = Path(__file__).resolve().parents[1] / "discovery-atlas/frontend/dist"
ORIGIN = "http://127.0.0.1:18761"
ROOT = f"/fixture/{RID}/"
AUTHORED = "/" + BUCKET + "/" + KEY
MANIFEST = ROOT + ".hsmetadata/references.json"
CANONICAL = ROOT + ".hsjsonld/dataset_metadata.json"
TARGET = dict(Bucket=BUCKET, Key=KEY)


def register(title):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "one.tif"
        subprocess.run(
            [
                "gdal_create",
                "-of",
                "GTiff",
                "-outsize",
                "2",
                "2",
                "-a_srs",
                "EPSG:4326",
                "-a_ullr",
                "-112",
                "42",
                "-111",
                "41",
                "-burn",
                "7",
                str(path),
            ],
            check=True,
        )
        data = path.read_bytes()
    source = client("http://127.0.0.1:1", "reader")
    app = Reference(RID, source, lambda rid: "owner", lambda: True)
    with Stubber(source) as stub:
        key = "demo/one.tif"
        stub.add_response(
            "list_objects_v2", {"Contents": [{"Key": key}]}, {"Bucket": "fixture", "Prefix": "demo/"}
        )
        stub.add_response(
            "get_object", {"Body": io.BytesIO(data), "VersionId": "1"}, {"Bucket": "fixture", "Key": key}
        )
        app.register(title, prefix="demo/")
        stub.assert_no_pending_responses()
    return app


class Browser(SimpleHTTPRequestHandler):
    def __init__(self, *args):
        super().__init__(*args, directory=str(DIST))

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            (
                "default-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src '"
                "self' 'unsafe-eval'; connect-src 'self'"
            ),
        )
        super().end_headers()

    def send(self, data, status=200, tag=None):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/xml" if status >= 400 else "application/json")
        self.send_header("Content-Length", str(len(body)))
        if tag:
            self.send_header("ETag", tag)
        if self.path == "/csrf-cookie/":
            self.send_header("Set-Cookie", "csrftoken=localfixture; SameSite=Strict; Path=/")
        self.end_headers()
        self.wfile.write(body)

    def error(self, status=403, code="AccessDenied"):
        self.send(f"<Error><Code>{code}</Code></Error>".encode(), status)

    def do_GET(self):
        url = urlsplit(self.path)
        path = url.path
        if path in ["/", "/resource-v2/" + RID]:
            self.path = "/index.html"
            return super().do_GET()
        if path.startswith("/assets/") or path == "/favicon.png":
            return super().do_GET()
        if path == "/hsapi/userInfo/":
            return self.send({"username": "fixture"})
        if path == "/csrf-cookie/":
            return self.send({})
        if path == f"/hsapi/resource/s3/{RID}/":
            return self.send({"bucket": "fixture", "prefix": RID + "/data/contents/", "zone": "local"})
        if path == AUTHORED:
            obj = author.get_object(**TARGET)
            return self.send(obj["Body"].read(), tag=obj["ETag"])
        if path == CANONICAL:
            return self.send(
                self.server.app.landing()
                if self.server.app
                else {
                    "@context": "https://schema.org",
                    "@type": "Dataset",
                    "@id": "urn:hydroshare:" + RID,
                    "name": self.server.title,
                    "hasPart": [],
                }
            )
        if path == "/pilot-search":
            app = self.server.app
            query = parse_qs(url.query).get("q", [""])[0]
            ids, facets = (atlas.search(app, query) if atlas else app.search(query)) if app else ([], {})
            return self.send(
                dict(
                    ids=ids,
                    facets=facets,
                    engine="Atlas Local" if atlas else "In memory",
                    title=self.server.title if ids else "",
                )
            )
        return self.error()

    def do_PUT(self):
        url = urlsplit(self.path)
        size = int(self.headers.get("Content-Length", "0"))
        if (
            self.headers.get("Origin") != ORIGIN
            or self.headers.get("x-csrftoken") != "localfixture"
            or self.headers.get("x-amz-copy-source")
            or not 0 < size <= 65536
            or url.query not in ("", "x-id=PutObject")
        ):
            return self.error()
        body = self.rfile.read(size)
        if url.path == MANIFEST:
            if self.server.app or self.headers.get("If-None-Match") != "*":
                return self.error(412, "PreconditionFailed")
            try:
                if json.loads(body) != {"connection": "fixture", "prefix": "demo/"}:
                    raise ValueError
            except ValueError:
                return self.error(400, "InvalidArgument")
            self.server.app = register(self.server.title)
            if atlas:
                atlas.index(self.server.app)
            return self.send(b"", tag='"manifest1"')
        if url.path != AUTHORED:
            return self.error()
        try:
            result = author.put_object(**TARGET, Body=body, IfMatch=self.headers.get("If-Match", ""))
        except ClientError as exc:
            return self.error(
                exc.response["ResponseMetadata"]["HTTPStatusCode"], exc.response["Error"]["Code"]
            )
        key, tag = proxy.events.get_nowait()
        assert (key, tag) == (KEY, result["ETag"])
        self.server.title = json.loads(author.get_object(**TARGET)["Body"].read())["title"]
        app = self.server.app
        if app:
            app.canonical["name"] = self.server.title
            app.index[RID] = json.dumps(app.canonical)
            if atlas:
                atlas.index(app)
        self.send(b"", tag=tag)


if __name__ == "__main__":
    atlas = Atlas(os.environ["PILOT_ATLAS"]) if os.getenv("PILOT_ATLAS") else None
    with local(Upstream) as (store, origin), local(Pilot) as (proxy, url):
        store.version = 0
        store.deny = store.fail_read = False
        proxy.delegates = {"alice": client(origin, "alice:local")}
        proxy.events = queue.Queue()
        author = client(url, "author")
        author.put_object(**TARGET, Body=b'{"title":"Watershed"}', IfNoneMatch="*")
        proxy.events.get_nowait()
        with HTTPServer(("127.0.0.1", 18761), Browser) as host:
            host.app = None
            host.title = "Watershed"
            print(ORIGIN + "/resource-v2/" + RID, flush=True)
            try:
                host.serve_forever()
            except KeyboardInterrupt:
                pass

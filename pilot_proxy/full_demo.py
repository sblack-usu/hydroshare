"""Full resource-v2 fixture. Local generated data and simulated identity only."""

import io
import json
import os
import queue
import subprocess
import tempfile
from datetime import datetime, timezone
from http.server import HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from xml.sax.saxutils import escape

from botocore.exceptions import ClientError
from botocore.stub import Stubber
from browser_demo import Browser, AUTHORED, CANONICAL, TARGET, DIST
from check import RID, Pilot, Upstream, fields, client, local
from reference import Reference
from full_discovery import ResourceIndex, discover

FRONT = DIST.parent
PORT = 18763 if os.getenv("PILOT_SEPARATE") == "1" else 18762
ORIGIN = f"http://127.0.0.1:{PORT}"
PAGE = "/resource-v2/" + RID
PREFIX = RID + "/data/contents/"
SCHEMA = json.loads(
    (FRONT / "../../hs_cloudnative_schemas/schema/json_schemas/resource_edit_schema.json").read_text()
)
BASE = {
    "name": "Watershed",
    "description": "A local hydrology study with a read-only GeoTIFF reference.",
    "creator": [{"@type": "Person", "name": "Rivera, Sam"}],
    "keywords": ["hydrology", "watershed"],
    "license": {
        k: v["default"]
        for k, v in SCHEMA["definitions"]["CCBYLicense"]["properties"].items()
        if "default" in v
    },
}
SYSTEM = {
    "@type": "Dataset",
    "@context": "https://schema.org",
    "identifier": ["/resource/" + RID + "/"],
    "additionalType": "CompositeResource",
    "url": "https://fixture.test" + PAGE,
    "provider": {"@type": "Organization", "name": "HydroShare"},
    "creativeWorkStatus": {"name": "Private", "description": "Local fixture"},
    "dateCreated": "2026-01-01T00:00:00Z",
}


class SchemaPilot(Pilot):
    def authorized(self, name, body):
        if self.command == "GET":
            return super().authorized(name, body)
        if self.permissions[self.accounts[name]["preferred_username"].lower()]["permission"] != "edit":
            return self.reply(403, "AccessDenied")
        match = self.headers.get("If-Match")
        create = self.headers.get("If-None-Match")
        if not ((match and match != "*" and not create) or (create == "*" and not match)):
            return self.reply(400, "InvalidArgument")
        try:
            doc = json.loads(body.decode(), object_pairs_hook=fields)
            if not isinstance(doc, dict) or not isinstance(doc.get("name"), str) or not doc["name"].strip():
                raise ValueError
            if any(
                k not in SCHEMA["properties"]
                or SCHEMA["properties"][k].get("readOnly")
                or k == "spatialCoverage"
                for k in doc
            ):
                return self.reply(403, "AccessDenied")
            validation = subprocess.run(
                ["node", "pilot-validate.cjs"],
                cwd=FRONT,
                input=json.dumps({**doc, **SYSTEM}),
                text=True,
                timeout=8,
            )
            if validation.returncode:
                raise ValueError
        except ValueError:
            return self.reply(400, "InvalidArgument")
        condition = {"IfMatch": match} if match else {"IfNoneMatch": "*"}
        try:
            result = self.server.delegates["alice"].put_object(**TARGET, Body=body, **condition)
        except ClientError as err:
            return self.reply(
                err.response["ResponseMetadata"]["HTTPStatusCode"], err.response["Error"]["Code"]
            )
        self.server.events.put(result["ETag"])
        self.reply(200, tag=result["ETag"])


def fixture():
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
        raster = path.read_bytes()
    s3 = client("http://127.0.0.1:1", "reader")
    app = Reference(RID, s3, lambda rid: "owner", lambda: True)
    with Stubber(s3) as stub:
        key = "demo/one.tif"
        stub.add_response(
            "list_objects_v2", {"Contents": [{"Key": key}]}, {"Bucket": "fixture", "Prefix": "demo/"}
        )
        stub.add_response(
            "get_object", {"Body": io.BytesIO(raster), "VersionId": "1"}, {"Bucket": "fixture", "Key": key}
        )
        app.register(BASE["name"], prefix="demo/")
        stub.assert_no_pending_responses()
    return app, raster


def promote():
    tag = proxy.events.get_nowait()
    obj = author.get_object(**TARGET)
    assert obj["ETag"] == tag
    authored = json.loads(obj["Body"].read())
    part = extracted["hasPart"][0]
    w, s, e, n = part["bounds"]
    summary = f'{part["name"]} · {part["width"]} × {part["height"]} pixels · WGS84 bounds {w}, {s}, {e}, {n}'
    files["README.md"] = (
        "# Referenced raster\n\n"
        + summary
        + "\n\nRead-only S3 fixture. Source revision "
        + part["identifier"]
    ).encode()
    files["extent.txt"] = summary.encode()
    app.canonical = {
        **extracted,
        **authored,
        **SYSTEM,
        "dateModified": datetime.now(timezone.utc).isoformat(),
        "spatialCoverage": {
            "@type": "Place",
            "name": "Referenced raster footprint",
            "geo": {"@type": "GeoShape", "box": f"{n} {e} {s} {w}"},
        },
    }
    app.canonical.setdefault("contributor", [])
    app.index[RID] = json.dumps(app.canonical)
    if atlas:
        atlas.index(app)


class Full(Browser):
    def translate_path(self, path):
        self.directory = str(FRONT / ("dist-separate" if PORT == 18763 else "dist-full"))
        return super().translate_path(path)

    def raw(self, data, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlsplit(self.path)
        path = url.path
        if path in (PAGE, PAGE + "/", PAGE + "/edit", PAGE + "/edit/", "/"):
            self.path = "/index.html"
            return super(Browser, self).do_GET()
        if path == "/static/static/img/cc-badges/CC-BY.png":
            return self.raw((FRONT / "../../theme/static/img/cc-badges/CC-BY.png").read_bytes(), "image/png")
        if path == CANONICAL:
            return self.send(app.landing())
        if path == AUTHORED:
            obj = author.get_object(**TARGET)
            return self.send(obj["Body"].read(), tag=obj["ETag"])
        if path in ("/hsapi/discovery-atlas/search", "/hsapi/discovery-atlas/typeahead"):
            return self.send(discover(app, atlas, parse_qs(url.query), path.endswith("typeahead")))
        if path == "/pilot-search":
            return self.error()
        if path.startswith("/img/"):
            return super(Browser, self).do_GET()
        if path.rstrip("/") == "/fixture":
            query = parse_qs(url.query)
            if query.get("prefix") != [PREFIX] or query.get("list-type") != ["2"]:
                return self.error()
            rows = "".join(
                f"<Contents><Key>{escape(PREFIX + k)}</Key><Size>{len(v)}</Size></Contents>"
                for k, v in files.items()
            )
            return self.raw(
                (
                    f'<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">'
                    f"<Name>fixture</Name><Prefix>{PREFIX}</Prefix>"
                    f"<IsTruncated>false</IsTruncated>{rows}</ListBucketResult>"
                ).encode(),
                "application/xml",
            )
        if path.startswith("/fixture/" + PREFIX):
            name = path.split("/")[-1]
            if path != "/fixture/" + PREFIX + name or name not in files:
                return self.error()
            return self.raw(
                files[name], "image/tiff" if name.endswith(".tif") else "text/plain; charset=utf-8"
            )
        return super().do_GET()

    def do_PUT(self):
        url = urlsplit(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        if (
            url.path != AUTHORED
            or url.query not in ("", "x-id=PutObject")
            or not 0 < length <= 65536
            or self.headers.get("Origin") != ORIGIN
            or self.headers.get("x-csrftoken") != "localfixture"
            or self.headers.get("x-amz-copy-source")
            or self.headers.get("If-None-Match")
        ):
            return self.error()
        try:
            result = author.put_object(
                **TARGET, Body=self.rfile.read(length), IfMatch=self.headers.get("If-Match", "")
            )
        except ClientError as err:
            return self.error(
                err.response["ResponseMetadata"]["HTTPStatusCode"], err.response["Error"]["Code"]
            )
        promote()
        self.send(b"", tag=result["ETag"])


if __name__ == "__main__":
    atlas = ResourceIndex(os.environ["PILOT_ATLAS"]) if os.getenv("PILOT_ATLAS") else None
    app, raster = fixture()
    extracted = app.canonical
    files = {"file-0.tif": raster}
    with local(Upstream) as (store, origin), local(SchemaPilot) as (proxy, url):
        store.version = 0
        store.deny = store.fail_read = False
        proxy.delegates = {"alice": client(origin, "alice:local")}
        proxy.events = queue.Queue()
        author = client(url, "author")
        author.put_object(**TARGET, Body=json.dumps(BASE).encode(), IfNoneMatch="*")
        promote()
        with HTTPServer(("127.0.0.1", PORT), Full) as host:
            print(ORIGIN + PAGE, flush=True)
            try:
                host.serve_forever()
            except KeyboardInterrupt:
                pass

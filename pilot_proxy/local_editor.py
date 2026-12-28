"""Single-process local metadata overlay. No upstream object requests."""

from socketserver import ThreadingMixIn
from threading import RLock
from beta_login import LoginServer
from contextlib import nullcontext
from spatial import normalize, merge_files
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from urllib.parse import urlsplit, parse_qs
from beta_page import private
from conditional_store import publish, Conflict, etag
from full_discovery import ResourceIndex, discover
import time
from beta_page import Page, DIST, BETA, require

FRONT = DIST.parent
SCHEMA = (FRONT / "../../hs_cloudnative_schemas/schema/json_schemas/resource_edit_schema.json").read_bytes()
FIELDS = {k for k, v in json.loads(SCHEMA)["properties"].items() if not v.get("readOnly")}


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError
    return dict(pairs)


class PilotServer(ThreadingMixIn, LoginServer):
    # A socket opened speculatively by a browser must not block requests.
    # Keep the previous serialized mutation and session handling.
    daemon_threads = False
    request_queue_size = 32


class Editor(Page):
    serial = RLock()

    def send_response(self, code, message=None):
        self.trace_status = code
        return super().send_response(code, message)

    dist = FRONT / "dist-file-details"
    extra = ""

    def process(self):
        path = urlsplit(self.path).path
        listing = self.command == "GET" and path.rstrip("/") == "/pilot-owned"
        stage = (
            "resources"
            if path == "/pilot-resources"
            else (
                "download"
                if path.startswith("/pilot-owned/") and "/data/contents/" in path and self.command == "GET"
                else (
                    "list"
                    if listing
                    else (
                        "metadata"
                        if path.startswith("/pilot-owned/")
                        and path.endswith(("/dataset_metadata.json", "/user_metadata.json"))
                        else None
                    )
                )
            )
        )
        self.trace_stage = "route"
        self.metrics = {}
        start = time.monotonic()
        try:
            with nullcontext() if listing else self.serial:
                return self.handle_pilot()
        finally:
            if stage:
                self.metrics.update(
                    ms=int((time.monotonic() - start) * 1000),
                    http=getattr(self, "trace_status", 0),
                    issued=int("account_issued" in getattr(self, "inventory_steps", [])),
                    revoked=int("account_deleted" in getattr(self, "inventory_steps", [])),
                )
                print(
                    "pilot_read",
                    stage,
                    self.trace_stage,
                    json.dumps(self.metrics, sort_keys=True),
                    flush=True,
                )

    def handle_pilot(self):
        if urlsplit(self.path).path in ("/check-storage", "/open"):
            return self.reply(403, "Legacy storage actions are disabled.")
        if getattr(self.server, "home", False):
            from owned import dispatch

            try:
                if dispatch(self):
                    return
            except Exception:
                return self.reply(403, "Resource unavailable. Verify ownership and refresh.")
        return super().process()

    do_GET = do_POST = do_PUT = process

    def result(self, code, data, tag=None):
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", "application/xml" if code >= 400 else "application/json")
        if tag:
            self.send_header("ETag", tag)
        self.end_headers()
        self.wfile.write(data if code < 400 else b"<Error><Code>" + data + b"</Code></Error>")
        return True

    def landing(self):
        sid, rid, _ = self.server.fixture
        token, deadline = self.server.sessions[sid]
        private(self.server.provider, token, rid)
        require(time.time() < deadline)
        return self.document

    def mirror(self, root, files):
        if getattr(self.server, "remote", None):
            from remote_store import prepare

            try:
                self.inventory_steps = []
                return prepare(self, root, files)
            except Conflict:
                raise
            except Exception:
                raise OSError("Remote verification incomplete") from None

    def check_write(self):
        if getattr(self, "owned", None):
            from owned import access, source

            sid, rid, _ = self.owned
            api = self.server.provider
            token, deadline = self.server.sessions[sid]
            sys, status, editable = access(api, token, rid, deadline)
            require(editable)
            if self.snapshot and source(api, token, rid, sys, status)[1] != self.snapshot:
                raise Conflict
            return
        sid, rid, _ = self.server.fixture
        token, deadline = self.server.sessions[sid]
        require(time.time() < deadline)
        from owned import access

        require(access(self.server.provider, token, rid, deadline)[2])

    def objects(self, path, rid, loc):
        try:
            return self._objects(path, rid, loc)
        except Conflict:
            return self.result(412, b"PreconditionFailed")
        except PermissionError:
            return self.result(403, b"AccessDenied")
        except OSError:
            return self.result(503, b"ServiceUnavailable")

    def _objects(self, path, rid, loc):
        if path == "/static/static/img/cc-badges/CC-BY.png" and self.command == "GET":
            self.serve((FRONT / "../../theme/static/img/cc-badges/CC-BY.png").read_bytes(), "image/png")
            return True
        prefix = "/" + loc["bucket"] + "/" + rid + "/"
        authored = prefix + ".hsmetadata/user_metadata.json"
        canonical = prefix + ".hsjsonld/dataset_metadata.json"
        search = (
            path in ("/hsapi/discovery-atlas/search", "/hsapi/discovery-atlas/typeahead")
            and self.command == "GET"
        )
        root = self.server.overlay / rid
        owned = getattr(self, "owned", None)
        if not owned:
            root.mkdir(mode=0o700, exist_ok=True)
        from pilot_files import contents, parts

        if not search and path not in (authored, canonical):
            return contents(self, path, rid, loc["bucket"], root)
        current = root / "current"
        system = {
            "@id": "urn:hydroshare:" + rid,
            "@context": "https://schema.org",
            "@type": "Dataset",
            "additionalType": "CompositeResource",
            "provider": {"@type": "Organization", "name": "HydroShare"},
            "identifier": ["/resource/" + rid + "/"],
            "url": BETA + "/resource/" + rid + "/",
            "creativeWorkStatus": {"name": "Private", "description": "Private beta resource"},
        }
        draft = self.imported if owned else self.server.draft
        if owned:
            if current.exists():
                old = json.loads((root / current.read_text() / "dataset_metadata.json").read_bytes())
                # Extracted media are merged after validating the editable document.
                old["hasPart"] = [
                    item for item in old.get("hasPart", []) if item.get("@type") != "MediaObject"
                ]
                system.update({k: old[k] for k in ("isPartOf", "hasPart", "creativeWorkStatus") if k in old})
            else:
                system.update(self.legacy_system)
        if current.exists():
            started = time.monotonic()
            version = root / current.read_text()
            body = (version / "user_metadata.json").read_bytes()
            merged = (version / "dataset_metadata.json").read_bytes()
            self.metrics["cache_ms"] = int((time.monotonic() - started) * 1000)
        else:
            body = json.dumps(draft).encode()
            merged = json.dumps({**draft, **system}).encode()
        if owned and self.local and self.command == "GET" and path == canonical:
            merged = (root / "local/dataset_metadata.json").read_bytes()
        if not owned and self.command == "GET" and (search or path == canonical):
            merged = json.dumps(merge_files(json.loads(merged), parts(root))).encode()
        if search:
            self.document = json.loads(merged)
            for key in ("creator", "contributor", "keywords", "hasPart"):
                self.document.setdefault(key, [])
            atlas = self.server.atlas
            revision = atlas.revision(self.document)
            if getattr(self.server, "indexed", None) != revision:
                atlas.index(self)
                self.server.indexed = revision
            hits = discover(self, atlas, parse_qs(urlsplit(self.path).query), path.endswith("typeahead"))
            from owned import extra_hits

            hits.extend(
                extra_hits(
                    self.server,
                    self.server.fixture[0],
                    parse_qs(urlsplit(self.path).query),
                    path.endswith("typeahead"),
                )
            )
            self.landing()
            self.serve(hits)
            return True
        # Bind the first If-Match to the entire legacy snapshot and resource.
        initial = (rid + self.snapshot).encode() if owned and self.snapshot else json.dumps(draft).encode()
        tag = etag(initial if owned and self.snapshot else body)
        if owned and not self.snapshot:
            tag = etag((rid + version.name).encode() + body)
        if self.command == "GET":
            return self.result(200, body, tag) if path == authored else self.result(200, merged)
        if (
            path != authored
            or self.headers.get("Origin") != self.server.origin
            or urlsplit(self.path).query not in ("", "x-id=PutObject")
            or len(self.headers.get_all("Content-Length", [])) != 1
            or self.headers.get("x-amz-copy-source")
            or self.headers.get("Transfer-Encoding")
        ):
            return self.result(403, b"AccessDenied")
        upload = getattr(self, "file_upload", None)
        if owned and self.headers.get_all("x-amz-meta-pilot-initialize"):
            return self.result(403, b"AccessDenied")
        conditions = self.headers
        if upload:
            from email.message import Message

            if self.headers.get_all("X-Pilot-Revision") != [tag]:
                return self.result(412, b"PreconditionFailed")
            conditions = Message()
            conditions["If-Match"] = tag
        if (
            owned
            and not upload
            and (self.headers.get_all("If-None-Match") or self.headers.get_all("If-Match") != [tag])
        ):
            return self.result(412, b"PreconditionFailed")
        if not self.headers.get_all("If-None-Match") and self.headers.get_all("If-Match") != [tag]:
            return self.result(412, b"PreconditionFailed")
        try:
            size = len(body) if upload else int(self.headers["Content-Length"])
            if not 0 < size <= 65536:
                raise ValueError
            raw = body if upload else self.rfile.read(size)
            if owned and self.headers.get_all("x-amz-meta-pilot-initialize") and raw != body:
                return self.result(412, b"PreconditionFailed")
            doc = json.loads(raw.decode(), object_pairs_hook=unique)
            if (
                len(raw) != size
                or not isinstance(doc, dict)
                or not isinstance(doc.get("name"), str)
                or not doc["name"].strip()
            ):
                raise ValueError
            if set(doc) - FIELDS:
                return self.result(403, b"AccessDenied")
            stamp = datetime.now(timezone.utc).isoformat()
            merged = json.dumps({**normalize(doc), **system, "dateModified": stamp}, allow_nan=False).encode()
            valid = subprocess.run(
                [
                    "node",
                    "-e",
                    (
                        "const a=new (require('ajv'))({strict:false,$data:true});require('ajv-formats')"
                        "(a);const [s,d]=JSON.parse(require('fs').readFileSync(0,'utf8'));if(!a.validat"
                        "e(s,d)){console.log(a.errors.map(e=>[e.instancePath,e.keyword]));process.exitC"
                        "ode=1}"
                    ),
                ],
                input=b"[" + SCHEMA + b"," + merged + b"]",
                cwd=FRONT,
                timeout=8,
                capture_output=True,
            )
            if valid.returncode:
                raise ValueError
        except (ValueError, TypeError):
            return self.result(400, b"InvalidArgument")
        provenance = dict(
            spatial_source="authored" if "spatialCoverage" in doc else "unset",
            resource=rid,
            actor="sblack",
            time=stamp,
            schema_sha256=hashlib.sha256(SCHEMA).hexdigest(),
            authored_sha256=hashlib.sha256(raw).hexdigest(),
            previous=None if not upload and self.headers.get_all("If-None-Match") else tag,
            system_fields=list(system) + ["dateModified"],
        )
        if owned:
            before = json.loads(body)
            provenance.update(
                origin="legacy" if self.snapshot else "pilot",
                legacy_sha256=self.snapshot,
                changed_fields=sorted(k for k in set(before) | set(doc) if before.get(k) != doc.get(k)),
                imported_fields=sorted(before) if self.snapshot else [],
                derived_fields=[],
            )
            root.mkdir(mode=0o700, exist_ok=True)
        files = {
            "user_metadata.json": raw,
            "dataset_metadata.json": merged,
            "provenance.json": json.dumps(provenance).encode(),
        }
        if owned:
            from owned_files import initial_inventory

            facts = initial_inventory(self, rid) if self.snapshot else []
            if self.local and self.baseline != json.loads((root / "local/inventory.json").read_bytes()):
                raise Conflict
            if not self.snapshot and (version / "extracted.json").exists():
                facts = json.loads((version / "extracted.json").read_bytes())
            elif not self.snapshot:
                facts = parts(root)
            if upload:
                from raster_jobs import mark

                facts.extend(mark([upload[1]]))
            if self.local and self.snapshot and self.baseline:
                from raster_jobs import mark

                mark(facts, json.loads((root / "local/extracted.json").read_bytes()))
            files["extracted.json"] = json.dumps(facts).encode()
            if facts:
                canonical = json.loads(merged)
                links = [p for p in canonical.get("hasPart", []) if p.get("@type") != "MediaObject"]
                canonical = merge_files(canonical, links + facts)
                files["dataset_metadata.json"] = json.dumps(canonical).encode()
                provenance["derived_fields"] = ["hasPart"]
                files["provenance.json"] = json.dumps(provenance).encode()
        saved = publish(
            root,
            current,
            files,
            "user_metadata.json",
            conditions,
            self.check_write,
            draft=initial,
            scope=rid if owned else None,
            first_only=bool(owned and self.snapshot),
            mirror=self.mirror,
        )
        if owned:
            if getattr(self.server, "grants", None):
                self.server.grants.invalidate()
            from raster_jobs import enqueue

            enqueue(self.server, owned[0], rid)
            from owned import Registered, index_saved

            try:
                index_saved(Registered(self.server, owned[0], rid))
            except Exception:
                print("Index update deferred until next authorized search", flush=True)
        return self.result(200, b"", saved)


if __name__ == "__main__":
    import argparse
    import re
    from pathlib import Path
    from beta_login import LoginServer, Provider, settings
    from beta_page import TITLE

    parser = argparse.ArgumentParser()
    parser.add_argument("--beta-local-overlay", action="store_true", required=True)
    parser.add_argument("--exclusive-beta", action="store_true")
    args = parser.parse_args()
    directory = Path.home() / ".config/hydroshare-pilot"
    try:
        marker = directory / "disposable-beta-rid"
        designated = os.environ.get("PILOT_BETA_RESOURCE_ID", "")
        require(re.fullmatch("[0-9a-f]{32}", designated) and marker.read_text().strip() == designated)
        require((Editor.dist / "index.html").is_file())
        provider = Provider(*settings(directory / "beta.env"))
        with PilotServer(provider, 18762) as host:
            host.atlas = ResourceIndex(os.environ["PILOT_ATLAS"])
            host.home = host.local_search = True
            host.RequestHandlerClass = Editor
            host.designated = designated
            host.overlay = directory / "local-metadata"
            if args.exclusive_beta:
                from remote_store import delegated

                host.remote = delegated
                host.overlay = directory / "exclusive-beta-v1"
            host.overlay.mkdir(mode=0o700, exist_ok=True)
            from pilot_bucket import config

            host.pilot_store = config()
            if host.pilot_store:
                require(args.exclusive_beta)
                host.pilot_store.restore(host.overlay)
            host.draft = {"name": TITLE, "description": "", "keywords": [], "creator": []}
            print(host.origin + "/auth/login", flush=True)
            host.serve_forever()
    except KeyboardInterrupt:
        pass
    except Exception:
        raise SystemExit("Check the designated beta resource, local build, config and port.") from None

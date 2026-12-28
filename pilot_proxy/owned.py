"""Authenticated owner reads. Never bind an arbitrary resource to the demo's file or search session."""

import hashlib
import json
import re
import time
import subprocess
from http.cookies import SimpleCookie
from urllib.parse import urlsplit, parse_qs
from beta_login import require, INFO, BETA
from my_resources import ID
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

AUTH_POOL = ThreadPoolExecutor(max_workers=12)


def parallel_reads(api, token, *paths):
    futures = [AUTH_POOL.submit(api.call, path, token=token) for path in paths]
    return [f.result() for f in futures]


def edit_restriction(sys, status):
    if status == "published" or sys.get("published") is True:
        return "Published resources cannot be edited in the pilot."
    if sys.get("immutable") is True:
        return "HydroShare marks this resource as immutable."
    if status == "public" or sys.get("public") is True:
        return "This resource is public. Pilot editing requires a private resource."
    if status == "discoverable" or sys.get("discoverable") is True:
        return "This resource is discoverable. Pilot editing requires a private resource."
    if status != "private" or any(
        sys.get(k) is not False for k in ("published", "immutable", "public", "discoverable")
    ):
        return "HydroShare could not confirm private, unpublished and editable status."
    return ""


def access(api, token, rid, deadline):
    require(ID.fullmatch(rid) and time.time() < deadline)
    prefix = "/hsapi2/resource/" + rid
    user, role, sharing, sys = parallel_reads(
        api,
        token,
        INFO,
        prefix + "/permission/json/",
        prefix + "/sharing_status/json/",
        "/hsapi/resource/" + rid + "/sysmeta/",
    )
    require(user["username"] == "sblack" and role["permission"] == "owner")
    status = sharing["sharing_status"]
    require(sys["resource_id"] == rid and time.time() < deadline)
    editable = not edit_restriction(sys, status)
    return sys, status, editable


def source(api, token, rid, sys, status):
    base = "/hsapi/resource/" + rid + "/scimeta/"
    data = [sys, *parallel_reads(api, token, base + "elements/", base + "custom/"), status]
    raw = json.dumps(data, sort_keys=True, allow_nan=False).encode()
    return raw, hashlib.sha256(raw).hexdigest()


def convert(raw):
    here = Path(__file__).resolve()
    return json.loads(
        subprocess.run(
            [here.parents[2] / "hsmodels/.venv/bin/python", "-IB", here.with_name("legacy_convert.py")],
            input=raw,
            capture_output=True,
            timeout=12,
            check=True,
        ).stdout
    )


def dispatch(h):
    host = h.server
    u = urlsplit(h.path)
    path = u.path
    q = parse_qs(u.query)
    if path == "/static/static/img/cc-badges/CC-BY.png" and h.command == "GET":
        require("http://" + h.headers["Host"] == host.origin)
        return h.objects(path, None, None)
    if path in ("/hsapi/discovery-atlas/search", "/hsapi/discovery-atlas/typeahead"):
        require("http://" + h.headers["Host"] == host.origin and h.command == "GET")
        sid = SimpleCookie(h.headers.get("Cookie", ""))["pilot_session"].value
        require(host.sessions[sid][1] > time.time())
        bound = getattr(host, "fixture", None)
        if not bound or bound[0] != sid:
            try:
                h.serve(extra_hits(host, sid, q, path.endswith("typeahead")))
            except Exception:
                h.reply(503, "Discovery unavailable. Refresh or sign in again.")
            return True
    registration = re.fullmatch("/pilot-resources/([a-f0-9]{32})/register", path)
    if registration:
        require("http://" + h.headers["Host"] == host.origin)
        sid = SimpleCookie(h.headers.get("Cookie", ""))["pilot_session"].value
        token, deadline = host.sessions[sid]
        return local_register(h, sid, registration[1], token, deadline)
    summary = path == "/pilot-session" and "owned" in q
    list_files = path.rstrip("/") == "/pilot-owned"
    match = re.fullmatch(r"/(resource-v2|hsapi/resource/s3|pilot-owned)/([a-f0-9]{32})(/.*)?", path)
    if path in ("/hsapi/userInfo/", "/csrf-cookie/") and h.command == "GET":
        require("http://" + h.headers["Host"] == host.origin)
        sid = SimpleCookie(h.headers.get("Cookie", ""))["pilot_session"].value
        token, deadline = host.sessions[sid]
        require(time.time() < deadline and host.provider.call(INFO, token=token)["username"] == "sblack")
        h.serve({"username": "sblack"} if path.endswith("userInfo/") else {})
        return True
    if not (summary or list_files or match):
        return False
    rid = q["owned"][0] if summary else q.get("prefix", [""])[0].split("/")[0] if list_files else match[2]
    require(ID.fullmatch(rid) and "http://" + h.headers["Host"] == host.origin)
    if match and match[1] == "resource-v2":
        require(h.command == "GET" and match[3] in (None, "/", "/edit", "/edit/"))
        h.bundle(path, host)
        return True
    sid = SimpleCookie(h.headers.get("Cookie", ""))["pilot_session"].value
    token, deadline = host.sessions[sid]
    api = host.provider
    h.trace_stage = "authorization"
    start = time.monotonic()
    try:
        sys, status, editable = access(api, token, rid, deadline)
    except Exception:
        if getattr(host, "grants", None):
            host.grants.invalidate()
        raise
    if not editable and getattr(host, "grants", None):
        host.grants.deny(rid)
    h.metrics["auth_ms"] = int((time.monotonic() - start) * 1000)
    h.trace_stage = "storage"
    root = host.overlay / rid
    registered = (root / "current").exists()
    local = (root / "local").is_dir() and not registered
    require(not (root / "uncertain").exists())
    if not editable:
        # Do not show private pilot enrichment after publication. Render current legacy metadata.
        registered = local = False
    if registered:
        require(
            editable and (root / "verified.json").exists() and ID.fullmatch((root / "current").read_text())
        )
        require(
            json.loads((root / (root / "current").read_text() / "dataset_metadata.json").read_bytes())["@id"]
            == "urn:hydroshare:" + rid
        )
    if summary:
        require(h.command == "GET")
        h.serve(
            dict(
                user="sblack",
                owned=rid,
                editable=editable,
                registered=registered,
                local=local,
                canSearch=registered or local,
                reason=edit_restriction(sys, status),
            )
        )
    elif list_files:
        from owned_files import read

        return read(h, sid, rid, token, q)
    elif match[1] == "hsapi/resource/s3":
        require(h.command == "GET" and match[3] == "/")
        h.serve(dict(bucket="pilot-owned", prefix=rid + "/data/contents/"))
    else:
        from owned_files import bind, read, upload

        file_path = (match[3] or "").startswith("/data/contents/")
        if file_path and h.command == "GET":
            return read(h, sid, rid, token, q, match[3])
        require(
            file_path or match[3] in ("/.hsjsonld/dataset_metadata.json", "/.hsmetadata/user_metadata.json")
        )
        if match[3].startswith("/.hsmetadata"):
            require(editable)
        require(
            h.command == "GET"
            or (
                h.command == "PUT"
                and editable
                and (file_path or match[3] == "/.hsmetadata/user_metadata.json")
                and h.headers.get_all("x-amz-meta-pilot-exclusive") == [rid]
                and host.remote
            )
        )
        h.owned = (sid, rid, dict(bucket="pilot-owned"))
        h.local = local
        h.imported = {}
        h.snapshot = None
        if local and h.command == "GET":
            start = time.monotonic()
            cached = root / "local"
            doc = (cached / "dataset_metadata.json").read_bytes()
            require(json.loads(doc)["@id"] == "urn:hydroshare:" + rid)
            if match[3].startswith("/.hsmetadata"):
                from conditional_store import etag

                digest = json.loads((cached / "provenance.json").read_bytes())["legacy_sha256"]
                tag = etag((rid + digest).encode())
                doc = (cached / "user_metadata.json").read_bytes()
            else:
                tag = None
            h.metrics["cache_ms"] = int((time.monotonic() - start) * 1000)
            return h.result(200, doc, tag)
        if not registered:
            start = time.monotonic()
            h.trace_stage = "legacy"
            from local_editor import FIELDS

            raw, h.snapshot = source(api, token, rid, sys, status)
            if (
                local
                and h.command == "PUT"
                and h.snapshot != json.loads((root / "local/provenance.json").read_bytes())["legacy_sha256"]
            ):
                return h.result(412, b"PreconditionFailed")
            data = convert(raw)
            h.metrics["legacy_ms"] = int((time.monotonic() - start) * 1000)
            h.imported = {k: v for k, v in data.items() if k in FIELDS}
            h.legacy_system = {k: data[k] for k in ("creativeWorkStatus", "isPartOf", "hasPart") if k in data}
            require(access(api, token, rid, deadline)[1:] == (status, editable))
        if h.command == "PUT":
            bind(h, sid, rid, token)
            if file_path:
                h.file_upload = upload(h, match[3])
                path = "/pilot-owned/" + rid + "/.hsmetadata/user_metadata.json"
        require(h.objects(path, rid, dict(bucket="pilot-owned")))
    return True


class Registered:
    """One request's view of one committed resource, never the global demo binding."""

    def __init__(self, host, sid, rid):
        self.host, self.sid, self.rid = host, sid, rid

    def landing(self):
        token, deadline = self.host.sessions[self.sid]
        require(access(self.host.provider, token, self.rid, deadline)[2])
        return self.snapshot()

    def snapshot(self):
        root = self.host.overlay / self.rid
        require(not (root / "uncertain").exists())
        pointer = "local"
        if (root / "current").exists():
            pointer = (root / "current").read_text()
            require(ID.fullmatch(pointer) and (root / "verified.json").is_file())
        doc = json.loads((root / pointer / "dataset_metadata.json").read_bytes())
        require(doc["@id"] == "urn:hydroshare:" + self.rid)
        for k in ("keywords", "creator", "contributor", "hasPart"):
            doc.setdefault(k, [])
        return doc


def records(host):
    return [
        p.name
        for p in host.overlay.iterdir()
        if ID.fullmatch(p.name) and ((p / "current").exists() or (p / "local").is_dir())
    ]


def index_saved(app):
    atlas = app.host.atlas
    if not atlas:
        return
    cache = app.host.__dict__.setdefault("owned_indexed", {})
    revision = atlas.revision(app.landing())
    if cache.get(app.rid) != revision:
        atlas.index(app)
        cache[app.rid] = revision


def extra_hits(host, sid, params, hints):
    from pilot_search import search

    return search(host, sid, params, hints)


def decorate(host, token, deadline, rows):
    """No object-store, index or registration operations for listing."""
    from concurrent.futures import ThreadPoolExecutor

    def check(row):
        rid = row["id"]
        root = host.overlay / rid
        # Check ownership before exposing any title or registration state.
        prefix = "/hsapi2/resource/" + rid
        role, sharing, sys = parallel_reads(
            host.provider,
            token,
            prefix + "/permission/json/",
            prefix + "/sharing_status/json/",
            "/hsapi/resource/" + rid + "/sysmeta/",
        )
        if role["permission"] != "owner":
            if getattr(host, "grants", None):
                host.grants.invalidate()
            return None
        require(sys["resource_id"] == rid)
        status = sharing["sharing_status"]
        eligible = not edit_restriction(sys, status)
        if not eligible and getattr(host, "grants", None):
            host.grants.deny(rid)
        row.update(eligible=eligible, registered=False, reason=edit_restriction(sys, status))
        pointer = root / "current"
        if (root / "uncertain").exists():
            row.update(uncertain=True, eligible=False)
        elif pointer.is_file() or (root / "local").is_dir():
            version = "local"
            if pointer.is_file():
                version = pointer.read_text()
                require(ID.fullmatch(version) and (root / "verified.json").is_file())
            row["storage"] = "Pilot bucket" if getattr(host, "pilot_store", None) else "Local only"
            row["registered"] = True
            if eligible:
                doc = json.loads((root / version / "dataset_metadata.json").read_bytes())
                require(doc["@id"] == "urn:hydroshare:" + rid)
                row["title"] = doc["name"][:300]
                if host.atlas:
                    for k in ("keywords", "creator", "contributor", "hasPart"):
                        doc.setdefault(k, [])
                    row["processing"] = (
                        "Indexed"
                        if getattr(host, "owned_indexed", {}).get(rid) == host.atlas.revision(doc)
                        else "Index pending"
                    )
        return row

    with ThreadPoolExecutor(max_workers=6) as pool:
        rows[:] = [r for r in pool.map(check, rows) if r]
    require(time.time() < deadline)


def local_register(h, sid, rid, token, deadline):
    """No client metadata body. This path never invokes the S3 mutation adapter."""
    from email.message import Message
    from conditional_store import publish
    from owned_files import bind, initial_inventory
    from local_editor import FIELDS
    from datetime import datetime, timezone

    host = h.server
    require(h.command == "POST" and h.headers.get("Origin") == host.origin)
    require(h.headers.get_all("X-Pilot-Register") == [rid] and h.headers.get("Content-Length", "0") == "0")
    root = host.overlay / rid
    api = host.provider
    sys, status, editable = access(api, token, rid, deadline)
    require(editable)

    def available():
        require(not any((root / key).exists() for key in ("uncertain", "verified.json", "current", "local")))

    available()
    raw, digest = source(api, token, rid, sys, status)
    data = convert(raw)
    bind(h, sid, rid, token)
    h.read_only = True
    facts = initial_inventory(h, rid)
    imported = {k: v for k, v in data.items() if k in FIELDS}
    canonical = {
        **imported,
        "@id": "urn:hydroshare:" + rid,
        "@type": "Dataset",
        "@context": "https://schema.org",
        "name": imported["name"],
        "additionalType": sys["resource_type"],
        "url": BETA + "/resource/" + rid + "/",
        "identifier": ["/resource/" + rid + "/"],
        "provider": data["provider"],
        "creativeWorkStatus": data["creativeWorkStatus"],
        "hasPart": data.get("hasPart", []) + facts,
        "isPartOf": data.get("isPartOf", []),
    }
    provenance = dict(
        resource=rid,
        origin="legacy",
        legacy_sha256=digest,
        derived_fields=["hasPart"],
        time=datetime.now(timezone.utc).isoformat(),
        storage="bucket" if getattr(host, "pilot_store", None) else "local",
    )

    def check():
        available()
        current, state, allowed = access(api, token, rid, deadline)
        require(allowed and source(api, token, rid, current, state)[1] == digest and time.time() < deadline)

    files = {
        k + ".json": json.dumps(v, allow_nan=False).encode()
        for k, v in dict(
            dataset_metadata=canonical,
            user_metadata=imported,
            provenance=provenance,
            inventory=h.baseline,
            extracted=facts,
        ).items()
    }
    root.mkdir(mode=0o700, exist_ok=True)
    store = getattr(host, "pilot_store", None)

    def persist(folder, contents):
        store.save(rid, contents)

    publish(
        root,
        root / "local",
        files,
        "user_metadata.json",
        Message(),
        check,
        create_only=True,
        mirror=persist if store else None,
    )
    from raster_jobs import enqueue

    enqueue(host, sid, rid)
    if getattr(host, "grants", None):
        host.grants.invalidate()
    try:
        index_saved(Registered(host, sid, rid))
    except Exception:
        pass
    h.serve(dict(registered=True, storage="bucket" if getattr(host, "pilot_store", None) else "local"))
    return True

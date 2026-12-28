"""One bounded, session-authorized background worker. Pending work lives in canonical hasPart."""

import json
import hashlib
import subprocess
import tempfile
import time
import fcntl
import os
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from beta_login import require
from owned_files import visible, bind, catalog, catalog_bytes
from remote_store import listing
from spatial import merge_files
from pilot_bucket import files_at
from contextlib import closing

POOL = ThreadPoolExecutor(max_workers=1)
LIMIT = 32 * 1024 * 1024
PENDING = "GeoTIFF extraction pending"
FAILED = "GeoTIFF extraction failed or source changed"


def candidate(p):
    return (
        p.get("@type") == "MediaObject"
        and p.get("name", "").lower().endswith((".tif", ".tiff"))
        and visible(p["name"])
    )


def mark(facts, previous=()):
    prior = {p["name"]: p for p in previous if candidate(p)}
    for p in facts:
        if not candidate(p):
            continue
        old = prior.get(p["name"])
        if old and old.get("contentSize") == p.get("contentSize") and old.get("subjectOf"):
            p.update(old)
        else:
            p["description"] = (
                PENDING if int(p["contentSize"]) <= LIMIT else "GeoTIFF exceeds 32 MiB extraction limit"
            )
    return facts


def probe(raw):
    here = Path(__file__).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run(
            [here.parents[2] / "hsmodels/.venv/bin/python", "-IB", here.with_name("raster_probe.py")],
            cwd=tmp,
            env={},
            input=raw,
            capture_output=True,
            timeout=12,
            check=True,
        )
    model = json.loads(result.stdout)
    s, w, n, e = model["spatialCoverage"]["geo"]["box"].split()
    x, y = [d["shape"] for d in model["dimensions"]]
    types = ", ".join(sorted({v["dataType"] for v in model["variableMeasured"]}))
    return dict(
        subjectOf=model,
        identifier="sha256:" + hashlib.sha256(raw).hexdigest(),
        spatialCoverage={"@type": "Place", "geo": {"@type": "GeoShape", "box": f"{n} {e} {s} {w}"}},
        description=f"GeoTIFF · {x} × {y} · {types} · {len(model['variableMeasured'])} band(s) · GDAL",
    )


def folder(root):
    from my_resources import ID

    require(not (root / "uncertain").exists())
    if not (root / "current").exists():
        return root / "local"
    name = (root / "current").read_text()
    require(ID.fullmatch(name))
    return root / name


def run(host, sid, rid):
    from owned import access, Registered, index_saved

    Editor = host.RequestHandlerClass
    root = host.overlay / rid
    path = folder(root)
    original = (path / "dataset_metadata.json").read_bytes()
    doc = json.loads(original)
    require(doc["@id"] == "urn:hydroshare:" + rid)
    jobs = [p for p in doc.get("hasPart", []) if candidate(p) and p.get("description") == PENDING]
    if not jobs:
        return
    token, deadline = host.sessions[sid]

    def authorize():
        require(
            host.sessions.get(sid) == (token, deadline) and access(host.provider, token, rid, deadline)[2]
        )
        require(host.sessions.get(sid) == (token, deadline) and time.time() < deadline)

    authorize()
    h = SimpleNamespace(server=host, read_only=True, browse_only=True, metrics={})
    base = bind(h, sid, rid, token)
    bucket = h.owned[2]["bucket"]
    inventory = json.loads(
        ((path / "inventory.json") if path.name == "local" else (root / "verified.json")).read_bytes()
    )
    for i, p in enumerate(jobs):
        key = base + p["name"]
        size = int(p["contentSize"])
        authorize()
        try:
            require(i < 8 and 0 < size <= LIMIT)
            if key in inventory:
                with host.remote(h) as client:
                    obj = client.get_object(Bucket=bucket, Key=key)
                    with closing(obj["Body"]) as stream:
                        require(obj["ETag"] == inventory[key])
                        raw = stream.read(size + 1)
                    require(listing(client, base, bucket=bucket).get(key) == inventory[key])
            else:
                require(catalog(h, rid, token, base).get(key) == size)
                raw = catalog_bytes(host.provider, token, bucket, key, size)
            require(len(raw) == size)
            result = probe(raw)
            if p.get("identifier", "").startswith("sha256:"):
                require(p["identifier"] == result["identifier"])
            p.update(result)
        except Exception:
            p["description"] = FAILED if i < 8 else "GeoTIFF batch limit reached"
    authorize()
    with Editor.serial, (root / ".write.lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if folder(root) != path or (path / "dataset_metadata.json").read_bytes() != original:
            return
        files = files_at(path)
        merged = merge_files(doc, doc["hasPart"])
        files["dataset_metadata.json"] = json.dumps(merged, allow_nan=False).encode()
        files["extracted.json"] = json.dumps(
            [p for p in doc["hasPart"] if p.get("@type") == "MediaObject"]
        ).encode()
        prov = json.loads(files["provenance.json"])
        prov["raster_extractor"] = "GDAL / ScientificDataset v1"
        if "spatialCoverage" not in doc and "spatialCoverage" in merged:
            prov["spatial_source"] = "extracted"
        files["provenance.json"] = json.dumps(prov).encode()
        require(host.sessions.get(sid) == (token, deadline) and time.time() < deadline)
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            names = ["extracted.json", "provenance.json", "dataset_metadata.json"]
            for k in names:
                (Path(tmp) / k).write_bytes(files[k])
            store = getattr(host, "pilot_store", None)
            if store:
                store.save(rid, files, None if path.name == "local" else inventory)
            for k in names:
                os.replace(Path(tmp) / k, path / k)
    print(
        "pilot_raster complete=%d failed=%d"
        % (sum("subjectOf" in p for p in jobs), sum("subjectOf" not in p for p in jobs)),
        flush=True,
    )
    index_saved(Registered(host, sid, rid))


def enqueue(host, sid, rid):
    def task():
        try:
            run(host, sid, rid)
        except Exception:
            print("pilot_raster pending access or index refresh", flush=True)

    return POOL.submit(task)


def resume(host, sid):
    from owned import records

    for rid in records(host):
        enqueue(host, sid, rid)

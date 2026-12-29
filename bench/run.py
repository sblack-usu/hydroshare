"""Run inside the disposable worker only. Hold redundant sync requests after the native baseline."""

import json
import os
import sys
import time

import boto3
import numpy as np
import rasterio
import requests
from botocore.config import Config
from rasterio.transform import from_origin
from bench.observe import db
from repository_api.settings import DATA

assert os.environ["TIFF_LAB"] == "isolated"
clock = time.monotonic
session = requests.Session()
session.auth = ("asdf", "asdf")
base = "http://api:8000/api/"


def report(**fields):
    print(json.dumps(fields), flush=True)


def http(path, method="GET", **kwargs):
    res = session.request(method, base + path, timeout=90, **kwargs)
    res.raise_for_status()
    return res


def wait(key, expected):
    start = clock()
    while db.llen(key) < expected:
        assert not db.get("failures") and clock() - start < 300, key
        time.sleep(0.05)


GENERIC = os.environ["PROFILE"] == "generic"
EXTENSION = "csv" if GENERIC else "tif"


def name(i):
    return f"basin_{i % 25:02}/station_{i:05}.{EXTENSION}"


def observations(i):
    rows = ["station,timestamp,flow_lps"]
    for hour in range(52):
        rows.append(
            f"{i:05},2024-01-{1 + hour // 24:02}T{hour % 24:02}:00Z,{(i + hour) % 100:02}.05"
        )
    return ("\n".join(rows) + "\n").encode()


def tile(i):
    var, unit = [
        ("Snow depth", "cm"),
        ("Elevation", "m"),
        ("Soil temperature", "degC"),
    ][i % 3]
    with rasterio.io.MemoryFile() as m:
        with m.open(
            driver="GTiff",
            width=16,
            height=16,
            count=1,
            dtype="int16",
            crs="EPSG:4326",
            transform=from_origin(
                -112 + i % 100 * 0.01, 41 + i // 100 * 0.01, 0.0005, 0.0005
            ),
            nodata=-9999,
        ) as ds:
            ds.write((np.arange(256, dtype=np.int16) + i).reshape(16, 16), 1)
            ds.set_band_description(1, var)
            ds.set_band_unit(1, unit)
            ds.update_tags(
                KEYWORDS=f"hydrology, basin {i % 25}, {var}",
                TIFFTAG_IMAGEDESCRIPTION=f"{var} survey station {i} in watershed {i % 25}, spring {2010 + i % 15}",
            )
        return m.read()


def create(token):
    before = db.llen("merges")
    rid = http(
        "resources",
        "POST",
        json={"name": token, "creator": "Lab Survey", "keywords": ["hydrology"]},
    ).json()["id"]
    wait("merges", before + 1)
    return rid


def upload(rid, lo, hi, native=False):
    root = f"resources/{rid}/"
    keys = http(root + "credentials", "POST").json()
    client = boto3.client(
        "s3",
        endpoint_url="http://proxy:9000",
        **keys,
        config=Config(
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
        ),
    )
    a, b = db.llen("extracts"), db.llen("merges")
    start = clock()
    peak = [0, 0]
    for i in range(lo, hi):
        client.put_object(
            Bucket=DATA,
            Key=rid + "/data/contents/" + name(i),
            Body=observations(i) if GENERIC else tile(i),
            IfNoneMatch="*",
        )
        for j, queue in enumerate(["extract", "s3_events"]):
            peak[j] = max(peak[j], db.llen(queue))
        if (i + 1) % 250 == 0:
            report(progress=i + 1, seconds=clock() - start, peak=peak)
        if not native and i == lo:
            wait("extracts", a + 1)
            assert db.llen("held") == 1
    sent = clock() - start
    wait("extracts", a + hi - lo)
    elapsed = clock() - start
    if native:
        # Coalescing makes task counts independent of file counts.
        while http(root + "summary").json()["hs:fileCount"] != hi:
            assert not db.get("failures") and clock() - start < 600
            time.sleep(0.5)
    report(
        mode="native" if native else "held",
        rid=rid,
        start=lo,
        end=hi,
        put_s=sent,
        extracted_s=elapsed,
        total_s=clock() - start,
        peak_queue=peak,
        held=db.llen("held"),
        merges=db.llen("merges") - b,
        task_s=sum(map(float, db.lrange("extracts", a, -1))),
    )


if __name__ == "__main__":
    if sys.argv[1] == "init":
        assert not db.get("rid")
        upload(create("Controlrun"), 0, 20, True)
        rid = create("Basinlab")
        db.set("rid", rid)
        db.set("hold", 1)
        upload(rid, 0, 100)
    elif sys.argv[1] == "upload":
        upload(db.get("rid").decode(), int(sys.argv[2]), int(sys.argv[3]))

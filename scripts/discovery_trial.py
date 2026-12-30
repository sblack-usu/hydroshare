"""Run inside the scientific trial initialize container via discovery_trial.sh."""
import json
import os
import secrets
import time
from pathlib import Path

# The runner supplies the exact HTTPS sign-in helpers and synthetic raster generator.
from trial_helpers import accounts, origin, sign_in, Ingress, httpx, raster

if not __debug__:
    raise RuntimeError("Run with assertions enabled")

samples = [
    ("Cache Valley elevation grid", "elevation", "m", 41.77, -111.77, "Terrain"),
    ("Wasatch snow water storage", "snowpack", "mm", 41.77, -111.69, "Cryosphere"),
    ("Willamette spring streamflow", "streamflow", "m3_s", 44.94, -123.03, "Hydrology"),
    ("Sonoran cactus flowering", "phenology", "flowers", 32.25, -110.84, "Ecology"),
    ("Chicago bicycle counts", "cycling", "trips", 41.88, -87.63, "Transport"),
    ("Mauna Kea night sky brightness", "astronomy", "mag_arcsec2", 19.82, -155.47, "Optics"),
]
state = Path("/db/openshelf-1.json")
os.umask(0o077)
ledger = json.loads(state.read_text()) if state.exists() else {}


def save():
    tmp = state.with_suffix(".tmp")
    tmp.write_text(json.dumps(ledger))
    tmp.replace(state)


def call(client, path, method="GET", data=None, ok=(200, 202)):
    headers = {"Origin": origin}
    if isinstance(data, bytes):
        opts = {"content": data}
        headers["Content-Type"] = "application/octet-stream"
    else:
        opts = {"json": data}
    r = client.request(method, origin + "/api/" + path, headers=headers, **opts)
    assert r.status_code in ok, (method, path, r.status_code)
    if r.status_code >= 400:
        return None
    return r.content if "/files/" in path else r.json()


def wait(fn):
    for _ in range(90):
        if fn():
            return
        time.sleep(2)
    raise TimeoutError("Waiting for extraction or indexing")


anonymous = httpx.Client(transport=Ingress(), timeout=30)
config = call(anonymous, "config")
assert config["profile"] == "scientific" and config["doiMode"] == "mock"
owner = sign_in("demo_fern", accounts["demo_fern"])
query = "discover/search?term=OpenShelf"
ids = set()
downloads = {}
for i, (title, variable, unit, lat, lon, topic) in enumerate(samples):
    year = 2019 + i
    doc = dict(
        name="OpenShelf | " + title,
        description=f"Synthetic {year} example of {variable} in {unit}. "
        "Generated for repository training only. No field measurements.",
        keywords=["OpenShelf", topic, variable],
        creator=[{"@type": "Person", "name": "OpenShelf Demo Team"}],
        spatialCoverage={"geo": {"@type": "GeoCoordinates", "latitude": lat, "longitude": lon}},
        temporalCoverage={"startDate": f"{year}-04-01T00:00:00Z", "endDate": f"{year}-04-10T00:00:00Z"},
    )
    files = {"README.txt": (doc["name"] + "\n" + doc["description"] + "\n").encode()}
    if i < 2:
        files[f"maps/spring/{variable}.tif"] = raster(i)
    else:
        files[f"observations/{year}/{variable}.csv"] = (
            f"date,{variable}_{unit}\n"
            + "".join(f"{year}-04-{d:02},{(d + 1) * (i + 1) if i != 5 else 20 + d / 10}\n" for d in range(1, 11))
        ).encode()
    if variable not in ledger:
        ledger[variable] = "pending"
        save()
        ledger[variable] = call(owner, "resources", "POST", doc)["id"]
        save()
    rid = ledger[variable]
    assert rid != "pending", "Review interrupted creation before retry"
    ids.add(rid)
    root = "resources/" + rid
    assert call(owner, root + "/authored") == doc
    for name, raw in files.items():
        url = root + "/files/" + name
        if call(owner, url, ok=(200, 404)) is None:
            call(owner, url, "PUT", raw)
        assert call(owner, url) == raw
        downloads[url] = raw

    def ready():
        meta = call(owner, root + "/metadata", ok=(200, 404)) or {}
        parts = {p["name"]: p for p in meta.get("hasPart", [])}
        return set(parts) == set(files) and all(
            parts[k].get("subjectOf", {}).get("spatialCoverage", {}).get("srs", {}).get("code") == "EPSG:4326"
            for k in files if k.endswith(".tif")
        )

    wait(ready)
    doi = "mock:10.0000/" + rid
    if call(owner, root + "/metadata").get("identifier") != doi:
        assert call(owner, root + "/publish", "POST")["doi"] == doi
    wait(lambda: call(anonymous, root + "/metadata").get("identifier") == doi)
    call(owner, root + "/files/locked.txt", "PUT", b"freeze test", ok=(403,))
    print("PASS mock publication and freeze", variable, rid, flush=True)

assert len(ids) == 6
if "reader" not in ledger:
    ledger["reader"] = ["reader" + secrets.token_hex(6), secrets.token_urlsafe(32)]
    save()
reader = sign_in(*ledger["reader"], create="registered" not in ledger)
ledger["registered"] = True
save()
workspace = call(reader, "my-resources")
assert not workspace["resources"] and not workspace["groups"]
private = Path("/db/riverlab-1.json")
for client in [reader, anonymous]:
    wait(lambda: {r["_id"] for r in call(client, query)} == ids)
    assert ids <= {r["_id"] for r in call(client, "discover/search")}
    facets = call(client, "discover/facets?term=OpenShelf")
    assert facets["total"] == [{"count": 6}] and "GeoTIFF" in str(facets)
    assert len(call(client, query + "&contentType=GeoTIFF")) == 2
    assert len(call(client, query + "&creativeWorkStatus=Published")) == 6
    assert len(call(client, query + "&keyword=cycling")) == 1
    for url, data in downloads.items():
        assert call(client, url) == data
    if private.exists():
        original = json.loads(private.read_text())
        assert original["complete"]
        assert not {original[f"river{i}"] for i in range(8)}.intersection(
            r["_id"] for r in call(client, "discover/search?term=RiverLab")
        )
        call(client, "resources/" + original["river7"] + "/metadata", ok=(403,))
    print("PASS", "new reader" if client is reader else "anonymous",
          "6 published, 2 GeoTIFF, 1 cycling, 12 exact downloads", flush=True)
if private.exists():
    print("PASS RiverLab private metadata denied and eight originals excluded", flush=True)
for rid in ids:
    call(reader, "resources/" + rid + "/files/blocked.txt", "PUT", b"denied", ok=(403,))
for client in [owner, reader]:
    client.post(origin + "/api/oidc/logout", headers={"Origin": origin})
print("OpenShelf complete", flush=True)

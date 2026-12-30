"""Synthetic RiverLab examples. Run from the trial initialize container with the API up."""

import json
import os
import struct
import time
from pathlib import Path
import httpx

S, F, B, T = "sblack", "demo_fern", "demo_brook", "demo_sage"
users = json.loads(Path("/run/accounts.json").read_text())
assert set(users) >= {S, F, B, T} and os.environ["PROFILE"] == "scientific"
http = httpx.Client(base_url="http://api:8000/api/", trust_env=False, timeout=45)


def call(who, path, method="GET", body=None, ok=(200, 202, 204)):
    args = (
        {"content": body, "headers": {"Content-Type": "application/octet-stream"}}
        if isinstance(body, bytes)
        else {"json": body}
    )
    response = http.request(
        method, path, auth=(who, users[who]) if who else None, **args
    )
    assert response.status_code in ok, (method, path, response.status_code)
    if response.status_code in [403, 404]:
        return None
    if "/files/" in path:
        return response.content
    return response.json() if response.content else None


config = call(S, "config")
assert "GeoTIFF" in config["types"] and config["doiMode"] == "mock"
uids = {u: call(u, "session?require=true")["id"] for u in (S, F, B, T)}
state = Path("/db/riverlab-1.json")
ids = json.loads(state.read_text()) if state.exists() else {}


def save():
    tmp = state.with_suffix(".new")
    tmp.write_text(json.dumps(ids))
    tmp.replace(state)


def create(key, user, path, data):
    if key not in ids:
        ids[key] = None
        save()
        ids[key] = call(user, path, "POST", data)["id"]
        save()
    assert ids[key], "Check interrupted creation before retrying " + key
    return ids[key]


def raster(n):
    # Little-endian baseline TIFF, one uint16 strip, pixel-is-area, WGS84.
    def pack(fmt, *v):
        return struct.pack("<" + fmt, *v)

    pixels = pack(
        "1024H",
        *[
            ((1200 + 4 * x + 3 * y) if n == 0 else (220 - x - 2 * y))
            for y in range(32)
            for x in range(32)
        ],
    )
    extra = bytearray()

    def field(tag, kind, data):
        count = len(data) // {3: 2, 4: 4, 12: 8}[kind]
        if len(data) > 4:
            offset = 8 + 2 + 13 * 12 + 4 + len(extra)
            extra.extend(data)
            data = pack("I", offset)
        return pack("HHI", tag, kind, count) + data.ljust(4, b"\0")

    geo = field(33550, 12, pack("3d", 0.002, 0.002, 0)) + field(
        33922, 12, pack("6d", 0, 0, 0, -111.8 + n * 0.08, 41.8, 0)
    )
    geo += field(
        34735,
        3,
        pack("16H", 1, 1, 0, 3, 1024, 0, 1, 2, 1025, 0, 1, 1, 2048, 0, 1, 4326),
    )
    tags = [
        (256, 32),
        (257, 32),
        (258, 16),
        (259, 1),
        (262, 1),
        (273, 170 + len(extra)),
        (277, 1),
        (278, 32),
        (279, len(pixels)),
        (339, 1),
    ]
    return (
        b"II"
        + pack("HIH", 42, 8, 13)
        + b"".join(
            field(k, 4 if k == 273 else 3, pack("I" if k == 273 else "H", v))
            for k, v in tags
        )
        + geo
        + pack("I", 0)
        + extra
        + pixels
    )


teams = []
for i, (team, privacy, people) in enumerate(
    [("Field crew", "discoverable", [F, B]), ("Snow survey", "private", [B, T])]
):
    name = "RiverLab Demo " + team
    key = "group" + str(i)
    if key not in ids:
        assert name not in [g["name"] for g in call(S, "groups")]
    gid = create(
        key,
        S,
        "groups",
        dict(
            name=name,
            privacy=privacy,
            description="Synthetic training group for " + team.lower(),
        ),
    )
    teams.append(gid)
    path = f"groups/{gid}"
    for j, user in enumerate(people):
        g = call(S, path)
        assert g["name"] == name and g["role"] == "Owner"
        if not any(p["id"] == uids[user] for p in g["members"]):
            assert not ids.get("complete")
            req = path + "/requests"
            if not any(p["user"] == uids[user] for p in g["pending"]):
                call(S, req, "POST", {"invite": uids[user]})
            invite = next(
                p
                for p in call(S, path)["pending"]
                if p["user"] == uids[user] and p["invitation"]
            )
            call(user, req + "/" + str(invite["id"]), "POST", {"accept": True})
        if j == 0 and call(user, path)["role"] == "Member" and not ids.get("complete"):
            call(S, path + "/members/" + str(uids[user]), "PUT", {"role": "Manager"})
        assert call(user, path)["role"] == ("Manager" if j == 0 else "Member")

examples = [
    ("Upper basin terrain", "elevation", "m", S, 0, "edit"),
    ("Spring snow water equivalent", "snowpack", "mm", B, 1, "view"),
    ("Canyon streamflow", "discharge", "m3_s", F, 0, "edit"),
    ("Storm rainfall", "precipitation", "mm", S, None, None),
    ("Meadow observation well", "groundwater", "m", T, S, "edit"),
    ("Alpine lake temperature", "temperature", "degC", S, B, "view"),
    ("Willow Creek conductivity", "conductivity", "uS_cm", B, S, "view"),
    ("Field calibration log", "calibration", "mV", F, None, None),
]
expected = {u: set() for u in uids}


def wait(fn):
    for _ in range(90):
        if fn():
            return
        time.sleep(2)
    raise RuntimeError("Processing timeout")


for i, (title, var, unit, owner, target, role) in enumerate(examples):
    key = "river" + str(i)
    name = f"RiverLab Demo {i + 1:02} - {title}"
    text = f"Synthetic {var} example in {unit}. Generated for training only. No field observations."
    doc = dict(
        name=name,
        description=text,
        keywords=["RiverLab", "synthetic", var],
        creator="RiverLab Demo Team",
    )
    rid = create(key, owner, "resources", doc)
    root = "resources/" + rid
    assert call(owner, root + "/authored")["name"] == name
    files = {"README.txt": (name + "\n" + text + "\n").encode()}
    if i < 2:
        files[f"survey/grids/{var}.tif"] = raster(i)
    else:
        files[f"station/daily/{var}.csv"] = (
            "date,"
            + var
            + "_"
            + unit
            + "\n"
            + "".join(f"2025-04-{d:02},{(i + 1) * d / 5:.2f}\n" for d in range(1, 11))
        ).encode()
    for path, raw in files.items():
        url = root + "/files/" + path
        if call(owner, url, ok=(200, 404)) is None:
            assert not ids.get("complete")
            call(owner, url, "PUT", raw)
        assert call(owner, url) == raw

    def ready():
        parts = {
            p["name"]: p
            for p in (call(owner, root + "/metadata", ok=(200, 404)) or {}).get(
                "hasPart", []
            )
        }
        return set(files) <= parts.keys() and all(
            parts[k]
            .get("subjectOf", {})
            .get("spatialCoverage", {})
            .get("srs", {})
            .get("code")
            == "EPSG:4326"
            for k in files
            if k.endswith(".tif")
        )

    wait(ready)
    allowed = {owner: "owner"}
    if target is not None:
        if isinstance(target, int):
            principal = "group/" + str(teams[target])
            members = [S, F, B] if target == 0 else [S, B, T]
        else:
            principal = "user/" + str(uids[target])
            members = [target]
        if not ids.get("complete"):
            call(owner, root + f"/share/{role}/{principal}/", "POST")
        allowed.update({u: role for u in members if u != owner})
    for u in uids:
        assert call(u, root + "/permission")["permission"] == allowed.get(u, "none"), (
            i,
            u,
        )
        if u in allowed:
            expected[u].add(rid)
        else:
            call(u, root + "/files/README.txt", ok=(403,))
    print(name, rid, allowed.get(S, "hidden"), flush=True)

for user, visible in expected.items():
    all_ids = {ids["river" + str(i)] for i in range(len(examples))}
    assert {
        r["id"] for r in call(user, "my-resources")["resources"]
    } & all_ids == visible
    wait(
        lambda: (
            {r["_id"] for r in call(user, "discover/search?term=RiverLab")} & all_ids
            == visible
        )
    )
    print("verified workspace and Discover", user, len(visible), flush=True)
ids["complete"] = True
save()

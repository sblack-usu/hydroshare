"""Exercise HTTP entry points, including a second user, live revocation, and anonymous access."""

import os
import base64
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from uuid import uuid4

env = dict(
    line.split("=", 1) for line in Path(".env").read_text().splitlines() if "=" in line
)
env["ASDF"] = "asdf"
host = "http://127.0.0.1:" + os.getenv("REPO_PORT", "19190")


def call(path, method="GET", data=None, user="asdf", status=200, **headers):
    if user:
        token = base64.b64encode(f"{user}:{env[user.upper()]}".encode()).decode()
        headers["Authorization"] = "Basic " + token
    if isinstance(data, dict):
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    elif data:
        headers["Content-Type"] = "application/octet-stream"
    try:
        response = urlopen(
            Request(host + path, data, headers, method=method), timeout=20
        )
    except HTTPError as exc:
        response = exc
    raw = response.read()
    assert response.status == status, (path, method, user, response.status, raw[:200])
    return (
        json.loads(raw)
        if raw and "json" in response.headers.get("Content-Type", "")
        else raw,
        response.headers.get("ETag"),
    )


def until(fn):
    for _ in range(45):
        if fn():
            return
        time.sleep(1)
    raise AssertionError("Timed out waiting for " + str(fn))


def verify_contract(call):
    spec, _ = call("/openapi.json")
    paths = spec["paths"]
    assert all(p.startswith("/api/") for p in paths)
    expected = {
        "/api/my-resources": ["get"],
        "/api/resources/{pk}/access/": ["get", "put", "delete"],
        "/api/resources/{pk}/share/{privilege}/user/{user_id}/": ["post"],
        "/api/resources/{pk}/permission": ["get"],
        "/api/resources/{pk}/metadata": ["get"],
        "/api/resources/{pk}/authored": ["get", "put"],
    }
    for path, methods in expected.items():
        assert set(methods) <= paths[path].keys(), path
    op = paths["/api/resources/{pk}/authored"]["put"]
    assert any(
        p["in"] == "header" and p["name"].lower() == "if-match" and p["required"]
        for p in op["parameters"]
    )
    assert {"202", "412"} <= op["responses"].keys()
    assert "ETag" in op["responses"]["202"]["headers"]


def run():
    verify_contract(call)
    config = call("/api/config")[0]
    assert config["doiMode"] == "mock"
    scientific = "GeoTIFF" in config["types"]
    name = "Repository" + uuid4().hex
    rid = call("/api/resources", "POST", {"name": name}, status=202)[0]["id"]
    print(config["profile"], rid, flush=True)
    root = "/api/resources/" + rid
    access = "/api/resources/" + rid + "/access/"
    authored = root + "/authored"
    doc = root + "/metadata"
    key = root + "/files/sample.tif"
    search = "/api/discover/search?term=" + name
    call(authored, user="bob", status=403)
    call(authored, user=None, status=403)
    etag = call(authored)[1]
    updated = {"name": name, "description": "Updated", "keywords": ["test"]}
    call(authored, "PUT", updated, status=202, **{"If-Match": etag})
    call(authored, "PUT", updated, status=412, **{"If-Match": etag})
    call(
        authored, "PUT", {"name": " ", "owner": "bob"}, status=422, **{"If-Match": etag}
    )
    call(access, "PUT", {"user_id": "bob", "privilege": 3}, status=202)
    assert len(call(access)[0]["users"]) == 2
    assert len(call(access, user="bob")[0]["users"]) == 1
    assert call(authored, user="bob")[0] == updated
    call(authored, "PUT", updated, "bob", 403, **{"If-Match": call(authored)[1]})
    call("/api/resources/" + rid + "/share/edit/user/bob/", "POST", status=204)
    assert (
        call("/api/resources/" + rid + "/permission", user="bob")[0]["permission"]
        == "edit"
    )
    data = Path("tests/fixtures/test.tif").read_bytes()
    call(key, "PUT", data, "bob", 202)
    call(key, "PUT", data, "bob", 412)
    assert call(key, user="bob")[0] == data
    until(lambda: any(x["_id"] == rid for x in call(search, user="bob")[0]))
    until(lambda: call(doc)[0]["hasPart"])
    part = call(doc)[0]["hasPart"][0]
    assert ("subjectOf" in part) == scientific, part
    if scientific:
        until(lambda: call(search + "&contentType=GeoTIFF")[0])
    else:
        call(search + "&contentType=GeoTIFF", status=400)
    call(access + "?user_id=bob", "DELETE", status=202)
    assert not call(search, user="bob")[0]
    for path in (key, authored, doc):
        call(path, user="bob", status=403)
    call(root + "/publish", "POST", user="bob", status=403)
    doi = call(root + "/publish", "POST", status=202)[0]["doi"]
    assert doi.startswith("mock:")
    until(lambda: call(doc, user=None)[0]["identifier"] == doi)
    assert call(key, user=None)[0] == data
    until(
        lambda: (
            call(search, user=None)[0][0]["document"][0]["creativeWorkStatus"]["name"]
            == "Published"
        )
    )
    call(key + "2", "PUT", data, status=403)
    call(authored, "PUT", updated, status=403, **{"If-Match": call(authored)[1]})
    print(
        "PASS creation, ETags, ACL, file, extraction, Atlas, revoke, public read, freeze and mock DOI"
    )


if __name__ == "__main__":
    run()

"""Exercise browser redirects at the VM ingress, without printing tokens or login URLs."""

from html.parser import HTMLParser
import os
import json
from pathlib import Path
from urllib.parse import urlsplit
import httpx

origin = os.environ["SNAPSHOT_ORIGIN"]
assert origin.startswith("https://")
accounts = json.loads(Path("/run/accounts.json").read_text())


class Form(HTMLParser):
    action = None
    register = None

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag == "form" and props.get("method", "").lower() == "post":
            self.action = props["action"]
        if tag == "a" and "/registration?" in props.get("href", ""):
            self.register = props["href"]


class Ingress(httpx.HTTPTransport):
    """Same private HTTP hop as the Cloud Run nginx location."""

    def handle_request(self, request):
        if (
            urlsplit(str(request.url)).netloc != urlsplit(origin).netloc
            or request.url.scheme != "https"
        ):
            raise RuntimeError("Unexpected login destination")
        internal = httpx.Request(
            request.method,
            request.url.copy_with(scheme="http", host="front", port=8000),
            headers=request.headers,
            content=request.read(),
            extensions=request.extensions,
        )
        return super().handle_request(internal)


def sign_in(name, password, create=False):
    client = httpx.Client(
        base_url=origin, transport=Ingress(), follow_redirects=True, timeout=25
    )
    r = client.get(origin + "/api/oidc/login")
    assert r.status_code == 200 and r.url.path.startswith("/auth/realms/river/")
    f = Form()
    f.feed(r.text)
    data = dict(username=name, password=password)
    if create:
        assert f.register
        r = client.get(f.register)
        f = Form()
        f.feed(r.text)
        data.update(
            {
                "email": name + "@river.example",
                "firstName": "Pilot",
                "lastName": "Test",
                "password-confirm": password,
            }
        )
    assert f.action and f.action.startswith(origin + "/auth/realms/river/")
    result = client.post(f.action, data=data, headers={"Origin": origin})
    assert result.status_code == 200 and result.url.path == "/", result.status_code
    session = client.get(origin + "/api/session?require=true").json()
    assert session["username"] == name
    return client


probe = Path("/run/registration.json")
if probe.is_file():
    name, pw = json.loads(probe.read_text())
    # Only the one-shot signup rehearsal supplies this file.
    session = sign_in(name, pw, create=True)
    assert session.get(origin + "/api/session").json()["signedIn"]
    session.post(origin + "/api/oidc/logout", headers={"Origin": origin})
    print("PASS private pilot signup without verification", flush=True)

clients = {name: sign_in(name, pw) for name, pw in accounts.items()}
print(
    "PASS Keycloak authorization code callbacks and repository sessions",
    len(clients),
    flush=True,
)


def get(name, path):
    r = clients[name].get(origin + "/api/" + path)
    assert r.status_code == 200, r.status_code
    return r.json()


if Path("/db/riverlab-1.json").is_file():
    ledger = json.loads(Path("/db/riverlab-1.json").read_text())
    assert ledger["complete"]
    ids = {ledger["river" + str(i)] for i in range(8)}
    assert len(ids) == 8
    for name, count in zip(
        ["sblack", "demo_fern", "demo_brook", "demo_sage"], [7, 3, 5, 2]
    ):
        view = get(name, "my-resources")
        accessible = ids.intersection(r["id"] for r in view["resources"])
        indexed = ids.intersection(
            r["_id"] for r in get(name, "discover/search?term=RiverLab")
        )
        assert accessible == indexed and len(accessible) == count
        print("PASS My Resources and Discover", name, count, flush=True)
        if name == "sblack":
            assert {ledger["group0"], ledger["group1"]} <= {
                g["id"] for g in view["groups"]
            }
            assert (
                clients[name]
                .get(origin + "/api/resources/" + ledger["river7"] + "/metadata")
                .status_code
                == 403
            )
    import hashlib

    checks = {}
    for i, owner in enumerate(
        [
            "sblack",
            "demo_brook",
            "demo_fern",
            "sblack",
            "demo_sage",
            "sblack",
            "demo_brook",
            "demo_fern",
        ]
    ):
        rid = ledger["river" + str(i)]
        root = "resources/" + rid
        for part in get(owner, root + "/metadata")["hasPart"]:
            path = part["name"]
            result = clients[owner].get(origin + "/api/" + root + "/files/" + path)
            assert result.status_code == 200
            if path.endswith(".tif"):
                assert (
                    part["subjectOf"]["spatialCoverage"]["srs"]["code"] == "EPSG:4326"
                )
            checks[rid + "/data/contents/" + path] = hashlib.sha256(
                result.content
            ).hexdigest()
    assert len(checks) >= 16
    before = json.loads(Path("/run/before.json").read_text())
    assert checks == before
    print(
        "PASS two groups, private denial, raster extraction and SHA256 files",
        len(checks),
        flush=True,
    )
for client in clients.values():
    r = client.post(origin + "/api/oidc/logout", headers={"Origin": origin})
    assert not client.get(origin + "/api/session").json()["signedIn"]
print("PASS logout", flush=True)

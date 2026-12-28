"""Opt-in beta resource checkpoint, separate from the two fixture servers."""

from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
import time
import mimetypes
from beta_login import Handler, LoginServer, Provider, BETA, INFO, require, settings

DIST = Path(__file__).resolve().parents[1] / "discovery-atlas/frontend/dist-beta"
TITLE = "Disposable HydroShare pilot - sblack"


def provision(provider, token, marker):
    require(provider.scope == "read write")
    require(provider.call(INFO, token=token)["username"] == "sblack")
    if not marker.exists():
        # Never repeat an uncertain creation, including after restart.
        with marker.open("x") as out:
            out.write("pending")
        result = provider.call(
            "/hsapi/resource/",
            "POST",
            201,
            token,
            data={"resource_type": "CompositeResource", "title": TITLE},
        )
        rid = result["resource_id"]
        require(re.fullmatch("[a-f0-9]{32}", rid))
        marker.write_text(rid)
    rid = marker.read_text()
    require(re.fullmatch("[a-f0-9]{32}", rid))
    return rid


def private(provider, token, rid):
    root = "/hsapi2/resource/" + rid
    require(provider.call(root + "/permission/json/", token=token)["permission"] == "owner")
    require(provider.call(root + "/sharing_status/json/", token=token)["sharing_status"] == "private")


class Page(Handler):
    dist = DIST

    def objects(self, path, rid, loc):
        return False

    session_path = "/"
    extra = '<form method="post" action="/open"><button>Open or create one private beta test resource</button></form>'

    def serve(self, body, kind="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            (
                "default-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src '"
                "self' 'unsafe-eval'; connect-src 'self'; frame-ancestors 'none'"
            ),
        )
        self.end_headers()
        self.wfile.write(body)

    def bundle(self, path, host):
        file = (
            self.dist
            / ("index.html" if path in ("/", "/discover") or path.startswith("/resource-v2/") else path[1:])
        ).resolve()
        require(self.dist.resolve() in file.parents)
        data = file.read_bytes()
        if file.suffix == ".js":
            data = data.replace(b"http://127.0.0.1:18762", host.origin.encode())
            if getattr(host, "remote", None):
                data = (
                    data.replace(b"Local pilot uploads", b"Beta pilot uploads")
                    .replace(b"Local pilot storage", b"Beta pilot storage")
                    .replace(b"Local upload", b"Pilot upload")
                )
        return self.serve(data, mimetypes.guess_type(str(file))[0])

    def summary(self, host):
        try:
            sid = SimpleCookie(self.headers.get("Cookie", ""))["pilot_session"].value
            token, deadline = host.sessions[sid]
            require(deadline > time.time())
        except Exception:
            return self.serve({})
        from owned import records

        result = {"user": "sblack", "canSearch": bool(getattr(host, "overlay", None) and records(host))}
        if getattr(host, "home", False):
            result["storage"] = (
                "Pilot bucket" if getattr(host, "pilot_store", None) else "Local filesystem (development)"
            )
            return self.serve(result)
        try:
            rid = host.designated
            private(host.provider, token, rid)
            root = host.overlay / rid
            title = TITLE
            if (root / "current").exists():
                title = json.loads(
                    (root / (root / "current").read_text() / "dataset_metadata.json").read_bytes()
                )["name"]
            require(deadline > time.time())
            bound = getattr(host, "fixture", None)
            result.update(
                title=title, path="/resource-v2/" + rid, bound=bool(bound and bound[:2] == (sid, rid))
            )
        except Exception:
            pass
        return self.serve(result)

    def process(self):
        path = urlsplit(self.path).path
        if path.startswith("/auth/"):
            return super().process()
        stage = "Session expired. Sign in again."
        try:
            host = self.server
            require("http://" + self.headers["Host"] == host.origin)
            if getattr(host, "home", False) and self.command == "GET":
                if path == "/pilot-session":
                    return self.summary(host)
                if (
                    path in ("/", "/discover")
                    or path.startswith(("/assets/", "/img/"))
                    or path.rstrip("/")
                    in ("/resource-v2/" + host.designated, "/resource-v2/" + host.designated + "/edit")
                ):
                    return self.bundle(path, host)
            sid = SimpleCookie(self.headers.get("Cookie", ""))["pilot_session"].value
            token, deadline = host.sessions[sid]
            require(deadline > time.time())
            api = host.provider
            if path == "/pilot-resources" and self.command == "GET" and getattr(host, "home", False):
                from my_resources import listing
                from urllib.parse import parse_qs

                result = listing(
                    api, token, deadline, parse_qs(urlsplit(self.path).query), host.designated, host=host
                )
                return self.serve(result)
            if self.command == "POST":
                require(path == "/open" and self.headers.get("Origin") == host.origin)
                stage = (
                    "Requires read write scope and sblack. If creation was a"
                    "ttempted, check the local marker before retry."
                )
                rid = getattr(host, "designated", None) or provision(api, token, host.marker)
                stage = "Owner/private check failed."
                private(api, token, rid)
                stage = "Beta S3 location unavailable."
                loc = api.call("/hsapi/resource/s3/" + rid + "/", token=token)
                require(loc["prefix"].rstrip("/") == rid + "/data/contents")
                require(all(re.fullmatch(r"[a-zA-Z0-9._-]{1,100}", loc[k]) for k in ("bucket", "zone")))
                host.fixture = (sid, rid, loc)
                if getattr(host, "remote", None):
                    from remote_store import verify_cache, diagnostic

                    self.inventory_steps = []
                    stage = "Remote inventory verification failed. Stop and reconcile before editing."
                    try:
                        with host.remote(self) as client:
                            verify_cache(host.overlay / rid, client)
                    except Exception as err:
                        stage = diagnostic(err, self.inventory_steps) + ". Editing blocked."
                        print(stage, self.inventory_steps, flush=True)
                        host.fixture = None
                        raise
                print("Private owner verified", rid, loc["zone"], loc["bucket"], loc["prefix"], flush=True)
                return self.reply(303, location="/resource-v2/" + rid)
            bound, rid, loc = host.fixture
            require(bound == sid)
            if self.command == "PUT":
                private(api, token, rid)
                if self.objects(path, rid, loc):
                    return
            require(self.command == "GET")
            page = "/resource-v2/" + rid
            stage = "Read-only beta checkpoint. Route unavailable."
            if (
                (path == "/" and self.dist != DIST)
                or path.startswith(("/assets/", "/img/"))
                or path.rstrip("/") == page
                or (self.dist != DIST and path.rstrip("/") == page + "/edit")
            ):
                return self.bundle(path, host)
            private(api, token, rid)
            if self.objects(path, rid, loc):
                return
            if path == "/hsapi/userInfo/":
                return self.serve({"username": "sblack"})
            if path == "/csrf-cookie/":
                return self.serve({})
            if path == "/hsapi/resource/s3/" + rid + "/":
                return self.serve(loc)
            if path == "/" + loc["bucket"] + "/" + rid + "/.hsjsonld/dataset_metadata.json":
                return self.serve(
                    {
                        "@context": "https://schema.org",
                        "@type": "Dataset",
                        "name": TITLE,
                        "identifier": ["/resource/" + rid + "/"],
                        "url": BETA + "/resource/" + rid + "/",
                        "description": "Private beta resource. Local registration summary only. S3 validation pending.",
                        "creativeWorkStatus": {"name": "Private"},
                        "additionalType": "CompositeResource",
                        "creator": [{"@type": "Person", "name": "sblack"}],
                        "contributor": [],
                        "keywords": [],
                        "hasPart": [],
                    }
                )
        except Exception:
            pass
        self.reply(403, stage)

    do_GET = do_POST = do_PUT = process


if __name__ == "__main__":
    directory = Path.home() / ".config/hydroshare-pilot"
    try:
        provider = Provider(*settings(directory / "beta.env"))
        require(provider.scope == "read write" and (DIST / "index.html").is_file())
        with LoginServer(provider, 18762) as server:
            server.RequestHandlerClass = Page
            server.marker = directory / "disposable-beta-rid"
            print(server.origin + "/auth/login", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except Exception:
        raise SystemExit("Check beta settings, read write scope, Vue build and port availability.") from None

"""Local-only contents adapter for the session-bound single-resource pilot."""

import hashlib
import json
import mimetypes
import unicodedata
from conditional_store import publish
from urllib.parse import parse_qs, unquote, urlsplit
from xml.sax.saxutils import escape
from beta_login import require

LIMIT = 10 * 1024 * 1024


def extract(name, raw):
    digest = hashlib.sha256(raw).hexdigest()
    mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
    description = f"{mime} · {len(raw)} bytes"
    if mime.startswith("text/"):
        description += f" · {len(raw.splitlines())} lines"
    return {
        "@type": "MediaObject",
        "name": name,
        "contentSize": str(len(raw)),
        "encodingFormat": mime,
        "identifier": "sha256:" + digest,
        "description": description,
    }


def parts(root):
    return [json.loads(f.read_text()) for f in sorted((root / "contents").glob("*/facts.json"))]


def contents(handler, path, rid, bucket, root):
    url = urlsplit(handler.path)
    prefix = rid + "/data/contents/"
    base = "/" + bucket + "/"
    store = root / "contents"
    if path.rstrip("/") == base[:-1] and handler.command == "GET":
        args = parse_qs(url.query)
        require(args.get("prefix") == [prefix] and args.get("list-type") == ["2"])
        rows = "".join(
            f'<Contents><Key>{escape(prefix + p["name"])}</Key><Size>{p["contentSize"]}</Size></Contents>'
            for p in parts(root)
        )
        handler.serve(
            (
                f'<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">'
                f"<Name>{escape(bucket)}</Name><Prefix>{prefix}</Prefix>"
                f"<IsTruncated>false</IsTruncated>{rows}</ListBucketResult>"
            ).encode(),
            "application/xml",
        )
        return True
    if not path.startswith(base + prefix):
        return False
    name = unquote(path[len(base + prefix) :])
    if name.startswith(".") or "/" in name or chr(92) in name:
        return handler.result(400, b"InvalidObjectName")
    if (
        not name.strip()
        or len(name.encode()) > 255
        or any(unicodedata.category(c).startswith("C") or c in "<>" for c in name)
    ):
        return handler.result(400, b"InvalidArgument")
    target = store / hashlib.sha256(name.encode()).hexdigest()
    if handler.command == "GET":
        if not target.exists():
            return handler.result(404, b"NoSuchKey")
        mime = json.loads((target / "facts.json").read_text())["encodingFormat"]
        kind = (
            "text/plain; charset=utf-8"
            if mime.startswith("text/")
            else (
                mime
                if mime in ("image/jpeg", "image/png", "image/tiff", "application/pdf")
                else "application/octet-stream"
            )
        )
        handler.serve((target / "bytes").read_bytes(), kind)
        return True
    headers = handler.headers
    if headers.get("Origin") != handler.server.origin:
        return handler.result(403, b"AccessDenied")
    if (
        url.query not in ("", "x-id=PutObject")
        or headers.get("Transfer-Encoding")
        or headers.get("x-amz-copy-source")
        or headers.get("If-Match")
        or headers.get("If-None-Match", "*") != "*"
        or len(headers.get_all("Content-Length", [])) != 1
    ):
        return handler.result(400, b"InvalidRequest")
    if target.exists():
        return handler.result(412, b"PreconditionFailed")
    size = int(headers["Content-Length"])
    if not 0 < size <= LIMIT:
        return handler.result(400, b"InvalidArgument")
    raw = handler.rfile.read(size)
    require(len(raw) == size)
    facts = extract(name, raw)
    store.mkdir(mode=0o700, exist_ok=True)

    def check_write():
        import time
        from beta_page import private

        token, deadline = handler.server.sessions[handler.server.fixture[0]]
        require(time.time() < deadline)
        private(handler.server.provider, token, rid)
        require(time.time() < deadline)

    tag = publish(
        root,
        target,
        {"bytes": raw, "facts.json": json.dumps(facts).encode()},
        "bytes",
        headers,
        check_write,
        create_only=True,
        mirror=getattr(handler, "mirror", None),
    )
    return handler.result(200, b"", tag)

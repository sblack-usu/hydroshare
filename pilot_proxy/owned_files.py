"""Private owner S3 reads and create-only, version-bound uploads."""

from contextlib import closing
import mimetypes
import unicodedata
import re
import time
from urllib.parse import unquote, urlsplit
from xml.sax.saxutils import escape
from beta_login import require
from remote_store import BUCKET, listing
from pilot_files import LIMIT, extract


def visible(name):
    return bool(
        name.strip()
        and not any(not segment or segment.startswith(".") for segment in name.split("/"))
        and not any(unicodedata.category(c).startswith("C") or c in "<>\\" for c in name)
    )


def bind(h, sid, rid, token):
    loc = h.server.provider.call("/hsapi/resource/s3/" + rid + "/", token=token)
    base = rid + "/data/contents/"
    require(
        loc["prefix"].rstrip("/") == base.rstrip("/")
        and re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", loc["bucket"])
    )
    require(getattr(h, "browse_only", False) or (loc["bucket"] == BUCKET and loc["zone"] == "hydroshare"))
    h.owned = (sid, rid, {**loc, "prefix": base})
    h.inventory_steps = []
    return base


def catalog(h, rid, token, base):
    """Display-only fallback. Never follow a returned URL or use it for storage."""
    sizes = {}
    count = None
    for page in range(1, 101):
        data = h.server.provider.call(
            "/hsapi/resource/" + rid + "/files/", token=token, params={"page": page}
        )
        if count is None:
            count = int(data["count"])
            h.metrics["catalog_total"] = count
        if count != data["count"]:
            raise ValueError
        for item in data["results"]:
            path = unquote(urlsplit(item["url"]).path, errors="strict")
            _, sep, name = path.partition("/" + base)
            if not sep or base + name in sizes or int(item["size"]) < 0:
                raise ValueError
            sizes[base + name] = int(item["size"])
        h.metrics["catalog_rows"] = len(sizes)
        if not data["next"]:
            if len(sizes) != count:
                raise ValueError
            return sizes
    raise ValueError


def read(h, sid, rid, token, q, path=None):
    from owned import access

    require(h.command == "GET")
    h.trace_stage = "location"
    h.browse_only = True
    h.read_only = True
    base = bind(h, sid, rid, token)
    bucket = h.owned[2]["bucket"]
    if path is None:
        prefix = q.get("prefix", [""])[0]
        require(prefix.startswith(base) and prefix.endswith("/") and q.get("list-type") == ["2"])
        require(prefix == base or visible(prefix[len(base) : -1]))
    else:
        name = unquote(path[len("/data/contents/") :], errors="strict")
        require(visible(name))
    try:
        h.read_only = True
        h.trace_stage = "delegation"
        start = time.monotonic()
        with h.server.remote(h) as client:
            h.metrics["credential_ms"] = int((time.monotonic() - start) * 1000)
            start = time.monotonic()
            h.trace_stage = "s3_list"
            sizes = {}
            tags = listing(client, base, sizes, bucket, h.metrics)
            h.metrics.update(upstream=len(tags), list_ms=int((time.monotonic() - start) * 1000))
            if not any(visible(k[len(base) :]) for k in tags):
                h.trace_stage = "catalog"
                sizes = catalog(h, rid, token, base)
                tags = dict.fromkeys(sizes, "")
            h.trace_stage = "projection"
            if path is None:
                keys = [k for k in sorted(tags) if k.startswith(prefix) and visible(k[len(base) :])]
                h.metrics["visible"] = len(keys)
                h.trace_stage = "xml"
                flat = "delimiter" not in q
                folders = (
                    set()
                    if flat
                    else {
                        prefix + k[len(prefix) :].split("/")[0] + "/" for k in keys if "/" in k[len(prefix) :]
                    }
                )

                def tag(k):
                    return f"<ETag>{escape(tags[k])}</ETag>" if tags[k] else ""

                rows = "".join(
                    f"<Contents><Key>{escape(k)}</Key><Size>{sizes[k]}</Size>{tag(k)}</Contents>"
                    for k in keys
                    if flat or "/" not in k[len(prefix) :]
                )
                rows += "".join(
                    f"<CommonPrefixes><Prefix>{escape(folder)}</Prefix></CommonPrefixes>"
                    for folder in sorted(folders)
                )
                body = (
                    f'<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">'
                    f"<Name>pilot-owned</Name><Prefix>{escape(prefix)}</Prefix>"
                    f"<IsTruncated>false</IsTruncated>{rows}</ListBucketResult>"
                ).encode()
                kind = "application/xml"
            else:
                key = base + name
                if key not in tags:
                    return h.result(404, b"NoSuchKey")
                if sizes[key] > 128 * 1024 * 1024:
                    return h.result(413, b"EntityTooLarge")
                if not tags[key]:
                    h.trace_stage = "catalog_download"
                    body = catalog_bytes(h.server.provider, token, bucket, key, sizes[key])
                else:
                    h.trace_stage = "s3_download"
                    obj = client.get_object(Bucket=bucket, Key=key)
                    with closing(obj["Body"]) as stream:
                        body = stream.read(sizes[key] + 1)
                    require(obj["ETag"] == tags[key] and len(body) == sizes[key])
                mime = mimetypes.guess_type(name)[0] or ""
                kind = (
                    "text/plain; charset=utf-8"
                    if mime.startswith("text/")
                    else (
                        mime
                        if mime in ("image/png", "image/jpeg", "image/tiff", "application/pdf")
                        else "application/octet-stream"
                    )
                )
            h.trace_stage = "credential_cleanup"
    except PermissionError:
        return h.result(403, b"AccessDenied")
    except Exception as err:
        h.metrics["upstream_status"] = int(
            getattr(err, "response", {}).get("ResponseMetadata", {}).get("HTTPStatusCode") or 0
        )
        if h.metrics["upstream_status"] == 403:
            return h.result(403, b"AccessDenied")
        return h.result(503, b"ServiceUnavailable")
    h.trace_stage = "reauthorize"
    require(h.server.sessions[sid][0] == token)
    access(h.server.provider, token, rid, h.server.sessions[sid][1])
    require(h.server.sessions[sid][0] == token)
    h.trace_stage = "served"
    h.serve(body, kind)
    return True


def upload(h, path):
    name = unquote(path[len("/data/contents/") :], errors="strict")
    require(visible(name) and "/" not in name and len(name.encode()) <= 255 and name == name.strip())
    require(h.headers.get("Origin") == h.server.origin and not urlsplit(h.path).query)
    require(h.headers.get_all("If-None-Match") == ["*"] and not h.headers.get_all("If-Match"))
    require(not h.headers.get_all("Transfer-Encoding") and not h.headers.get_all("x-amz-copy-source"))
    require(len(h.headers.get_all("Content-Length", [])) == 1)
    size = int(h.headers["Content-Length"])
    require(0 < size <= LIMIT)
    raw = h.rfile.read(size)
    require(len(raw) == size)
    return raw, extract(name, raw)


def initial_inventory(h, rid):
    """Bounded synchronous inventory extraction. No downloads of existing payloads."""
    base = rid + "/data/contents/"
    sizes = {}

    h.read_only = True
    with h.server.remote(h) as client:
        h.baseline = listing(client, base, sizes)
    if not any(visible(k[len(base) :]) for k in h.baseline):
        sid = h.owned[0]
        sizes = catalog(h, rid, h.server.sessions[sid][0], base)
    from raster_jobs import mark

    return mark(
        [
            {
                "@type": "MediaObject",
                "name": k[len(base) :],
                "contentSize": str(sizes[k]),
                "encodingFormat": mimetypes.guess_type(k)[0] or "application/octet-stream",
                "description": str(sizes[k]) + " bytes · imported inventory",
            }
            for k in sorted(sizes)
            if visible(k[len(base) :])
        ]
    )


def catalog_bytes(api, token, bucket, key, size):
    """Request a fresh download for the exact beta catalog key, never an arbitrary URL."""
    import requests
    from urllib.parse import quote

    require(
        bucket == BUCKET
        and not key.endswith(
            ("_resmap.xml", "_meta.xml", "_schema.json", "_schema_values.json", "hs_user_metadata.json")
        )
    )
    result = api.call(
        "/django_s3/rest_download/" + quote(key, safe="/"),
        token=token,
        headers={"X-Requested-With": "XMLHttpRequest", "X-Download-Response": "url"},
    )
    url = result["download_url"]
    u = urlsplit(url)
    hosts = {"storage.googleapis.com", "s3.amazonaws.com", "s3.beta.hydroshare.org"}
    path = unquote(u.path, errors="strict")
    require(
        u.scheme == "https"
        and u.query
        and not u.fragment
        and (
            (u.netloc in hosts and path == "/" + bucket + "/" + key)
            or (
                u.netloc in {bucket + ".storage.googleapis.com", bucket + ".s3.amazonaws.com"}
                and path == "/" + key
            )
        )
    )
    with requests.Session() as session:
        session.trust_env = False
        with session.get(
            url, stream=True, allow_redirects=False, timeout=20, headers={"Accept-Encoding": "identity"}
        ) as response:
            require(
                response.status_code == 200
                and response.headers.get("Content-Encoding", "identity") == "identity"
            )
            body = response.raw.read(size + 1)
            require(len(body) == size)
            return body

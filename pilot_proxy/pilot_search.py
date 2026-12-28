"""Pilot Atlas search. Scope both index reads and pagination to current authority."""

from concurrent.futures import ThreadPoolExecutor
import time
from owned import records, Registered, parallel_reads, edit_restriction
from beta_login import INFO, require


def matches(doc, p):
    def strings(k):
        return [v.casefold() for v in p.get(k, []) if v]

    fields = {
        "keyword": doc.get("keywords") or [],
        "creatorName": [c.get("name", "") for c in doc.get("creator") or []],
        "fundingFunderName": [
            (g.get("funder") or {}).get("name") or g.get("name", "") for g in doc.get("funding") or []
        ],
        "creativeWorkStatus": [(doc.get("creativeWorkStatus") or {}).get("name", "")],
        "contentType": [doc.get("additionalType", "")],
    }
    for key, vals in fields.items():
        needles = strings(key)
        actual = [str(x.get("name", "") if isinstance(x, dict) else x).casefold() for x in vals]
        if needles and not any(
            n in v if key in ("creatorName", "fundingFunderName") else n == v for n in needles for v in actual
        ):
            return False
    coverage = doc.get("temporalCoverage") or {}
    for key, start, end in (
        ("published", "datePublished", "datePublished"),
        ("dateCreated", "dateCreated", "dateCreated"),
        ("dataCoverage", "startDate", "endDate"),
    ):
        source = coverage if key == "dataCoverage" else doc
        for suffix, field in (("Start", end), ("End", start)):
            bound = strings(key + suffix)
            if bound:
                year = str(source.get(field) or "")[:4]
                if not year.isdigit():
                    return False
                if (
                    suffix == "Start"
                    and int(year) < int(bound[0])
                    or suffix == "End"
                    and int(year) > int(bound[0])
                ):
                    return False
    return True


def search(host, sid, p, hints):
    def arg(k, default=""):
        return p.get(k, [default])[0].strip()

    term = arg("term")
    if hints and not term:
        return []
    token, deadline = host.sessions[sid]
    api = host.provider
    start = time.monotonic()
    local = getattr(host, "local_search", False)
    grants = host.grants if local else None
    require(deadline > time.time() and (local or api.call(INFO, token=token)["username"] == "sblack"))

    def authorized(rid):
        prefix = "/hsapi2/resource/" + rid
        perm, share, sys = parallel_reads(
            api,
            token,
            prefix + "/permission/json/",
            prefix + "/sharing_status/json/",
            "/hsapi/resource/" + rid + "/sysmeta/",
        )
        role = perm["permission"]
        if role != "owner":
            return None
        require(sys["resource_id"] == rid)
        if edit_restriction(sys, share["sharing_status"]):
            return None
        return Registered(host, sid, rid).snapshot()

    def check(ids):
        if local:
            allowed = grants.allowed(sid)
            return {
                "urn:hydroshare:" + rid: Registered(host, sid, rid).snapshot()
                for rid in ids
                if rid in allowed
            }
        with ThreadPoolExecutor(max_workers=6) as pool:
            return {d["@id"]: d for d in pool.map(authorized, ids) if d}

    docs = check(sorted(records(host)))
    before = time.monotonic()
    paths = [
        "name",
        "description",
        "keywords",
        "creator.name",
        "contributor.name",
        "hasPart.description",
        "hasPart.subjectOf.additionalType",
        "hasPart.subjectOf.variableMeasured.dataType",
    ]
    if hints:
        paths = {"creator": ["creator.name", "contributor.name"], "subject": ["keywords"]}.get(
            arg("field"), paths
        )
    if host.atlas:
        keys = host.atlas.query_batch(
            list(docs.values()), host.__dict__.setdefault("owned_indexed", {}), term, paths
        )
    else:
        keys = [k for k, d in docs.items() if term.casefold() in str(d).casefold()]
    after = time.monotonic()
    keys = [k for k in keys if k in docs and matches(docs[k], p)]
    sort = arg("sortBy")
    if sort and sort != "relevance":

        def value(k):
            d = docs[k]
            if sort == "creatorName":
                return ((d.get("creator") or [{}])[0].get("name") or "").casefold()
            if sort == "viewCount":
                return int(d.get("viewCount") or 0)
            return str(d.get("dateModified" if sort == "lastModified" else sort) or "").casefold()

        keys.sort(key=value, reverse=arg("order") == "desc")
    size = int(arg("pageSize", "20"))
    offset = int(arg("paginationToken") or ((int(arg("pageNumber", "1")) - 1) * size))
    require(0 < size <= 100 and offset >= 0)
    selected = keys[offset : offset + size]
    verified = check([k.split(":")[-1] for k in selected])
    require(host.sessions.get(sid) == (token, deadline) and time.time() < deadline)
    hits = []
    for n, k in enumerate(selected, offset + 1):
        doc = docs[k]
        if verified.get(k) != doc:
            continue
        hits.append(
            (
                {
                    **{
                        a: doc.get(a, [])
                        for a in ("name", "description", "keywords", "creator", "contributor", "funding")
                    },
                    "highlights": [],
                }
                if hints
                else {"_id": k, "document": [doc], "highlights": [], "paginationToken": str(n)}
            )
        )
    print(
        "pilot_search auth_ms=%d atlas_ms=%d verify_ms=%d"
        % tuple(round(t * 1000) for t in (before - start, after - before, time.monotonic() - after)),
        flush=True,
    )
    return hits

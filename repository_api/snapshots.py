"""Read one generation through the signed proxy. Resolve references explicitly."""

import hashlib
import json
import re

from concurrent.futures import ThreadPoolExecutor
from fastapi import HTTPException, Response


from repository_api.models.files import detail_key, scope, blob, shard
from repository_api.settings import CANONICAL, DATA, RID
from repository_api.semantics import indexes, media, scientific, CONTEXT, manifests


class Snapshot:
    def __init__(self, user, pk, generation=None, protected=False):
        from repository_api.dependencies import proxy_client

        self.client = proxy_client(user, pk)
        self.user, self.pk = user, pk
        from repository_api.dependencies import storage

        self.original = storage(user, pk, CANONICAL, client=self.client)
        self.doc = json.loads(self.original.body)
        self.current_id = (
            self.doc.get("hs:generation")
            or hashlib.sha256(self.original.body).hexdigest()[:32]
        )
        self.original_id = generation or self.current_id
        self.pages = {}
        if generation and not re.fullmatch(RID, generation):
            raise HTTPException(404, "Invalid generation")
        if generation and generation != self.current_id:
            # Historical snapshots contain formerly private material. Require editor rights.
            manifest = self.get(detail_key(generation))
            self.doc = self.get(
                detail_key(generation).replace("manifest.json", "dataset.json"),
                manifest["output"]["sha256"],
            )
        self.inline = self.doc if "hasPart" in self.doc else None
        if self.inline:
            self.adapt_inline()
        self.roots = {k: v["hs:indexDigest"] for k, v in indexes(self.doc).items()}
        if set(self.roots) != {"files", "types"}:
            raise HTTPException(409, "Incomplete inventory")
        if protected:
            # An unversioned current document has no source ledger. Only publication
            # can inspect this state. Protected HTTP reads must still go via S3.
            self.protected = (
                self.get(detail_key(self.original_id))
                if not self.inline or self.inline.get("hs:generation") or generation
                else {}
            )
            if not self.inline:
                self.roots["traces"] = self.protected["traceRoot"]

    def adapt_inline(self):
        """Project immutable legacy data without writing back or inventing trace revisions."""
        original = self.inline
        self.doc = {k: v for k, v in original.items() if k != "hasPart"}
        self.doc["hs:generation"] = self.original_id
        self.legacy = {"files": {}, "types": {}}
        for item in original["hasPart"]:
            token = scope(item["name"])
            file = dict(item)
            typed = file.pop("subjectOf", None)
            sources = file.pop("hs:sources", [])
            file["hs:sources"] = [
                v for v in sources if not v["hs:field"].startswith("subjectOf/")
            ]
            self.legacy["files"][token] = file
            if typed:
                self.legacy["types"][token] = {
                    "subjectOf": typed,
                    "name": item["name"],
                    "hs:sources": [
                        v for v in sources if v["hs:field"].startswith("subjectOf/")
                    ],
                }
                extent = typed.get("spatialCoverage") or {}
                if extent.get("srs", {}).get("code") == "EPSG:4326":
                    self.doc.setdefault("hs:preview", extent)
        refs = {
            k: {
                "count": len(v),
                "sha256": hashlib.sha256(
                    json.dumps(v, sort_keys=True).encode()
                ).hexdigest(),
            }
            for k, v in self.legacy.items()
        }
        self.doc["hs:fileCount"] = len(original["hasPart"])
        self.doc["@context"] = [
            CONTEXT[0],
            {**CONTEXT[1], "hs:preview": {"@id": "hs:preview", "@type": "@json"}},
        ]
        self.doc["subjectOf"] = list(
            manifests(self.pk, self.original_id, self.doc["@id"], refs)
        ) + original.get("subjectOf", [])

    @staticmethod
    def serialized(value, mime="application/ld+json"):
        body = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()
        return Response(
            body,
            media_type=mime,
            headers={"ETag": '"' + hashlib.sha256(body).hexdigest() + '"'},
        )

    def response(self, full=False):
        if full and self.inline:
            if self.current_id == self.original_id:
                return self.original
            return self.serialized(self.inline)
        doc = dict(self.doc)
        if full:
            # Keep the existing file shape, including raw scientific fields and path scope.
            rows = dict(self.rows("files"))
            for token, typed in self.rows("types"):
                file = rows[token]
                rows[token] = {
                    **file,
                    "subjectOf": typed["subjectOf"],
                    "hs:sources": file["hs:sources"] + typed["hs:sources"],
                }
            doc["hasPart"] = [rows[token] for token in sorted(rows)]
        else:
            doc.pop("hs:manifest", None)
        return self.serialized(doc)

    def detail_response(self, name):
        if name:
            return self.serialized(self.trace(name), "application/json")
        doc = dict(self.protected)
        if not self.inline:
            for _, trace in self.rows("traces"):
                doc["inputs"].update(trace["inputs"])
                doc["values"].extend(trace["values"])
        return self.serialized(doc, "application/json")

    def get(self, key, sha=None):
        from repository_api.dependencies import storage

        raw = storage(self.user, self.pk, key, client=self.client).body
        if sha and hashlib.sha256(raw).hexdigest() != sha:
            raise HTTPException(409, "Inconsistent inventory page")
        return json.loads(raw)

    def load(self, kind, sha):
        if sha not in self.pages:
            self.pages[sha] = self.get(blob(kind, sha), sha)
        return self.pages[sha]

    def row(self, kind, token):
        if self.inline:
            return self.legacy[kind].get(token)
        root = self.load(kind, self.roots[kind])
        ref = root.get(shard(token))
        return self.load(kind, ref["sha256"]).get(token) if ref else None

    def rows(self, kind):
        if self.inline:
            yield from self.legacy[kind].items()
            return
        root = self.load(kind, self.roots[kind])
        with ThreadPoolExecutor(max_workers=4) as pool:
            for page in pool.map(lambda r: self.load(kind, r["sha256"]), root.values()):
                yield from page.items()

    def part(self, name):
        token = scope(name)
        row = self.row("files", token)
        if not row or row["name"] != name:
            raise HTTPException(
                404, "Not in this snapshot. Check the live directory for pending files."
            )
        typed = self.row("types", token)
        if typed:
            return {
                **row,
                "subjectOf": typed["subjectOf"],
                "hs:sources": row["hs:sources"] + typed["hs:sources"],
            }
        return row

    def trace(self, name):
        if self.inline:
            self.part(name)
            return self.protected
        detail = self.row("traces", scope(name))
        if not detail:
            raise HTTPException(404, "Unknown file")
        return {"@context": self.protected["@context"], **detail}

    def graph(self, kind):
        dataset = {"@id": self.doc["@id"], "@type": "Dataset"}
        nodes = []
        if kind in ("files", "export"):
            rows = dict(self.rows("files"))
            file_nodes = {token: media(self.pk, row) for token, row in rows.items()}
            dataset["hasPart"] = list(file_nodes.values())
        if kind in ("types", "export"):
            for token, typed in self.rows("types"):
                file = (
                    file_nodes[token]
                    if kind == "export"
                    else media(self.pk, self.row("files", token))
                )
                node = scientific(file["@id"], typed)
                if kind == "export":
                    file["subjectOf"] = node
                else:
                    nodes.append(
                        {"@id": file["@id"], "@type": "MediaObject", "subjectOf": node}
                    )
        if kind == "export":
            return {
                **{k: v for k, v in self.doc.items() if k != "hs:manifest"},
                **dataset,
            }
        return {
            "@context": CONTEXT,
            "@graph": [indexes(self.doc)[kind], dataset, *nodes],
        }

    def check_publication(self):
        from repository_api.dependencies import current_sidecar, storage

        expected = {r["name"]: r for _, r in self.rows("files")}
        live = {
            item["Key"].split("/", 3)[-1]: item["ETag"]
            for page in self.client.get_paginator("list_objects_v2").paginate(
                Bucket=DATA, Prefix=self.pk + "/data/contents/"
            )
            for item in page.get("Contents", [])
        }
        if live.keys() != expected.keys() or any(
            row.get("etag") and live[name] != row["etag"]
            for name, row in expected.items()
        ):
            raise HTTPException(409, "Wait for inventory merge")
        for name, row in expected.items():
            if not row.get("etag"):
                raw = storage(
                    self.user, self.pk, "data/contents/" + name, client=self.client
                ).body
                if hashlib.sha256(raw).hexdigest() != row["sha256"]:
                    raise HTTPException(409, "Wait for matching file extraction")
            if not self.row("types", scope(name)):
                continue
            key = current_sidecar(self.user, self.pk, row)
            source = self.trace(name).get("inputs", {}).get(scope(name) + ":user", {})
            try:
                actual = storage(self.user, self.pk, key, client=self.client).headers[
                    "etag"
                ]
            except HTTPException as exc:
                if exc.status_code != 404:
                    raise
                actual = None
            if actual != source.get("etag"):
                raise HTTPException(409, "Wait for file metadata merge")

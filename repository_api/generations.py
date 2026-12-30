"""Single-worker S3 generations. The live canonical object also points to its manifest."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid4
from botocore.exceptions import ClientError
from repository_api.models.files import RasterEdits, detail_key, scope, sidecar

from repository_api.settings import AUTHORED, CANONICAL, META, ENABLED, schema

CONTEXT = {
    "prov": "http://www.w3.org/ns/prov#",
    "hs": "https://www.hydroshare.org/terms/",
}
POLICY = {
    "version": "raster-1",
    "keywords": "trim-casefold-first-display-v1",
    "scope": "file-path-sha256-with-create-identity-v2",
    "editable": {
        "name": "name",
        "description": "description",
        "bandName": "variableMeasured/band:1/name",
        "unit": "variableMeasured/band:1/unit",
    },
}


def encode(doc):
    return json.dumps(
        doc, sort_keys=True, allow_nan=False, separators=(",", ":")
    ).encode()


def digest(data):
    return sha256(data).hexdigest()


def link(value):
    return {"@id": value}


def keywords(extracted, edits):
    suppressed = {s.strip().casefold() for s in edits.get("suppress", [])}
    result = {}
    for source, values in (
        ("user", edits.get("keywords", [])),
        ("extracted", extracted),
    ):
        for raw in values:
            value = raw.strip()
            key = value.casefold()
            if not key:
                continue
            record = result.setdefault(
                key, {"value": value, "sources": [], "suppressed": False}
            )
            if source == "extracted" and key in suppressed:
                record["suppressed"] = True
            elif source not in record["sources"]:
                record["sources"].append(source)
    return result


def merge_file(raw, edits, trace):
    part = deepcopy(raw)
    for field in (
        "name",
        "hs:fileIdentity",
        "etag",
        "sha256",
        "contentSize",
        "encodingFormat",
    ):
        if field in part:
            trace(field, ["system"], "protected")
    dataset = part.get("subjectOf")
    if not dataset:
        return part
    bands = dataset["variableMeasured"]
    for key in ("dimensions", "spatialCoverage", "additionalType"):
        if key in dataset:
            trace("subjectOf/" + key, ["extracted"], "protected")
    for i, band in enumerate(bands, 1):
        for key in band:
            if i == 1 and key in ("name", "unit"):
                continue
            trace(
                f"subjectOf/variableMeasured/band:{i}/{key}", ["extracted"], "protected"
            )
    for field, path in POLICY["editable"].items():
        target = bands[0] if "/" in path else dataset
        key = path.split("/")[-1]
        location = "subjectOf/" + path
        if field in edits.get("clear", []):
            target.pop(key, None)
            trace(location, ["user"], "cleared", field)
        elif field in edits:
            state = "overridden" if key in target else "authored"
            target[key] = edits[field]
            trace(location, ["user"], state, field)
        elif key in target:
            trace(location, ["extracted"], "inherited", field)
    merged = keywords(dataset.get("keywords", []), edits)
    if merged:
        dataset["keywords"] = []
        for key, record in merged.items():
            if record["suppressed"]:
                trace(
                    "subjectOf/keywords/" + digest(key.encode()),
                    ["user"],
                    "suppressed",
                    "suppress",
                    key,
                )
            if record["sources"]:
                dataset["keywords"].append(record["value"])
                trace(
                    "subjectOf/keywords/" + digest(key.encode()),
                    record["sources"],
                    "selected",
                    "keywords",
                    key,
                )
    return part


class Generation:
    def __init__(self, s3, rid, now):
        self.s3 = s3
        self.root = rid + "/"
        self.id = uuid4().hex
        self.now = now
        self.activity = link("urn:hs:merge:" + self.id)
        self.inputs = {}
        self.traces = []
        self.observed = {}
        self.hashes = {}
        self.previous = self.fetch(CANONICAL, optional=True)
        self.prior = self.observed.pop(CANONICAL)
        self.resource = self.source("resource", "user", AUTHORED)

    def fetch(self, key, optional=False):
        try:
            result = self.s3.get_object(Bucket=META, Key=self.root + key)
        except ClientError as exc:
            if (
                not optional
                or exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404
            ):
                raise
            self.observed[key] = None
            return None
        self.observed[key] = result["ETag"]
        raw = result["Body"].read()
        if key == CANONICAL:
            self.previous_bytes = raw
        self.hashes[key] = digest(raw)
        return json.loads(raw)

    def source(self, token, kind, key, optional=False):
        value = self.fetch(key, optional)
        if value is None:
            return {}
        revision = digest((self.root + key + "$" + self.hashes[key]).encode())
        receipt = None
        if kind == "user":
            fingerprint = digest((key + "$" + self.hashes[key]).encode())
            receipt = self.fetch(".hsmetadata/receipts/" + fingerprint + ".json", True)
        self.inputs[token + ":" + kind] = {
            "producer": {
                "user": "local user",
                "system": "repository",
                "extracted": "hs_extract",
            }[kind],
            "receipt": receipt,
            "sourceSha256": self.hashes[key],
            "@id": "urn:hs:input:" + kind + ":" + revision,
            "@type": "prov:Entity",
            "key": key,
            "etag": self.observed[key],
            "sha256": digest(encode(value)),
            "value": value,
            "captured": self.now,
        }
        return value

    def trace(self, token, summary):
        def record(path, sources, state, field=None, normalized=None):
            def ref(kind):
                return link(
                    self.inputs[token + ":" + kind]["@id"]
                    + "#"
                    + (field if kind == "user" and field else path)
                )

            item = {
                "hs:field": path,
                "hs:source": sources,
                "hs:selection": state,
                "prov:wasDerivedFrom": [ref(s) for s in sources],
            }
            if normalized:
                item["hs:normalizedValue"] = normalized
            if state != "suppressed":
                summary.append(item)
            detail = {
                **item,
                "@id": "urn:hs:"
                + self.id
                + ":"
                + token
                + ":"
                + digest((path + "#" + state).encode()),
                "@type": "prov:Entity",
                "hs:scope": token,
                "prov:wasGeneratedBy": self.activity,
            }
            if state in ("overridden", "cleared", "suppressed"):
                detail["hs:superseded"] = [ref("extracted")]
            self.traces.append(detail)

        return record

    def system(self, token, key, value):
        self.s3.put_object(Bucket=META, Key=self.root + key, Body=encode(value))
        self.source(token, "system", key)

    def file(self, key):
        token = key.split("/")[-1].split(".")[0]
        raw = self.source(token, "extracted", key)
        self.inputs[token + ":extracted"]["fileSha256"] = raw["sha256"]
        if scope(raw["name"]) != token:
            raise ValueError("File scope mismatch")
        if "GeoTIFF" not in ENABLED:
            raw = deepcopy(raw)
            raw.pop("subjectOf", None)
        self.system(
            token,
            f".hsmetadata/files/{token}/system_metadata.json",
            {k: v for k, v in raw.items() if k != "subjectOf"},
        )
        edits = {}
        if "subjectOf" in raw:
            edits = self.source(
                token, "user", sidecar(token, raw.get("hs:fileIdentity")), True
            )
            RasterEdits.model_validate(edits)
        summary = []
        part = merge_file(raw, edits, self.trace(token, summary))
        part["hs:scope"] = token
        part["hs:sources"] = summary
        return part

    def retain(self, key, data):
        self.s3.put_object(Bucket=META, Key=self.root + key, Body=data, IfNoneMatch="*")
        result = self.s3.get_object(Bucket=META, Key=self.root + key)
        if result["Body"].read() != data:
            raise ValueError("Generation verification failed")

    def predecessor(self):
        if not self.previous:
            return None
        if self.previous.get("hs:generation"):
            return self.previous["hs:generation"]
        # Records from before generation tracking get a content-derived ID.
        # Archive the exact observed bytes once. Never invent source revisions.
        version = self.hashes[CANONICAL][:32]
        key = detail_key(version)
        output = key.replace("manifest.json", "dataset.json")
        receipt = {
            "generation": version,
            "legacy": True,
            "predecessor": None,
            "output": {"key": output, "sha256": self.hashes[CANONICAL]},
            "inputs": {},
            "values": [],
            "activity": {},
            "policy": {},
        }
        for name, data in ((output, self.previous_bytes), (key, encode(receipt))):
            try:
                self.retain(name, data)
            except ClientError as exc:
                if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 412:
                    raise
                actual = self.s3.get_object(Bucket=META, Key=self.root + name)[
                    "Body"
                ].read()
                if actual != data:
                    raise ValueError("Conflicting historical object") from exc
        return version

    def promote(self, doc, batch=None):
        if "hasPart" in doc:
            previous_files = {
                p["name"] for p in (self.previous or {}).get("hasPart", [])
            }
            for name in previous_files - {p["name"] for p in doc["hasPart"]}:
                if not self.fetch(
                    ".hsmetadata/deleted/" + scope(name) + ".json", optional=True
                ):
                    raise ValueError("Missing extraction input")
        system = {
            k: v for k, v in doc.items() if k not in self.resource and k != "hasPart"
        }

        self.system("resource", ".hsmetadata/system_metadata.json", system)
        summary = []
        record = self.trace("resource", summary)
        for key in self.resource:
            record(key, ["user"], "authored")
        for key in system:
            if not key.startswith("@"):
                record(key, ["system"], "protected")
        doc.update(
            {
                "@context": [
                    "https://schema.org",
                    {**CONTEXT, "hs:preview": {"@id": "hs:preview", "@type": "@json"}},
                ],
                "hs:sources": summary,
                "hs:generation": self.id,
                "hs:manifest": link(
                    "/api/resources/" + self.root + "generations/" + self.id
                ),
                "prov:wasGeneratedBy": self.activity,
            }
        )
        key = detail_key(self.id)
        output = key.replace("manifest.json", "dataset.json")
        data = encode(doc)
        manifest = {
            "@context": {
                **CONTEXT,
                "values": "hs:values",
                "activity": "hs:activity",
                "inputs": {"@id": "hs:inputs", "@type": "@json"},
            },
            "@id": "urn:hs:generation:" + self.id,
            "@type": "prov:Entity",
            "generation": self.id,
            "predecessor": self.predecessor(),
            "processed": self.now,
            "inputs": self.inputs,
            "traceRoot": getattr(self, "trace_root", None),
            "values": self.traces,
            "activity": {
                **self.activity,
                "@type": "prov:Activity",
                "prov:used": [link(x["@id"]) for x in self.inputs.values()],
            },
            "prov:wasGeneratedBy": self.activity,
            "prov:wasDerivedFrom": [
                {"@id": x["@id"], "@type": "prov:Entity"} for x in self.inputs.values()
            ],
            "policy": POLICY,
            "enabled": ENABLED,
            "schemas": {"resource": schema, "raster": RasterEdits.model_json_schema()},
            "build": {
                p.name: digest(p.read_bytes())
                for p in (
                    Path(__file__),
                    Path("repository_api/jobs.py"),
                    Path("repository_api/inventory.py"),
                    Path("repository_api/semantics.py"),
                    Path("hs_extract/standalone_raster.py"),
                )
            },
            "output": {"key": output, "sha256": digest(data)},
        }
        self.retain(output, data)
        self.retain(key, encode(manifest))
        for name, etag in self.observed.items():
            try:
                actual = self.s3.head_object(Bucket=META, Key=self.root + name)["ETag"]
            except ClientError as exc:
                if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
                    raise
                actual = None
            if actual != etag:
                raise ValueError("Input changed before promotion")
        condition = {"IfMatch": self.prior} if self.prior else {"IfNoneMatch": "*"}
        self.s3.put_object(
            Bucket=META,
            Key=self.root + CANONICAL,
            Body=data,
            ContentType="application/ld+json",
            **({"Metadata": {"batch": batch}} if batch else {}),
            **condition,
        )

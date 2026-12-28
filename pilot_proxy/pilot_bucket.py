"""Deployment-owned immutable metadata snapshots. No user session credential inputs."""

import base64
import hashlib
import json
import os
import re
import tempfile
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit
import boto3
from botocore.config import Config
from beta_login import require
from remote_store import BUCKET
from conditional_store import Conflict

NAMES = {"dataset_metadata.json", "user_metadata.json", "provenance.json", "extracted.json", "inventory.json"}
ID = re.compile("[a-f0-9]{32}")
LIMIT = 16 * 1024 * 1024


def config():
    env = os.environ
    if env.get("PILOT_STORE", "filesystem") == "filesystem":
        return None
    require(env["PILOT_STORE"] == "s3")
    endpoint = env["PILOT_STORE_ENDPOINT"]
    u = urlsplit(endpoint)
    require(
        u.hostname
        and not u.username
        and not u.password
        and u.path in ("", "/")
        and not u.query
        and not u.fragment
    )
    require(u.scheme == "https" or (u.scheme == "http" and u.hostname == "127.0.0.1"))
    require(not u.hostname.rstrip(".").endswith("hydroshare.org"))
    profile = env.get("PILOT_STORE_PROFILE")
    if profile:
        require(profile != "default")
        session = boto3.Session(profile_name=profile)
    else:
        key = env["PILOT_STORE_ACCESS_KEY_ID"]
        secret = env["PILOT_STORE_SECRET_ACCESS_KEY"]
        require(key and secret)
        session = boto3.Session(
            aws_access_key_id=key,
            aws_secret_access_key=secret,
            aws_session_token=env.get("PILOT_STORE_SESSION_TOKEN"),
        )
    client = session.client(
        "s3",
        endpoint_url=endpoint,
        region_name=env.get("PILOT_STORE_REGION", "us-east-1"),
        config=Config(
            signature_version="s3v4",
            proxies={},
            connect_timeout=4,
            read_timeout=15,
            retries={"total_max_attempts": 1},
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
        ),
    )

    def fixed_host(request, **kwargs):
        require(urlsplit(request.url).netloc == u.netloc and request.method in ("GET", "PUT"))

    client.meta.events.register("before-send.s3", fixed_host)
    return Store(client, env["PILOT_STORE_BUCKET"], env["PILOT_STORE_PREFIX"])


def files_at(folder):
    return {name: (folder / name).read_bytes() for name in NAMES if (folder / name).is_file()}


class Store:
    def __init__(self, client, bucket, prefix):
        require(bucket != BUCKET and re.fullmatch("[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", bucket))
        require(all(re.fullmatch("[A-Za-z0-9_-]+", x) for x in prefix.rstrip("/").split("/")))
        self.client, self.bucket, self.prefix = client, bucket, prefix.rstrip("/") + "/"
        self.heads = {}

    def read(self, key):
        obj = self.client.get_object(Bucket=self.bucket, Key=key)
        with closing(obj["Body"]) as body:
            raw = body.read(LIMIT + 1)
        require(len(raw) <= LIMIT and obj["Metadata"]["sha256"] == hashlib.sha256(raw).hexdigest())
        return raw

    def keys(self, prefix):
        pages = self.client.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=prefix)
        return sorted(item["Key"] for page in pages for item in page.get("Contents", []))

    def check(self, rid):
        require(ID.fullmatch(rid))
        keys = self.keys(self.prefix + rid + "/")
        if (keys[-1] if keys else None) != self.heads.get(rid):
            raise Conflict

    def save(self, rid, files, inventory=None):
        self.check(rid)
        require(
            set(files) <= NAMES
            and {"user_metadata.json", "dataset_metadata.json", "provenance.json"} <= files.keys()
        )
        require(json.loads(files["dataset_metadata.json"])["@id"] == "urn:hydroshare:" + rid)
        prev = self.heads.get(rid)
        n = 1 if not prev else int(prev.split("/")[-1].split(".")[0]) + 1
        key = self.prefix + rid + f"/{n:012d}.json"
        payload = dict(
            version=1,
            resource=rid,
            previous=prev,
            verified=inventory,
            files={k: base64.b64encode(v).decode() for k, v in files.items()},
        )
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        require(len(raw) <= LIMIT)
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=raw,
            ContentType="application/json",
            IfNoneMatch="*",
            Metadata={"sha256": hashlib.sha256(raw).hexdigest()},
        )
        require(self.read(key) == raw)
        self.heads[rid] = key

    def restore(self, overlay):
        # A nonmatching cache is never replaced. Start with an empty cache or reconcile explicitly.
        for key in self.keys(self.prefix):
            rid, filename = key[len(self.prefix) :].split("/")
            require(ID.fullmatch(rid) and re.fullmatch(r"[0-9]{12}\.json", filename))
            self.heads[rid] = key
        for root in overlay.iterdir():
            if ID.fullmatch(root.name):
                require(not (root / "uncertain").exists())
                if (root / "current").exists() or (root / "local").exists():
                    require(root.name in self.heads)
        for rid, key in self.heads.items():
            raw = self.read(key)
            state = json.loads(raw)
            require(state["version"] == 1 and state["resource"] == rid)
            files = {k: base64.b64decode(v, validate=True) for k, v in state["files"].items()}
            require(
                set(files) <= NAMES
                and {"dataset_metadata.json", "user_metadata.json", "provenance.json"} <= files.keys()
            )
            require(json.loads(files["dataset_metadata.json"])["@id"] == "urn:hydroshare:" + rid)
            inventory = state["verified"]
            managed = inventory is not None
            if managed:
                require(
                    isinstance(inventory, dict)
                    and all(k.startswith(rid + "/data/contents/") for k in inventory)
                )
            else:
                require("inventory.json" in files)
            root = overlay / rid
            if root.exists():
                require((root / "current").exists() == managed)
                name = (root / "current").read_text() if managed else "local"
                require(not managed or ID.fullmatch(name))
                require(files_at(root / name) == files)
                if managed:
                    require(json.loads((root / "verified.json").read_bytes()) == inventory)
                continue
            with tempfile.TemporaryDirectory(dir=overlay) as tmp:
                stage = Path(tmp) / rid
                name = hashlib.sha256(raw).hexdigest()[:32] if managed else "local"
                folder = stage / name
                folder.mkdir(parents=True, mode=0o700)
                for k, v in files.items():
                    (folder / k).write_bytes(v)
                if managed:
                    (stage / "current").write_text(name)
                    (stage / "verified.json").write_text(json.dumps(inventory))
                stage.rename(root)

    def import_one(self, overlay, rid):
        require(ID.fullmatch(rid))
        root = overlay / rid
        require(not (root / "uncertain").exists() and not self.keys(self.prefix + rid + "/"))
        if (root / "current").exists():
            version = (root / "current").read_text()
            require(ID.fullmatch(version))
            self.save(rid, files_at(root / version), json.loads((root / "verified.json").read_bytes()))
        else:
            self.save(rid, files_at(root / "local"))

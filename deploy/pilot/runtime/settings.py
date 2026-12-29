import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).parent
zones = json.loads((ROOT / "zones.json").read_text())
META = "pilot-metadata"
LOCAL = "http://minio:9000"
resources = {}
for zone, cfg in zones.items():
    if not re.fullmatch("[a-z][a-z0-9-]+", zone) or zone in ("metadata", "minio", "overlay"):
        raise ValueError("Invalid zone")
    if cfg.get("remote"):
        if cfg["aws_s3_endpoint_url"] != "https://s3.beta.hydroshare.org":
            raise ValueError("Only beta is supported")
        continue
    rid = cfg["resource"]
    if cfg["aws_s3_endpoint_url"] != LOCAL or rid in resources or not re.fullmatch("[a-f0-9]{32}", rid):
        raise ValueError("Invalid local binding")
    resources[rid] = zone
if len({META, *[z["bucket_name"] for z in zones.values()]}) != len(zones) + 1:
    raise ValueError("Buckets must be unique")


def secret(name):
    directory = Path("/run/pilot") if ROOT == Path("/pilot") else ROOT.parent / ".local"
    group = {"minio": ""}.get(name, "users")
    return (directory / group / name).read_text().strip()


def configure():
    creds = dict(aws_access_key_id="pilotadmin", aws_secret_access_key=secret("minio"), region="us-east-1")
    config = {"metadata": dict(creds, bucket_name=META, aws_s3_endpoint_url=LOCAL)}
    for name, zone in zones.items():
        if not zone.get("remote"):
            config[name] = dict(zone, **creds)
    os.environ["S3_ZONE_CONFIG"] = json.dumps(config)
    return config


beta_rid = os.getenv("PILOT_BETA_RID", "")
beta = bool(beta_rid) or os.getenv("PILOT_HYDROSHARE") == "1"
if beta_rid and (not re.fullmatch("[0-9a-f]{32}", beta_rid) or beta_rid in resources):
    raise ValueError("Invalid beta binding")


def zone_for(rid):
    if (
        beta
        and re.fullmatch("[0-9a-f]{32}", rid)
        and rid not in resources
        and (not beta_rid or rid == beta_rid)
    ):
        return "overlay"
    return resources.get(rid)


def safe_file(name):
    return bool(
        name
        and not any(not p or p.startswith(".") for p in name.split("/"))
        and not any(ord(c) < 32 or c in "<>\\" for c in name)
    )

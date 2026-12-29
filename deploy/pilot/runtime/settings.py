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
    group = {"minio": "", "beta.json": "remote"}.get(name, "users")
    return (directory / group / name).read_text().strip()


def configure(remote=False):
    creds = dict(aws_access_key_id="pilotadmin", aws_secret_access_key=secret("minio"), region="us-east-1")
    config = {"metadata": dict(creds, bucket_name=META, aws_s3_endpoint_url=LOCAL)}
    for name, zone in zones.items():
        if zone.get("remote"):
            if remote and beta_rid and (Path("/run/pilot/remote/beta.json")).exists():
                key = json.loads(secret("beta.json"))
                if key["resource"] != beta_rid or not key["access"].startswith("sblack:"):
                    raise ValueError("Beta delegation does not match binding")
                config[name] = dict(
                    zone,
                    aws_access_key_id=key["access"],
                    aws_secret_access_key=key["secret"],
                    region="us-east-1",
                )
        else:
            config[name] = dict(zone, **creds)
    os.environ["S3_ZONE_CONFIG"] = json.dumps(config)
    return config


beta_rid = os.getenv("PILOT_BETA_RID", "")
if beta_rid:
    if not re.fullmatch("[0-9a-f]{32}", beta_rid) or beta_rid in resources:
        raise ValueError("Invalid beta binding")
    resources[beta_rid] = "overlay"

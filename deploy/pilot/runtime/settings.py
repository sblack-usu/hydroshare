import json
import os
import re
from uuid import UUID, uuid5, NAMESPACE_URL
from pathlib import Path

ROOT = Path(__file__).parent
zones = json.loads((ROOT / "zones.json").read_text())
META = "pilot-metadata"
LOCAL = "http://minio:9000"
resources = {}
creation_zones = set()
defaults = [name for name, cfg in zones.items() if cfg.get("default") is True]
if len(defaults) != 1:
    raise ValueError("Select exactly one default local creation zone")
default_zone = defaults[0]
for zone, cfg in zones.items():
    if not re.fullmatch("[a-z][a-z0-9-]+", zone) or zone in (
        "metadata",
        "minio",
        "overlay",
    ):
        raise ValueError("Invalid zone")
    if cfg.get("creation") is True:
        if (
            cfg.get("remote")
            or "resource" in cfg
            or cfg["aws_s3_endpoint_url"] != LOCAL
        ):
            raise ValueError("Creation requires a dedicated local bucket")
        creation_zones.add(zone)
        continue
    if cfg.get("remote"):
        if cfg["aws_s3_endpoint_url"] != "https://s3.beta.hydroshare.org":
            raise ValueError("Only beta is supported")
        continue
    rid = cfg["resource"]
    if (
        cfg["aws_s3_endpoint_url"] != LOCAL
        or rid in resources
        or not re.fullmatch("[a-f0-9]{32}", rid)
    ):
        raise ValueError("Invalid local binding")
    resources[rid] = zone
if default_zone not in creation_zones:
    raise ValueError("Default zone must allow creation")
if len({META, *[z["bucket_name"] for z in zones.values()]}) != len(zones) + 1:
    raise ValueError("Buckets must be unique")


def secret(name):
    directory = Path("/run/pilot") if ROOT == Path("/pilot") else ROOT.parent / ".local"
    group = {"minio": ""}.get(name, "users")
    return (directory / group / name).read_text().strip()


def configure():
    creds = dict(
        aws_access_key_id="pilotadmin",
        aws_secret_access_key=secret("minio"),
        region="us-east-1",
    )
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


# Never interpret a local ID as a HydroShare ID. The namespace pins routing
# and the ACL to the original zone and authenticated principal across restarts.
LOCAL_ID = r"local\.([a-z][a-z0-9-]+)\.([a-z][a-z0-9-]+)\.([a-f0-9]{32})"
RID = rf"(?:[a-f0-9]{{32}}|{LOCAL_ID})"


def local_id(user, nonce):
    if not re.fullmatch("[a-f0-9]{32}", nonce) or UUID(hex=nonce).version != 4:
        raise ValueError("Invalid creation identifier")
    return f"local.{default_zone}.{user}.{nonce}"


def local_guid(rid):
    # The nonce is a random UUIDv4. Qualify it with the original zone and
    # principal so two tenants reusing a request key cannot share an identity.
    return uuid5(NAMESPACE_URL, "urn:hydroshare:pilot:" + rid).urn


def binding_for(rid):
    local = re.fullmatch(LOCAL_ID, rid)
    if local:
        zone, user, nonce = local.groups()
        allowed = user == "overlay" if beta else user in resources.values()
        if zone in creation_zones and allowed and UUID(hex=nonce).version == 4:
            return zone, user
        return None, None
    if (
        beta
        and re.fullmatch("[0-9a-f]{32}", rid)
        and rid not in resources
        and (not beta_rid or rid == beta_rid)
    ):
        return "overlay", "overlay"
    return resources.get(rid), resources.get(rid)


def owner_for(rid):
    return binding_for(rid)[1]


def zone_for(rid):
    return binding_for(rid)[0]


def safe_file(name):
    return bool(
        name
        and not any(not p or p.startswith(".") for p in name.split("/"))
        and not any(ord(c) < 32 or c in "<>\\" for c in name)
    )

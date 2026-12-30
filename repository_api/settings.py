from pathlib import Path
import json
import os

MANAGED = bool(os.getenv("HS_GCS_DATA"))
LOCAL = "https://storage.googleapis.com" if MANAGED else "http://minio:9000"
META = "repo-metadata"
DATA = "repo-data"
RID = "[a-f0-9]{32}"
PROFILE = os.environ.get("PROFILE", "generic")
if PROFILE not in ("generic", "scientific"):
    raise ValueError("Unknown profile")


schema = json.loads(Path("/schemas/resource_edit_schema.json").read_text())
fields = {k: v for k, v in schema["properties"].items() if not v.get("readOnly")}
schema.update(properties=fields, required=["name"], additionalProperties=False)
fields["name"].update(minLength=1, maxLength=300, pattern=r"\S")
fields["description"].update(maxLength=8000)
fields["keywords"].update(maxItems=50)

fields["keywords"].pop("minItems", None)
fields["keywords"]["items"]["maxLength"] = 128
CATALOG = {"file": {"extensions": []}, "GeoTIFF": {"extensions": [".tif", ".tiff"]}}
PROFILES = {"generic": ["file"], "scientific": ["file", "GeoTIFF"]}
ENABLED = {name: CATALOG[name] for name in PROFILES[PROFILE]}
AUTHORED = ".hsmetadata/user_metadata.json"
CANONICAL = ".hsjsonld/dataset_metadata.json"


def configure():
    config = {
        name: dict(
            bucket_name=bucket,
            **(
                {}
                if MANAGED
                else dict(
                    aws_access_key_id="repoadmin",
                    aws_secret_access_key=os.environ["STORE_KEY"],
                )
            ),
            region="us-east-1",
            aws_s3_endpoint_url=LOCAL,
        )
        for name, bucket in (("metadata", META), ("files", DATA))
    }
    os.environ["S3_ZONE_CONFIG"] = json.dumps(config)
    return config

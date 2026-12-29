from pydantic import BaseModel, ConfigDict, Field
from typing import Annotated
import json
import os

LOCAL = "http://minio:9000"
META = "repo-metadata"
DATA = "repo-data"
RID = "[a-f0-9]{32}"
PROFILE = os.environ.get("PROFILE", "generic")
if PROFILE not in ("generic", "scientific"):
    raise ValueError("Unknown profile")


class Metadata(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(pattern=r"\S", max_length=300)
    creator: str = Field(default="", max_length=300, pattern=r"\S")
    description: str = Field(default="", max_length=8000)
    keywords: list[Annotated[str, Field(max_length=128)]] = Field(
        default_factory=list, max_length=50
    )


schema = Metadata.model_json_schema()
CATALOG = {"file": {"extensions": []}, "GeoTIFF": {"extensions": [".tif", ".tiff"]}}
PROFILES = {"generic": ["file"], "scientific": ["file", "GeoTIFF"]}
ENABLED = {name: CATALOG[name] for name in PROFILES[PROFILE]}
AUTHORED = ".hsmetadata/user_metadata.json"
CANONICAL = ".hsjsonld/dataset_metadata.json"


def configure():
    config = {
        name: dict(
            bucket_name=bucket,
            aws_access_key_id="repoadmin",
            aws_secret_access_key=os.environ["STORE_KEY"],
            region="us-east-1",
            aws_s3_endpoint_url=LOCAL,
        )
        for name, bucket in (("metadata", META), ("files", DATA))
    }
    os.environ["S3_ZONE_CONFIG"] = json.dumps(config)
    return config

"""Schema shared by the S3 proxy, API and worker for a single raster scope."""

from hashlib import sha256
import re
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from repository_api.settings import ENABLED

Text = Annotated[str, Field(min_length=1, max_length=300, pattern=r"\S")]
Keyword = Annotated[str, Field(max_length=128, pattern=r"\S")]


class RasterEdits(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: Text = Field(default_factory=str, title="Dataset title")
    description: Text = Field(default_factory=str, title="Dataset description")
    bandName: Text = Field(default_factory=str, title="Band 1 name")
    unit: Text = Field(default_factory=str, title="Band 1 unit")
    keywords: list[Keyword] = Field(
        default_factory=list, max_length=50, title="Additional keywords"
    )
    suppress: list[Keyword] = Field(
        default_factory=list, max_length=50, title="Hide extracted keywords"
    )
    clear: list[Literal["description", "unit"]] = Field(
        default_factory=list, max_length=2, title="Clear inherited fields"
    )

    @model_validator(mode="after")
    def exclusive(self):
        if self.model_fields_set.intersection(self.clear):
            raise ValueError("A cleared field cannot also have a value")
        return self


def scope(name):
    return sha256(("data/contents/" + name).encode()).hexdigest()


def sidecar(token, identity=None):
    # Pre-upgrade objects keep their original path until deleted.
    suffix = ""
    if identity:
        if not re.fullmatch("[a-f0-9]{32}", identity):
            raise ValueError("Invalid file identity")
        suffix = "/" + identity
    return f".hsmetadata/files/{token}{suffix}/user_metadata.json"


def is_sidecar(key):
    return "GeoTIFF" in ENABLED and bool(
        re.fullmatch(
            r"\.hsmetadata/files/[a-f0-9]{64}(?:/[a-f0-9]{32})?/user_metadata\.json",
            key,
        )
    )


def detail_key(generation):
    return f".hsmetadata/generations/{generation}/manifest.json"


def is_detail(key):
    return bool(
        re.fullmatch(
            r"\.hsmetadata/generations/[a-f0-9]{32}/(?:manifest|dataset)\.json", key
        )
    )


def valid_path(name):
    return (
        0 < len(name.encode()) <= 768
        and len(name.split("/")) <= 16
        and all(
            re.fullmatch(r"[\w-][\w. ()-]{0,179}", segment)
            and not segment.endswith((" ", "."))
            for segment in name.split("/")
        )
    )


def shard(token):
    # Fixed fanout keeps both manifest roots bounded (mean 39 records per leaf at 5k).
    return f"{int(token[:2], 16) >> 1:02x}"


def blob(kind, sha):
    return f".hsjsonld/split/{kind}/{sha}.json"


def split_key(key):
    return bool(re.fullmatch(r"\.hsjsonld/split/(files|types)/[a-f0-9]{64}\.json", key))


def trace_key(key):
    return bool(re.fullmatch(r"\.hsjsonld/split/traces/[a-f0-9]{64}\.json", key))

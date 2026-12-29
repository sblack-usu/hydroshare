"""Offline-only fake provider and S3 reader for tests/mock.yaml."""

from web import app as app
from pathlib import Path
import time
import beta_access
import beta_files
from contextlib import contextmanager
from io import BytesIO
import os

if (
    os.environ.get("PILOT_TEST_FIXTURES") != "1"
    or Path("/run/pilot/credentials.env").exists()
):
    raise RuntimeError("Run with the isolated offline test override only")
rid = "e" * 32
other = "f" * 32
title = "Logan River watershed observations"


class Mock:
    scope = "read write"

    def login(self, callback, state, verifier):
        return "/auth/callback?code=fake&state=" + state

    def exchange(self, callback, code, verifier):
        assert code == "fake"
        return "fake", time.time() + 850

    def call(self, path, token, method="GET", **kw):
        assert method == "GET"
        if path == "/hsapi/userInfo/":
            return {"username": "sblack"}
        if path == "/hsapi/resource/":
            return dict(
                results=[
                    dict(resource_id=rid, resource_title=title),
                    dict(resource_id=other, resource_title="Public example"),
                ],
                next=None,
            )
        if path.endswith("/permission/json/"):
            return dict(permission="owner" if rid in path or other in path else "view")
        if path.endswith("/sharing_status/json/"):
            return dict(sharing_status="private" if rid in path else "published")
        if path.endswith("/sysmeta/"):
            return dict(
                resource_id=rid if rid in path else other,
                resource_type="CompositeResource",
                resource_title=title,
                abstract="Field measurements and elevation data for the Logan River basin. The raster contains terrain observations in UTM zone 12N.",
                authors=["Alex Rivera"],
                public=False,
                published=other in path,
                immutable=False,
                discoverable=False,
            )
        if path.endswith("/elements/"):
            return dict(
                subjects=[
                    dict(value=x) for x in ("hydrology", "watershed", "elevation")
                ],
                relations=[dict(type="isPartOf", value="https://example.org/survey")],
                funding_agencies=[
                    dict(
                        agency_name="River Research Institute",
                        award_title="Watershed survey",
                        award_number="12345",
                    )
                ],
                rights="Creative Commons Attribution https://creativecommons.org/licenses/by/4.0/",
                coverages=[
                    {
                        "type": "point",
                        "value": {"east": -111.8, "north": 41.7, "name": "Logan"},
                    }
                ],
            )
        if path.endswith("/custom/"):
            return {"Station": "Logan 12"}
        raise RuntimeError("unexpected upstream operation")


class Source:
    def list_objects_v2(self, Bucket, Prefix, **kw):
        assert Prefix == rid + "/data/contents/"
        return dict(
            Prefix=Prefix,
            Contents=[
                dict(Key=Prefix + n, ETag="token")
                for n in ("logan.tif", "data/snow.csv", ".hsmetadata/ignore.json")
            ],
            IsTruncated=False,
        )

    def get_object(self, Bucket, Key):
        assert Key == rid + "/data/contents/logan.tif"
        return dict(Body=BytesIO(Path("/logan.tif").read_bytes()))


@contextmanager
def delegated(request, resource):
    assert resource == rid
    yield Source(), "test-bucket"


beta_files.delegated = delegated
beta_access.provider = Mock

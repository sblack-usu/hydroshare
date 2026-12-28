import tempfile
import subprocess
import os
from test_beta_login import running
from remote_store import BUCKET, RID, REV, BASE as PREFIX
from fake_remote import FakeRemote
from beta_page import INFO, BETA, TITLE, Path, time, json
from local_editor import Editor, PilotServer
from full_demo import BASE


class Mock:
    scope = "read write"
    base = "http://127.0.0.1:1"
    count = 0

    def login(self, callback, state, verifier):
        return callback + "?state=" + state + "&code=fixture"

    def exchange(self, callback, code, verifier):
        assert code == "fixture"
        return "test", time.time() + 180

    def call(self, path, *a, **kw):
        if path.startswith("/django_s3/rest_download/"):
            assert path == "/django_s3/rest_download/" + "f" * 32 + "/data/contents/catalog.txt"
            return dict(
                download_url="https://storage.googleapis.com/"
                + BUCKET
                + "/"
                + path.split("/", 3)[3]
                + "?mock=1"
            )
        if path.endswith("/files/"):
            if path.split("/")[3] == "f" * 32:
                return dict(
                    count=1,
                    results=[dict(url="/resource/" + "f" * 32 + "/data/contents/catalog.txt", size=6)],
                    next=None,
                )
            return dict(count=0, results=[], next=None)
        if path == INFO:
            return {"username": "sblack", "id": 42}
        if path == "/my-resources/":
            return {
                "trows": (
                    '<tr class="data-row" v-show="isVisible(\'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\')"><t'
                    'd><a href="/resource/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb/">Shared sample</a></td>'
                    "</tr>"
                )
            }
        if path == "/hsapi/resource/" and "params" in kw:
            page = int(kw["params"]["page"])
            return {
                "results": [
                    {"resource_id": "c" * 32, "resource_title": "Owned sample " + str(page)},
                    {"resource_id": RID, "resource_title": "Original demo"},
                    {"resource_id": "e" * 32, "resource_title": "Inventory sample"},
                ],
                "next": page == 1,
            }
        if path.endswith("/access/"):
            return dict(users=[], groups=[{"group": 10}])
        if "/" + ("b" * 32) + "/permission/" in path:
            return {"permission": "view"}
        if path == "/hsapi/resource/":
            self.count += 1
            return {"resource_id": RID}
        if path.endswith("/sysmeta/"):
            rid = path.split("/")[3]
            return dict(
                resource_id=rid,
                resource_type="CompositeResource",
                resource_title=(
                    "Owned sample 2"
                    if rid == "c" * 32
                    else "Inventory sample" if rid == "e" * 32 else "Second resource"
                ),
                authors=["Alex River"],
                abstract="Imported abstract",
                immutable=rid == "d" * 32,
                public=False,
                published=False,
                discoverable=False,
            )
        if path.endswith("/scimeta/elements/"):
            return dict(
                subjects=[dict(value="rivers")],
                rights=BASE["license"]["name"] + " " + BASE["license"]["url"],
                funding_agencies=[dict(agency_name="Foundation", award_title="Legacy grant")],
            )
        if path.endswith("/scimeta/custom/"):
            return {"Station": "Valley"}
        if path.startswith("/hsapi/resource/s3/") and RID not in path:
            return dict(bucket=BUCKET, zone="hydroshare", prefix=path.split("/")[4] + "/data/contents/")
        if "permission" in path:
            return {"permission": "owner"}
        if "sharing_status" in path:
            return {"sharing_status": "private"}
        if path == "/hsapi/resource/s3/" + RID + "/":
            from remote_store import BUCKET as demo_bucket

            return {"prefix": RID + "/data/contents/", "bucket": demo_bucket, "zone": "hydroshare"}
        raise AssertionError


def seed_designated(host):
    from conditional_store import etag

    root = host.overlay / RID
    version = root / ("a" * 32)
    version.mkdir(parents=True)
    (root / "current").write_text(version.name)
    key = REV + "legacy.json"
    host.remote.data[key] = b"legacy untouched"
    (root / "verified.json").write_text(json.dumps({key: etag(host.remote.data[key])}))
    (version / "user_metadata.json").write_text(json.dumps(host.draft))
    (version / "dataset_metadata.json").write_text(
        json.dumps(
            {
                **host.draft,
                "@id": "urn:hydroshare:" + RID,
                "identifier": ["/resource/" + RID + "/"],
                "url": BETA + "/resource/" + RID + "/",
                "provider": {"@type": "Organization", "name": "HydroShare"},
                "additionalType": "CompositeResource",
                "@type": "Dataset",
                "@context": "https://schema.org",
            }
        )
    )
    (version / "provenance.json").write_text("{}")


def test_page():
    api = Mock()
    with tempfile.TemporaryDirectory() as tmp, running(PilotServer(api, 0)) as host:
        host.RequestHandlerClass = Editor
        from full_discovery import ResourceIndex

        host.atlas = ResourceIndex(os.environ["PILOT_ATLAS"]) if os.getenv("PILOT_ATLAS") else None
        # Start Discover with a genuinely empty Atlas collection. Simulate the
        # cold cache after restart by deferring all indexing to first search.
        if host.atlas:
            import owned

            owned.index_saved = lambda app: None
        host.overlay = Path(tmp)
        host.draft = {**BASE, "name": TITLE}
        host.draft.update(
            funding=[
                {
                    "name": "Grant A",
                    "identifier": "ABC123",
                    "description": "Grant summary",
                    "funder": {"name": "Research Foundation"},
                }
            ],
            relation=[
                {
                    "name": "This resource is described by",
                    "url": "https://example.org/related",
                    "description": "Related study",
                }
            ],
            subjectOf=[{"name": "Project paper", "url": "https://example.org/paper"}],
        )
        host.designated = RID
        host.remote = FakeRemote()
        host.home = host.local_search = True
        seed_designated(host)
        raster = (
            Path(__file__).resolve().parents[2] / "metadata-extractor/tests/test_files/rasters/logan1.tif"
        )
        host.remote.data["e" * 32 + "/data/contents/river.tif"] = raster.read_bytes()
        host.remote.data["d" * 32 + "/data/contents/測定 & débit.txt"] = b"sample"
        host.remote.data["d" * 32 + "/data/contents/Basín/測定.txt"] = b"sample"
        host.remote.data["d" * 32 + "/data/contents/.hsmetadata/never.txt"] = b"hidden"
        from unittest.mock import patch, MagicMock
        from io import BytesIO

        def signed_get(session, url, **kw):
            assert (
                url
                == "https://storage.googleapis.com/"
                + BUCKET
                + "/"
                + "f" * 32
                + "/data/contents/catalog.txt?mock=1"
            )
            assert not kw["allow_redirects"] and "Authorization" not in kw["headers"]
            result = MagicMock()
            result.__enter__.return_value = result
            result.status_code, result.headers, result.raw = 200, {}, BytesIO(b"sample")
            return result

        import requests

        original_get = requests.Session.get

        def fixture_get(session, url, **kw):
            if url.startswith("https://"):
                return signed_get(session, url, **kw)
            return original_get(session, url, **kw)

        with patch.object(requests.Session, "get", fixture_get):
            subprocess.run(
                [
                    "node",
                    "-e",
                    Path(__file__).with_name("editor_browser.cjs").read_text(),
                    host.origin,
                    RID,
                    str(raster),
                ],
                check=True,
            )
        assert len(list(Path(tmp).glob("*/*/provenance.json"))) == 7
        assert [k for k in host.remote.data if k.startswith("e" * 32)] == [
            "e" * 32 + "/data/contents/river.tif"
        ]
        assert host.remote.data["e" * 32 + "/data/contents/river.tif"] == raster.read_bytes()
        assert api.count == 0
        revisions = sorted(k for k in host.remote.data if k.startswith(REV))
        assert (
            revisions == [REV + "legacy.json"]
            and host.remote.data[revisions[0]] == b"legacy untouched"
            and len(host.remote.data) == 7
            and host.remote.active == 0
        )
        assert host.remote.data[PREFIX + "stream (2).txt"].startswith(b"streamflow")
        assert (
            json.loads(
                (
                    host.overlay
                    / RID
                    / (host.overlay / RID / "current").read_text()
                    / "dataset_metadata.json"
                ).read_bytes()
            )["name"]
            == "Pilot watershed"
        )
        pair = json.loads(
            (
                host.overlay / RID / (host.overlay / RID / "current").read_text() / "dataset_metadata.json"
            ).read_bytes()
        )["additionalProperty"][0]
        assert (pair["name"], pair["value"]) == ("Gauge", "Logan River")
        print("PASS checked remote prefix, revisions, canonical, file and cleanup")


if __name__ == "__main__":
    test_page()

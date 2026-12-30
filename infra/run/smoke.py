"""Exercise browser redirects at the isolated web ingress, without printing tokens or login URLs."""

from html.parser import HTMLParser
import os
from urllib.parse import urlsplit
import httpx
import secrets
import time
from pathlib import Path
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
import rasterio
import numpy as np
import warnings

origin = os.environ["SNAPSHOT_ORIGIN"]
assert origin.startswith("https://")


class Form(HTMLParser):
    action = None
    register = None

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag == "form" and props.get("method", "").lower() == "post":
            self.action = props["action"]
        if tag == "a" and "/registration?" in props.get("href", ""):
            self.register = props["href"]


class Ingress(httpx.HTTPTransport):
    """Same private HTTP hop as the Cloud Run nginx location."""

    def handle_request(self, request):
        if (
            urlsplit(str(request.url)).netloc != urlsplit(origin).netloc
            or request.url.scheme != "https"
        ):
            raise RuntimeError("Unexpected login destination")
        internal = httpx.Request(
            request.method,
            request.url.copy_with(scheme="http", host="127.0.0.1", port=8080),
            headers=request.headers,
            content=request.read(),
            extensions=request.extensions,
        )
        return super().handle_request(internal)


def sign_in(name, password, create=False):
    client = httpx.Client(
        base_url=origin, transport=Ingress(), follow_redirects=True, timeout=25
    )
    r = client.get(origin + "/api/oidc/login")
    assert r.status_code == 200 and r.url.path.startswith("/auth/realms/river/")
    f = Form()
    f.feed(r.text)
    data = dict(username=name, password=password)
    if create:
        assert f.register
        r = client.get(f.register)
        f = Form()
        f.feed(r.text)
        data.update(
            {
                "email": name + "@river.example",
                "firstName": "Pilot",
                "lastName": "Test",
                "password-confirm": password,
            }
        )
    assert f.action and f.action.startswith(origin + "/auth/realms/river/")
    result = client.post(f.action, data=data, headers={"Origin": origin})
    assert result.status_code == 200 and result.url.path == "/", result.status_code
    session = client.get(origin + "/api/session?require=true").json()
    assert session["username"] == name
    return client


assert origin == "https://127.0.0.1:19880"
name = "test" + secrets.token_hex(5)
pw = secrets.token_hex(18)
sign_in(name, pw, True).close()
client = sign_in(name, pw)
print("PASS signup and sign-in")
r = client.post("/api/resources", json={"name": "Synthetic River " + name})
assert r.status_code == 202, r.status_code
rid = r.json()["id"]
base = "/api/resources/" + rid
probe = (
    client.post("/api/resources", json={"name": "Recovery " + name})
    .raise_for_status()
    .json()["id"]
)
Path("/tmp/local-probe").write_text(probe)
print("PASS create")

warnings.filterwarnings("ignore", message="Unverified HTTPS request.*edge.*")


def proxy(user):
    return boto3.client(
        "s3",
        endpoint_url="https://edge:444",
        verify=False,
        region_name="us-east-1",
        **user.post(base + "/credentials").raise_for_status().json(),
        config=Config(
            s3={"addressing_style": "path", "payload_signing_enabled": True},
            request_checksum_calculation="when_required",
        )
    )


def denied(code, call, **args):
    try:
        call(**args)
    except ClientError as exc:
        assert exc.response["ResponseMetadata"]["HTTPStatusCode"] == code, exc.response[
            "Error"
        ]["Code"]
    else:
        raise AssertionError("Unexpected access")


s3 = proxy(client)
with rasterio.io.MemoryFile() as f:
    with f.open(
        driver="GTiff",
        width=3,
        height=2,
        count=1,
        dtype="uint8",
        crs="EPSG:4326",
        transform=rasterio.transform.from_origin(-111, 41, 0.01, 0.01),
    ) as dst:
        dst.write(np.ones((1, 2, 3), dtype="uint8"))
    data = f.read()
prefix = rid + "/data/contents/"
target = dict(Bucket="repo-data", Key=prefix + "maps/river.tif")
s3.put_object(**target, Body=data, IfNoneMatch="*")
denied(412, s3.put_object, **target, Body=data, IfNoneMatch="*")
assert s3.get_object(**target)["Body"].read() == data
assert (
    s3.list_objects_v2(Bucket="repo-data", Prefix=prefix)["Contents"][0]["Key"]
    == target["Key"]
)
assert client.get(base + "/files/maps/river.tif").content == data
print("PASS scoped S3 conditional, bytes, list, API download")
other = "reader" + secrets.token_hex(5)
reader = sign_in(other, secrets.token_hex(18), True)
assert reader.get(base + "/metadata").status_code == 403
client.post(base + "/share/view/user/" + other + "/").raise_for_status()
rs = proxy(reader)
assert rs.get_object(**target)["Body"].read() == data
client.post(base + "/share/none/user/" + other + "/").raise_for_status()
denied(403, rs.get_object, **target)
print("PASS ACL grant and revoke on active key")
for _ in range(65):
    result = client.get(base + "/metadata")
    if result.status_code == 200 and result.json().get("hasPart"):
        assert result.json()["hasPart"][0].get("subjectOf")
        if rid in client.get("/api/discover/search", params={"term": name}).text:
            break
    time.sleep(2)
else:
    raise AssertionError("Processing timeout")
assert (
    rid
    not in reader.get("/api/discover/search", params={"term": name})
    .raise_for_status()
    .text
)
print("PASS GeoTIFF, canonical, Atlas, ACL")
authored = client.get(base + "/authored").raise_for_status()
headers = {"If-Match": authored.headers["etag"]}
updated = {**authored.json(), "description": "Replayed edit"}
client.put(base + "/authored", headers=headers, json=updated).raise_for_status()
assert client.put(base + "/authored", headers=headers, json=updated).status_code == 412
print("PASS optimistic concurrency")
for _ in range(65):
    if client.get(base + "/metadata").json().get("description") == "Replayed edit":
        break
    time.sleep(2)
else:
    raise AssertionError("edit timeout")
client.post(base + "/publish").raise_for_status()
denied(
    403,
    s3.put_object,
    Bucket="repo-data",
    Key=prefix + "late.csv",
    Body=b"a",
    IfNoneMatch="*",
)
for _ in range(65):
    if client.get(base + "/metadata").json().get("creativeWorkStatus") == "Published":
        break
    time.sleep(2)
else:
    raise AssertionError("publication timeout")
print("PASS mock publication and freeze")

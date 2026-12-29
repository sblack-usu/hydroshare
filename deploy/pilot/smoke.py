"""Local fixture use only. Usage: python smoke.py path/to/test.tif"""

import json
import os
import sys
import time
import requests
from pathlib import Path
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from runtime.settings import zones, secret, META

url = "http://127.0.0.1:" + os.getenv("PILOT_S3_PORT", "19090")


def client(zone):
    return boto3.client(
        "s3",
        endpoint_url=url,
        region_name="us-east-1",
        aws_access_key_id=zone,
        aws_secret_access_key=secret(zone),
        config=Config(
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
            retries={"total_max_attempts": 1},
        ),
    )


def denied(status, fn, **args):
    try:
        fn(**args)
    except ClientError as e:
        assert e.response["ResponseMetadata"]["HTTPStatusCode"] == status, str(e)
    else:
        raise AssertionError("unexpected success")


river = client("river")
other = client("ciroh")
rid = zones["river"]["resource"]
target = dict(Bucket=zones["river"]["bucket_name"], Key=rid + "/data/contents/logan.tif")
meta = dict(Bucket=META, Key=rid + "/.hsmetadata/user_metadata.json")
denied(403, other.get_object, **target)
denied(403, other.put_object, **target, Body=b"wrong zone", IfNoneMatch="*")
denied(400, river.put_object, **meta, Body=b'{"name":"Bad","hasPart":[]}', IfNoneMatch="*")
denied(400, river.put_object, **meta, Body=b"{", IfNoneMatch="*")


def create(s3, where, data):
    try:
        s3.put_object(**where, Body=data, IfNoneMatch="*")
    except ClientError as e:
        if e.response["ResponseMetadata"]["HTTPStatusCode"] != 412:
            raise
    assert s3.get_object(**where)["Body"].read() == data


create(river, target, Path(sys.argv[1]).read_bytes())
create(
    other,
    dict(Bucket=zones["ciroh"]["bucket_name"], Key=zones["ciroh"]["resource"] + "/data/contents/a.txt"),
    b"sample",
)
create(river, meta, json.dumps({"name": "Logan terrain", "keywords": ["water"]}).encode())
denied(412, river.put_object, **meta, Body=b'{"name":"duplicate"}', IfNoneMatch="*")
denied(412, river.put_object, **meta, Body=b'{"name":"stale"}', IfMatch='"' + "0" * 32 + '"')
denied(403, other.get_object, **meta)
print("PASS zone separation, data readback, synchronous validation and metadata conditions")

http = requests.Session()
http.trust_env = False
base = "http://127.0.0.1:" + os.getenv("PILOT_PORT", "19080")
resource = base + "/api/resources/" + rid
search = base + "/hsapi/discovery-atlas/search?term=GeographicRaster"
assert http.get(resource, timeout=5).status_code == 401
assert http.get(url + "/" + target["Bucket"] + "/" + target["Key"], timeout=5).status_code == 403
assert http.get(resource, auth=("ciroh", secret("ciroh")), timeout=5).status_code == 404
original = river.get_object(**meta)
body = original["Body"].read()
updated = river.put_object(**meta, Body=b'{"name":"Interim title"}', IfMatch=original["ETag"])
denied(412, river.put_object, **meta, Body=body, IfMatch=original["ETag"])
river.put_object(**meta, Body=body, IfMatch=updated["ETag"])
assert river.get_object(**meta)["Body"].read() == body


def fetch(endpoint, user):
    response = http.get(endpoint, auth=(user, secret(user)), timeout=7)
    response.raise_for_status()
    return response.json()


for attempt in range(60):
    rows = fetch(search, "river")
    if len(rows) == 1 and rows[0]["_id"] == rid and rows[0]["document"][0]["name"] == "Logan terrain":
        break
    time.sleep(1)
else:
    raise AssertionError("Atlas raster query did not converge")
assert fetch(search, "ciroh") == []
doc = fetch(resource, "river")
assert len(doc["hasPart"]) == 1
assert doc["hasPart"][0]["subjectOf"]["additionalType"] == "GeographicRaster"
print("PASS anonymous denial, conditional edit, stale rejection, canonical raster and scoped Atlas search")

obj = base + "/s3/" + rid + "/.hsmetadata/user_metadata.json"
foreign = ("ciroh", secret("ciroh"))
owner = ("river", secret("river"))
assert http.get(obj, auth=foreign, timeout=5).status_code == 404
assert http.get(resource + "/files", auth=foreign, timeout=5).status_code == 404
headers = {"Origin": base, "X-Pilot-Write": "1", "If-None-Match": "*"}
assert http.put(obj, auth=foreign, data=body, headers=headers, timeout=5).status_code == 404
assert http.put(obj, auth=owner, data=body, headers=headers, timeout=5).status_code == 412
assert http.put(obj, auth=owner, data=body, timeout=5).status_code == 403
assert http.get(obj, auth=owner, timeout=5).content == body
assert "hasPart" not in fetch(base + "/api/schema", "river")["properties"]
print("PASS browser identity boundary, conflict, missing origin and schema projection")

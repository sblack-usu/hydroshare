import json
import sys
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

data = json.load(sys.stdin)
client = boto3.client(
    "s3",
    endpoint_url="http://127.0.0.1:19681",
    region_name="us-east-1",
    **data["keys"],
    config=Config(s3={"addressing_style": "path"}),
)
try:
    result = client.get_object(
        Bucket="repo-data", Key=data["rid"] + "/data/contents/station.csv"
    )
    assert data["allowed"] and result["Body"].read() == data["bytes"].encode()
except ClientError as exc:
    assert (
        not data["allowed"]
        and exc.response["ResponseMetadata"]["HTTPStatusCode"] == 403
    )

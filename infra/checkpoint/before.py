"""Private, read-only hashes of existing example data for the pilot startup check."""

import hashlib
import json
import os
from pathlib import Path
import boto3
from repository_api.settings import DATA, LOCAL

ledger = Path("/db/riverlab-1.json")
checks = {}
if ledger.is_file():
    index = json.loads(ledger.read_text())
    assert index["complete"]
    client = boto3.client(
        "s3",
        endpoint_url=LOCAL,
        aws_access_key_id="repoadmin",
        aws_secret_access_key=os.environ["STORE_KEY"],
    )
    for i in range(8):
        prefix = index["river" + str(i)] + "/data/contents/"
        for page in client.get_paginator("list_objects_v2").paginate(
            Bucket=DATA, Prefix=prefix
        ):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                body = client.get_object(Bucket=DATA, Key=key)["Body"]
                checks[key] = hashlib.sha256(body.read()).hexdigest()
    assert len(checks) >= 16
print(json.dumps(checks))

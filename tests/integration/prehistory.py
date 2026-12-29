"""Exercise a pre-generation, pre-identity fixture only in a disposable lab."""

import os
import subprocess
import time
from uuid import uuid4
from acceptance import call, until

assert os.environ["COMPOSE_PROJECT_NAME"].startswith("hs-compat-lab-")
assert os.environ["REPO_PORT"] == "19460"
token = "Archived" + uuid4().hex
rid = call("/api/resources", "POST", {"name": token}, status=202)[0]["id"]
root = "/api/resources/" + rid
time.sleep(2)
assert call(root + "/metadata")[0]["name"] == token
# Reproduce the earlier worker's output using only a new UUID and empty file namespace.
code = """
from repository_api.jobs import s3
from repository_api.settings import DATA,META,CANONICAL
from repository_api.models.files import scope
import json,hashlib,sys
rid,title=sys.argv[1:]
key=rid+"/"+CANONICAL
obj=s3.get_object(Bucket=META,Key=key)
doc=json.loads(obj["Body"].read())
assert doc["name"]==title and doc["hs:fileCount"]==0
doc={k:v for k,v in doc.items() if not k.startswith(("hs:","prov:")) and k!="subjectOf"}
doc["@context"]="https://schema.org"
body=b"station,year\\nA,2020\\n"
file={"@type":"MediaObject","name":"old.csv","encodingFormat":"text/csv","contentSize":"20 B",
      "sha256":hashlib.sha256(body).hexdigest()}
s3.put_object(Bucket=DATA,Key=rid+"/data/contents/old.csv",Body=body,IfNoneMatch="*")
s3.put_object(Bucket=META,Key=rid+"/extracted/"+scope("old.csv")+".json",Body=json.dumps(file).encode(),IfNoneMatch="*")
doc["hasPart"]=[file]
s3.put_object(Bucket=META,Key=key,Body=json.dumps(doc,indent=2).encode(),IfMatch=obj["ETag"])
"""
subprocess.run(
    ["docker", "compose", "exec", "-T", "worker", "python", "-c", code, rid, token],
    check=True,
)


def get(path):
    return call(root + path)[0]


old = get("/metadata")
assert "hs:generation" not in old
summary = get("/summary")
pin = summary["hs:generation"]
assert len(pin) == 32
index = get("/inventory/files?generation=" + pin)
assert index["@graph"][1]["hasPart"][0]["name"] == "old.csv"
body, etag = call(root + "/authored")
call(
    root + "/authored",
    "PUT",
    {**body, "description": "Edited"},
    status=202,
    **{"If-Match": etag},
)
until(lambda: get("/summary").get("description") == "Edited")
assert get("/metadata?generation=" + pin) == old
assert get("/summary?generation=" + pin) == summary
assert get("/inventory/files?generation=" + pin) == index
assert get("/generations/" + pin)["legacy"]
assert get("/generations/" + get("/summary")["hs:generation"])["predecessor"] == pin
assert get("/files/old.csv") == b"station,year\nA,2020\n"
assert call(root + "/publish", "POST", status=202)[0]["doi"].startswith("mock:")
print(
    "PASS deterministic pre-generation links, retained original, missing legacy ETag and identity, mock publication"
)

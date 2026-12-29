"""Create a disposable wide directory through the normal signed upload path."""

import os
import subprocess
from acceptance import call, until

assert os.environ["COMPOSE_PROJECT_NAME"].startswith("hs-compat-lab-")
assert os.environ["REPO_PORT"] == "19460"
rid = call("/api/resources", "POST", {"name": "Wide folder"}, status=202)[0]["id"]
print(rid, flush=True)
root = "/api/resources/" + rid
code = """
import boto3,requests,sys
from botocore.config import Config
from repository_api.settings import DATA
rid=sys.argv[1]
keys=requests.post('http://api:8000/api/resources/'+rid+'/credentials',auth=('asdf','asdf'),timeout=10).json()
client=boto3.client('s3',endpoint_url='http://proxy:9000',**keys,
    config=Config(s3={'addressing_style':'path'},request_checksum_calculation='when_required'))
for i in range(1202):
    name=f"wide/row_{i:04}.csv" if i<1201 else "elsewhere/row_0000.csv"
    client.put_object(Bucket=DATA,Key=rid+'/data/contents/'+name,Body=f"row\\n{i}\\n".encode(),IfNoneMatch="*")
"""
subprocess.run(
    ["docker", "compose", "exec", "-T", "worker", "python", "-c", code, rid], check=True
)
until(lambda: call(root + "/summary")[0]["hs:fileCount"] == 1202)
for folder, n in [("wide", 1201), ("elsewhere", 1)]:
    names = []
    cursor = ""
    while True:
        page = call(root + "/directory?folder=" + folder + "&cursor=" + cursor)[0]
        names.extend(x["name"] for x in page["items"])
        cursor = page["cursor"]
        if not cursor:
            break
    assert names == [f"{folder}/row_{i:04}.csv" for i in range(n)]
    print("PASS directory", folder, n)
subprocess.run(["node", "tests/ui/wide.mjs", rid], check=True)

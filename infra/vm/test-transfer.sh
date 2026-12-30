#!/bin/sh
set -eu
# Disposable, internal network. No ports published.
docker network create --internal hsvm-copy >/dev/null
trap 'docker rm -f hsvm-old hsvm-new >/dev/null; docker network rm hsvm-copy >/dev/null' EXIT
docker run --network hsvm-copy --network-alias legacy --name hsvm-old -d motoserver/moto:5.1.12 >/dev/null
docker run --network hsvm-copy --network-alias emu --name hsvm-new -d fsouza/fake-gcs-server:1.52.3 -scheme http -external-url http://emu:4443 -public-host emu:4443 >/dev/null
sleep 3
docker run -i --rm --network hsvm-copy -v "$PWD/infra/vm/transfer.py:/tmp/transfer.py:ro" -e GOOGLE_CLOUD_PROJECT=local-test -e STORAGE_EMULATOR_HOST=http://emu:4443 -e SOURCE=http://legacy:5000 -e STORE_KEY=emulator -e SIGN_KEY=emulator --entrypoint python hs-vm-app - <<'PY'
import boto3,runpy
from google.cloud import storage
c=boto3.client("s3",endpoint_url="http://legacy:5000",aws_access_key_id="repoadmin",aws_secret_access_key="emulator")
for name in ("data","metadata"):
    storage.Client().create_bucket("local-"+name)
    c.create_bucket(Bucket="repo-"+name)
    c.put_object(Bucket="repo-"+name,Key="a"*32+"/data/contents/nested/file.txt",Body=b"sample",Metadata={"hs-file-id":"c"*32})
for i in range(2):
    runpy.run_path("/tmp/transfer.py")
PY

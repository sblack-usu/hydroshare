#!/bin/bash
# Disposable local rehearsal only. Invoke from repository root after infra/run/build.sh.
set -euo pipefail
umask 077
export PROFILE=scientific COMPOSE_PROJECT_NAME=hsvmtest
export COMPOSE_FILE=infra/vm/compose.yaml:infra/vm/local.yaml
export CHECKPOINT_ORIGIN=https://127.0.0.1:19880 VM_IMAGE=hs-vm-app PRIVATE_IP=127.0.0.1 BUCKET_BASE=local
export KC_REALM="$PWD/infra/vm/.private/realm.json" KC_JAR="$PWD/infra/vm/.private/provider.jar"
unset STATE_PROJECT
dc(){ docker compose --env-file infra/vm/.private/params "$@"; }
mkdir -p infra/vm/.private
python3 - <<'PY'
from pathlib import Path
import secrets
p=Path("infra/vm/.private/params")
if not p.exists():
    p.write_text("".join(k+"="+secrets.token_hex(24)+"\n" for k in "KC_LINK KC_DATABASE_PASSWORD KC_SECRET SIGN_KEY".split()))
PY
sh scripts/tls.sh
python3 infra/checkpoint/realm.py >"$KC_REALM"
cid=$(docker create hs-next-provider)
docker cp "$cid:/opt/keycloak/providers/hydroshare.jar" "$KC_JAR"
docker rm "$cid" >/dev/null
chmod 644 "$KC_REALM" "$KC_JAR"
docker build -t hs-vm-app -f infra/run/app.Dockerfile .
dc up -d
dc restart front edge
for i in {1..100}; do
  if curl -ksf "$CHECKPOINT_ORIGIN/auth/realms/river/.well-known/openid-configuration" -o /dev/null; then break; fi
  sleep 2
done
dc exec -T api python - <infra/vm/local-init.py
head -13 infra/run/init.py|dc exec -T -e SIGN_KEY=local-emulator gateway-store python -
dc exec -T api python -u - <infra/vm/smoke.py
dc stop -t 5 worker
trap 'dc start worker' EXIT
probe=$(dc exec -T api cat /tmp/local-probe)
dc exec -T -e PROBE="$probe" proxy python - <<'PY'
from repository_api.gcs import record,DATA,store,META
from botocore.exceptions import ClientError
import os
rid=os.environ["PROBE"]
record(rid,DATA,rid+"/data/contents/race.csv")
try:
    store().put_object(Bucket=META,Key=rid+"/.hsjsonld/dataset_metadata.json",Body=b"bad")
except ClientError as e:
    assert e.response["ResponseMetadata"]["HTTPStatusCode"]==403
    print("PASS proxy cannot forge canonical metadata")
else:
    raise AssertionError()
PY
dc run --rm --no-deps -T -e PROBE="$probe" --entrypoint python worker - <infra/vm/recover.py
if [ -n "${HEADLESS_CHROME:-}" ]; then HS_RUN_TEST=1 node tests/ui/oidc_edge.mjs; fi

#!/bin/sh
# Local simulation only. Uses a new project, release archive and ephemeral secrets.
set -eu
cd "$(dirname "$0")/.."
: "${HEADLESS_CHROME:?required}"
root=$PWD
test -s infra/checkpoint/release.tgz
test -e tests/ui/node_modules/playwright-core/package.json
export CHECKPOINT_ORIGIN=https://127.0.0.1:19472 PRIVATE_IP=127.0.0.1 BOB=disabled
export COMPOSE_FILE=compose.yaml:infra/checkpoint/cloud.yaml
export COMPOSE_PROJECT_NAME=hs-smoke-$(openssl rand -hex 6)
export REPOSITORY_API_IMAGE=${REPOSITORY_API_IMAGE:-standalone-repository-api}
work=$(mktemp -d)
cd "$work"
umask 077
export ACCOUNT_PATH="$work/accounts.json"
edge=
cleanup() {
  if [ -n "$edge" ]; then docker rm -f "$edge" >/dev/null 2>&1 || true; fi
  if [ -f compose.yaml ]; then docker compose down --volumes; fi
  rm -rf "$work"
}
trap cleanup EXIT
tar -xzf "$root/infra/checkpoint/release.tgz"
python3 - <<'PY'
import secrets,json
from pathlib import Path
Path(".env").write_text("STORE_KEY="+secrets.token_hex(24)+"\nSIGN_KEY="+secrets.token_hex(24)+"\n")
Path("accounts.json").write_text(json.dumps({"reviewer":secrets.token_hex(24)}))
PY
sh "$root/scripts/tls.sh"
sed -e 's/BACKEND_IP/api/' -e 's@listen 8080;@listen 8080 ssl; ssl_certificate /tls/cert.pem; ssl_certificate_key /tls/key.pem;@' "$root/infra/checkpoint/edge.sh" >edge-test.sh
docker compose up -d --no-build --pull never
edge=$(docker run -d --pull never --network "${COMPOSE_PROJECT_NAME}_default" -p 127.0.0.1:19472:8080 \
  -v "$work/.lab-tls:/tls:ro" -v "$work/edge-test.sh:/edge.sh:ro" --entrypoint /bin/sh nginx:latest /edge.sh)
for i in $(seq 1 45); do
  if curl --cacert .lab-tls/cert.pem -fsS "$CHECKPOINT_ORIGIN/api/config" >/dev/null 2>&1; then break; fi
  sleep 1
done
curl --cacert .lab-tls/cert.pem -fsS "$CHECKPOINT_ORIGIN/api/config" | python3 -c 'import json,os,sys;cfg=json.load(sys.stdin);assert cfg["profile"]==os.getenv("PROFILE","generic") and cfg["doiMode"]=="mock"'
node "$root/tests/ui/checkpoint.mjs"

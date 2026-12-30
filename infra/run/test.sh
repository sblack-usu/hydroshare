#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
sh scripts/tls.sh
cd infra/run
unset COMPOSE_FILE
export COMPOSE_PROJECT_NAME=hs-native-next
umask 077
python3 - <<'PY'
import secrets, pathlib
p = pathlib.Path(".env")
if not p.exists():
    with p.open("x") as f:
        for k in "SIGN_KEY PG_KEY KC_LINK KC_SECRET KC_DATABASE_PASSWORD REDIS_PASSWORD".split():
            f.write(k + "=" + secrets.token_hex(30) + "\n")
PY
docker compose up -d postgres redis emu atlas
until docker compose exec -T postgres pg_isready -h localhost -U postgres; do sleep 1; done
docker compose up -d
docker compose restart edge
for i in $(seq 1 120); do
  if curl -ksf https://127.0.0.1:19880/api/config -o /dev/null; then break; fi
  sleep 1
done
curl -ksf https://127.0.0.1:19880/api/config -o /dev/null
for t in doi generations; do docker compose exec -T web python - <../../tests/unit/test_"$t".py; done
docker compose exec -T web python - <init.py
docker compose stop -t 4 worker
trap 'docker compose start worker >/dev/null' EXIT
mkdir -p .terraform
docker compose exec -T web python -u - <smoke.py >.terraform/smoke.log 2>&1 &
pid=$!
for i in $(seq 1 40); do grep -q 'PASS ACL' .terraform/smoke.log && break; sleep 1; done
grep -q 'PASS ACL' .terraform/smoke.log
docker compose start worker
wait "$pid"
grep '^PASS' .terraform/smoke.log
docker compose stop -t 4 worker
docker compose exec -T web python - <recovery.py
if [ -n "${HEADLESS_CHROME:-}" ]; then HS_RUN_TEST=1 node ../../tests/ui/oidc_edge.mjs; fi

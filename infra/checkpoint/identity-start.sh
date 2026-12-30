#!/bin/bash
set -euo pipefail
umask 077
# Called from the extracted, checksum-verified trial release.
private=/srv/checkpoint/identity
mkdir -p "$private"
export KC_REALM="$PWD/river-realm.json" KC_JAR="$PWD/hydroshare.jar"
python3 infra/checkpoint/realm.py > "$KC_REALM"
chmod 644 "$KC_REALM" "$KC_JAR"
python3 - <<'PY'
from pathlib import Path
import secrets, sqlite3
base=Path("/srv/checkpoint/identity")
path=base/"identity.env"
if not path.exists():
    tmp=path.with_suffix(".tmp")
    tmp.write_text("".join(k+"="+secrets.token_hex(32)+"\n" for k in ["KC_LINK","KC_SECRET","KC_DATABASE_PASSWORD"]))
    tmp.replace(path)
with open("/run/checkpoint/config.env","a") as f:
    f.write(path.read_text())
db=Path("/srv/checkpoint/docker/volumes/hscheckpoint_scientific_db/_data/repository.sqlite3")
if db.is_file() and not (base/"original.sqlite3").exists():
    with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as old, sqlite3.connect(base/"backup.tmp") as new:
        old.backup(new)
        assert new.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
    (base/"backup.tmp").replace(base/"original.sqlite3")
    print("Pre-login SQLite backup verified",flush=True)
PY
compose() { docker compose --env-file /run/checkpoint/config.env -f compose.yaml -f infra/checkpoint/cloud.yaml -f infra/checkpoint/identity.yaml "$@"; }
compose config -q
export REPOSITORY_API_IMAGE=hscheckpoint-api-oidc
docker build -t "$REPOSITORY_API_IMAGE" -f infra/keycloak/api.Dockerfile .
compose build worker proxy
compose run --rm --no-deps --user 0:0 --entrypoint chown minio 1001:0 /data
compose up -d --no-build --force-recreate --pull missing minio redis atlas identity-db
compose up -d --no-build --pull missing initialize auth proxy worker api keycloak front
for attempt in $(seq 1 90); do
  if compose exec -T api python -c 'import httpx; assert httpx.get("http://keycloak:8080/auth/realms/river").status_code==200' >/dev/null 2>&1; then break; fi
  sleep 3
done
compose run -T --rm --no-deps initialize python - <infra/checkpoint/before.py > /run/checkpoint/before.json
# Only the first rollout tests signup and the full set of initial passwords.
if [ ! -f "$private/ready" ]; then
  opts=()
  if [ ! -f "$private/signup-started" ]; then
    python3 -c 'import secrets,json;print(json.dumps(["pilot"+secrets.token_hex(6),secrets.token_urlsafe(36)]))' > "$private/registration.json"
    touch "$private/signup-started"
    opts=(-v "$private/registration.json:/run/registration.json:ro")
  fi
  compose run -T --rm --no-deps -v /run/checkpoint/before.json:/run/before.json:ro "${opts[@]}" initialize python - <infra/checkpoint/smoke.py 2>"$private/check.log" || {
    grep -E '^  File "<stdin>"|^AssertionError$' "$private/check.log" || true
    exit 1
  }
  python3 - <<'PY'
from pathlib import Path
import sqlite3
backup=Path("/srv/checkpoint/identity/original.sqlite3")
if backup.is_file():
    db=sqlite3.connect("file:/srv/checkpoint/docker/volumes/hscheckpoint_scientific_db/_data/repository.sqlite3?mode=ro",uri=True)
    db.execute("ATTACH DATABASE ? AS old",(backup.as_uri()+"?mode=ro",))
    for (name,) in db.execute("select name from old.sqlite_master where type='table' and (name like 'hs_access_control_%' or name in ('auth_user','auth_group'))"):
        assert not db.execute(f'SELECT * FROM old."{name}" EXCEPT SELECT * FROM main."{name}" LIMIT 1').fetchone(),name
    print("PASS pre-existing users, credentials, groups, resource IDs and ACLs",flush=True)
PY
  touch "$private/ready"
fi
free -m |grep Mem
df -h /srv/checkpoint | tail -1
echo 'Scientific identity services ready'

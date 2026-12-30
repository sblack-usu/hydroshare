#!/bin/bash
# Invoked by the existing scientific pilot's checksum-verified bootstrap only.
set -euo pipefail
umask 077
test "$PROFILE" = scientific
test "$PRIVATE_IP" = 10.73.1.2
test "$CHECKPOINT_ORIGIN" = https://hs-check-scientific-tewbhhaicq-uc.a.run.app
export STATE_PROJECT=hscheckpoint COMPOSE_PROJECT_NAME=hsbucket
export BUCKET_BASE=cuahsi-workflows-hs-check-scientific
export VM_IMAGE=hsbucket-app:${PWD##*-}
export KC_REALM="$PWD/river-realm.json" KC_JAR="$PWD/hydroshare.jar"
python3 infra/checkpoint/realm.py >"$KC_REALM"
chmod 644 "$KC_REALM" "$KC_JAR"
root=/srv/checkpoint
backup=$root/gcs-transition
mkdir -p "$backup"
chmod 700 "$backup"
envfile=/run/checkpoint/gcs.env
cat /run/checkpoint/config.env "$root/identity/identity.env" > "$envfile"
db=$root/docker/volumes/hscheckpoint_scientific_db/_data
test -s "$db/repository.sqlite3"
test -s "$root/docker/volumes/hscheckpoint_scientific_identity/_data/PG_VERSION"
old() { docker ps -aq --filter label=com.docker.compose.project=hscheckpoint --filter label=com.docker.compose.service="$1"; }
dc() { docker compose --env-file "$envfile" -f infra/vm/compose.yaml "$@" || return $?; }
footprint() {
  echo "HS-GCS measured MiB $1"
  for path in volumes/hscheckpoint_scientific_{db,identity,atlas,search,config,objects,queue} volumes/hscheckpoint_scientific_gcsqueue containers overlay2 buildkit; do
    if test -d "$root/docker/$path"; then echo "HS-GCS $path $(du -sm "$root/docker/$path"|cut -f1)"; fi
  done
  df -Pm / "$root" |awk 'NR>1 {print "HS-GCS usedMiB",$6,$3,"availableMiB",$4}'
  docker system df --format 'HS-GCS {{.Type}} {{.Size}}'
}
mode=prepare
rollback() {
  rc=$?
  trap - ERR
  echo "HS-GCS failed $mode line $1"
  for f in build start transfer verify smoke; do
    if test -f "$backup/$f.log"; then
      echo "HS-GCS $f diagnostic"
      grep -E '^(PASS |  File "<stdin>", line|[a-zA-Z.]+(Exception|Error):|[a-zA-Z.]+Error$)' "$backup/$f.log" | tail -5 | cut -d: -f1 | cut -c1-84 || true
    fi
  done
  if [ "$mode" = switching ]; then
    dc stop >>"$backup/rollback.log" 2>&1 || true
    # Preserve old containers and the original storage. Never revert post-cutover writes automatically.
    for service in minio redis atlas identity-db auth proxy worker api keycloak front; do
      docker start $(old "$service") >>"$backup/rollback.log" 2>&1 || true
    done
    echo 'HS-GCS original containers restarted'
  fi
  exit "$rc"
}
trap 'rollback $LINENO' ERR
dc config -q
if ! test -e "$backup/active"; then
  # A prior interrupted private verification can leave new services running.
  dc stop >>"$backup/stops.log" 2>&1
  for service in minio redis atlas identity-db auth proxy worker api keycloak front; do
    docker start $(old "$service") >>"$backup/original-start.log"
  done
fi
footprint before
if ! docker image inspect "$VM_IMAGE" >/dev/null 2>&1; then
  echo 'HS-GCS building release'
  docker build -t hs-next-base -f infra/run/base.Dockerfile . >"$backup/build.log" 2>&1
  docker build -t "$VM_IMAGE" -f infra/run/app.Dockerfile . >>"$backup/build.log" 2>&1
fi
first=0
if ! test -e "$backup/active"; then
  first=1
  mode=switching
  echo 'HS-GCS quiescing original services'
  for service in front api proxy worker auth keycloak redis atlas identity-db; do
    id=$(old "$service")
    test -n "$id"
    docker stop -t 45 $id >>"$backup/stops.log"
  done
  docker start $(old minio) >>"$backup/stops.log"
  minio=$(docker inspect --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' $(old minio))
  test -n "$minio"
  python3 - "$db" "$backup" <<'PY'
import sqlite3,sys
from pathlib import Path
db,backup=map(Path,sys.argv[1:])
with sqlite3.connect((db/"repository.sqlite3").as_uri()+"?mode=ro",uri=True) as source,sqlite3.connect(backup/"frozen.sqlite3") as dest:
    source.backup(dest)
    assert dest.execute("pragma integrity_check").fetchone()==("ok",)
    for t in ("auth_user","auth_group","hs_access_control_baseresource"):
        print("HS-GCS rows",t,dest.execute("select count(*) from "+t).fetchone()[0])
    assert dest.execute("select count(*) from hs_access_control_baseresource where doi='pending'").fetchone()[0]==0
PY
  echo 'HS-GCS copying frozen objects'
  # Pass only the source store credential to this disposable process.
  grep '^STORE_KEY=' "$envfile" > /run/checkpoint/source.env
  docker run --rm --read-only --network host --cap-drop=ALL --security-opt=no-new-privileges --env-file /run/checkpoint/source.env -e SOURCE="http://$minio:9000" -v "$PWD/infra/vm/transfer.py:/tmp/transfer.py:ro" --entrypoint python "$VM_IMAGE" /tmp/transfer.py >"$backup/transfer.log" 2>&1
  grep '^PASS transferred' "$backup/transfer.log"
  docker stop $(old minio) >>"$backup/stops.log"
fi
echo 'HS-GCS starting application'
# Keep public traffic closed until private checks finish.
dc -f infra/vm/cloud.yaml up -d --no-build >"$backup/start.log" 2>&1
for i in $(seq 1 50); do
  if dc exec -T api python -c 'import httpx;assert httpx.get("http://front:8000/auth/realms/river/.well-known/openid-configuration").status_code==200' >/dev/null 2>&1; then break; fi
  sleep 2
done
dc exec -T api python -c 'import httpx;assert httpx.get("http://front:8000/auth/realms/river/.well-known/openid-configuration").status_code==200'
if [ "$first" = 1 ]; then
  docker run --rm -i --network hsbucket_default --read-only --cap-drop=ALL -v /run/checkpoint/users.json:/run/accounts.json:ro -v "$db:/db:ro" -e SNAPSHOT_ORIGIN="$CHECKPOINT_ORIGIN" --entrypoint python "$VM_IMAGE" - <infra/vm/verify.py >"$backup/verify.log" 2>&1
  grep '^PASS ' "$backup/verify.log"
fi
dc exec -T identity-db psql -U identity -d identity -Atc "select count(*) from user_entity where realm_id=(select id from realm where name='river')" |sed 's/^/HS-GCS identity count /'
test -z "$(docker ps -q --filter label=com.docker.compose.service=minio)"
dc up -d --no-deps --force-recreate front >>"$backup/start.log" 2>&1
touch "$backup/active"
mode=active
if [ "$first" = 1 ]; then
  sleep 4
  echo 'HS-GCS checking synthetic account, proxy and worker'
  docker run --rm -i --network hsbucket_ingress --tmpfs /tmp --read-only --cap-drop=ALL -e SNAPSHOT_ORIGIN="$CHECKPOINT_ORIGIN" -e HS_CUTOVER_CHECK=1 --entrypoint python "$VM_IMAGE" - <infra/vm/smoke.py >"$backup/smoke.log" 2>&1
  grep '^PASS ' "$backup/smoke.log"
fi
footprint after
echo 'HS-GCS active'

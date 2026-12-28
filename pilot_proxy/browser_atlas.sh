#!/bin/sh
set -eu
cd "$(dirname "$0")"
net=$(docker network create --internal pilot-vue-$$)
trap 'docker network rm "$net" >/dev/null' EXIT
id=$(docker run -d --pull=never --network "$net" mongodb/mongodb-atlas-local:latest)
trap 'docker rm -fv "$id" >/dev/null; docker network rm "$net" >/dev/null' EXIT
for i in $(seq 1 90); do
  if [ "$(docker inspect -f '{{.State.Health.Status}}' "$id")" = healthy ]; then
    PILOT_ATLAS="$id" ../../hydroshare/.venv/bin/python -B browser_demo.py
    exit
  fi
  sleep 1
done
exit 1

#!/bin/sh
set -eu
cd "$(dirname "$0")"
case "${1:-}" in
  test) set -- test_editor.py ;;
  benchmark) set -- test_search_batch.py ;;
  overlay) set -- local_editor.py --beta-local-overlay ;;
  beta) set -- local_editor.py --beta-local-overlay --exclusive-beta ;;
  *) exit 2 ;;
esac
net=$(docker network create --internal pilot-full-$$)
trap 'docker network rm "$net" >/dev/null' EXIT
id=$(docker run -d --pull=never --network "$net" mongodb/mongodb-atlas-local:latest)
trap 'docker rm -fv "$id" >/dev/null; docker network rm "$net" >/dev/null' EXIT
for i in $(seq 1 90); do
  if [ "$(docker inspect -f '{{.State.Health.Status}}' "$id")" = healthy ]; then
    PILOT_ATLAS="$id" ../../hydroshare/.venv/bin/python -B "$@"
    exit
  fi
  sleep 1
done
exit 1

#!/bin/sh
set -eu
cd "$(dirname "$0")"
source_file="$HOME/projects/hydroshare-file-discovery/prototypes/discovery/demo.js"
test "$(shasum -a 256 "$source_file" | cut -d' ' -f1)" = b18c795fa13ebca56d7f45a2dbed146f5c51b222e99f50a5c494cb3082f31b3e
output=$(PRINT_ATLAS_FIXTURE=1 ../../hydroshare/.venv/bin/python -B test_boundary.py Checkpoint.test_reference)
net=$(docker network create --internal pilot-reference-$$)
trap 'docker network rm "$net" >/dev/null' EXIT
id=$(docker run -d --pull=never --network "$net" mongodb/mongodb-atlas-local:latest)
trap 'docker rm -fv "$id" >/dev/null; docker network rm "$net" >/dev/null' EXIT
for i in $(seq 1 90); do
  if [ "$(docker inspect -f '{{.State.Health.Status}}' "$id")" = healthy ]; then
    {
      sed '/^const file =/,$d' "$source_file"
      printf '%s\n' "$output" | grep '^const doc = '
      cat atlas.js
    } | docker exec -i "$id" mongosh --quiet --file /dev/stdin
    exit
  fi
  sleep 1
done
exit 1

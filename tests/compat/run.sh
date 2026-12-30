#!/bin/sh
# No production connection, ports, project volumes or data. Run from repository root.
set -eu
image=${REPOSITORY_API_IMAGE:-standalone-repository-api}
temp=$(mktemp -d)
pg=
cleanup() {
  if [ -n "$pg" ]; then docker rm -fv "$pg" >/dev/null; fi
  rm -rf "$temp"
}
trap cleanup EXIT
# Download test-only driver before exposing even the synthetic fixture to the runner.
docker run --rm -v "$temp:/wheel" "$image" python -m pip download --disable-pip-version-check \
  --only-binary=:all: 'psycopg[binary]==3.3.11' -d /wheel
git show 4d2ac28c4:pg.development.sql | python3 tests/compat/schema.py > "$temp/schema.sql"
pg=$(docker run --rm -d --network none --tmpfs /var/lib/postgresql/data \
  -e POSTGRES_HOST_AUTH_METHOD=trust postgres:16-alpine)
for attempt in $(seq 1 40); do
  if docker exec "$pg" pg_isready -h 127.0.0.1 -U postgres >/dev/null; then break; fi
  sleep 1
done
docker exec -i "$pg" psql -q -v ON_ERROR_STOP=1 -U postgres < "$temp/schema.sql"
docker run --rm --network "container:$pg" -v "$temp:/wheel:ro" \
  -v "$PWD/tests/compat:/proof:ro" -v "$PWD/repository_api:/repo/repository_api:ro" \
  -v "$PWD/hs_access_control:/repo/hs_access_control:ro" -e PYTHONPATH=/repo \
  -e SIGN_KEY=isolated-test "$image" sh -ec 'python -m pip install --no-index --find-links=/wheel "psycopg[binary]" -q && python /proof/prove.py'

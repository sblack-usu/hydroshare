#!/bin/sh
# Build only from the reviewed git revision. Never archive local volumes, credentials or tfstate.
set -eu
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
tree=$(git rev-parse --verify "${1:-HEAD}^{tree}")
git archive "$tree" compose.yaml repository_api hs_access_control hs_s3_auth hs_s3_proxy hs_cloudnative_schemas hs_extract hs_event_s3 hs_discover/search_indexes discovery-atlas/frontend infra/checkpoint/cloud.yaml infra/checkpoint/identity.yaml infra/checkpoint/identity-start.sh infra/checkpoint/router.conf infra/checkpoint/realm.py infra/checkpoint/before.py infra/checkpoint/smoke.py infra/keycloak | tar -xf - -C "$tmp"
(
 cd "$tmp/discovery-atlas/frontend"
 npm ci --legacy-peer-deps --ignore-scripts --no-audit --no-fund
 VITE_APP_NAME=HydroShare VITE_LOCAL_ZONES=1 VITE_APP_BASE=/ VITE_APP_API_URL=/api/discover npm run build
 test -s dist/index.html
)
src=.lab-tls/migration
test "$(git -C "$src" rev-parse HEAD)" = 70fdeaa2f64ec4ff57fc219bf898e07cdfb735af
test -z "$(git -C "$src" status --porcelain)"
docker build -t hs-release-identity -f "$tmp/infra/keycloak/Dockerfile" "$src"
cid=$(docker create hs-release-identity)
docker cp "$cid:/opt/keycloak/providers/hydroshare.jar" "$tmp/hydroshare.jar"
docker rm "$cid" >/dev/null
echo "$tree" > "$tmp/REVISION"
COPYFILE_DISABLE=1 tar -czf infra/checkpoint/release.tgz -C "$tmp" REVISION hydroshare.jar compose.yaml repository_api hs_access_control hs_s3_auth hs_s3_proxy hs_cloudnative_schemas hs_extract hs_event_s3 hs_discover/search_indexes discovery-atlas/frontend/dist infra/checkpoint/cloud.yaml infra/checkpoint/identity.yaml infra/checkpoint/identity-start.sh infra/checkpoint/router.conf infra/checkpoint/realm.py infra/checkpoint/before.py infra/checkpoint/smoke.py infra/keycloak

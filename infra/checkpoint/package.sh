#!/bin/sh
# Build only from the reviewed git revision. Never archive local volumes, credentials or tfstate.
set -eu
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
tree=$(git rev-parse --verify "${1:-HEAD}^{tree}")
git archive "$tree" compose.yaml repository_api hs_access_control hs_s3_auth hs_s3_proxy hs_cloudnative_schemas hs_extract hs_event_s3 hs_discover/search_indexes discovery-atlas/frontend infra/checkpoint/cloud.yaml | tar -xf - -C "$tmp"
(
 cd "$tmp/discovery-atlas/frontend"
 npm ci --legacy-peer-deps --ignore-scripts --no-audit --no-fund
 VITE_APP_NAME=HydroShare VITE_LOCAL_ZONES=1 VITE_APP_BASE=/ VITE_APP_API_URL=/api/discover npm run build
 test -s dist/index.html
)
echo "$tree" > "$tmp/REVISION"
COPYFILE_DISABLE=1 tar -czf infra/checkpoint/release.tgz -C "$tmp" REVISION compose.yaml repository_api hs_access_control hs_s3_auth hs_s3_proxy hs_cloudnative_schemas hs_extract hs_event_s3 hs_discover/search_indexes discovery-atlas/frontend/dist infra/checkpoint/cloud.yaml

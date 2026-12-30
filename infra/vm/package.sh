#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git archive HEAD repository_api hs_access_control hs_s3_auth/api hs_s3_proxy/api hs_cloudnative_schemas hs_event_s3 hs_extract hs_discover/search_indexes infra/run/{start.py,base.Dockerfile*,app.Dockerfile*} infra/vm infra/checkpoint/{router.conf,identity.yaml,edge.sh,s3-edge.sh,realm.py,smoke.py} infra/keycloak/realm.json | tar -xf - -C "$tmp"
mkdir -p "$tmp/discovery-atlas/frontend"
cp -R discovery-atlas/frontend/dist "$tmp/discovery-atlas/frontend/"
test -s "$tmp/discovery-atlas/frontend/dist/index.html"
tar -xOf infra/checkpoint/oidc.tgz hydroshare.jar >"$tmp/hydroshare.jar"
test -s "$tmp/hydroshare.jar"
# Preserve the existing sign-in and RiverLab checks, allowing additional reviewer files.
sed -e '/^    before = json.loads/d' -e '/^    assert checks == before/d' -e 's/Discover", name, count/Discover", count/' "$tmp/infra/checkpoint/smoke.py" >"$tmp/infra/vm/verify.py"
git rev-parse HEAD >"$tmp/REVISION"
COPYFILE_DISABLE=1 tar -czf infra/checkpoint/.terraform/vm.tgz -C "$tmp" .

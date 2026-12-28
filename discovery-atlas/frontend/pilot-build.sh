#!/bin/sh
# Run once in the isolated frontend checkout. npm ci replaces its node_modules.
set -eu
cd "$(dirname "$0")"
npm ci --legacy-peer-deps --ignore-scripts --no-fund --no-audit
# The upstream local link points at an older library on this Mac.
# Use the published artifact, with the upstream core lock for transitive dependencies.
mkdir node_modules/pilot-registry
(
 cd node_modules/pilot-registry
 npm pack --ignore-scripts @cznethub/cznet-vue-core@0.4.0
 tar -xf cznethub-cznet-vue-core-0.4.0.tgz
)
(
 mkdir node_modules/vue-source
 cd node_modules/vue-source
 git init -q
 git fetch --depth=1 https://github.com/cznethub/cznet-vue-core.git 0c45ca63534e73fb2352cfb76c8dc25c06652cd4
 git checkout --detach FETCH_HEAD
 npm ci --ignore-scripts --legacy-peer-deps --no-fund --no-audit
)
ln -s ../../vue-source/node_modules node_modules/pilot-registry/package/node_modules
ln -sfn ../pilot-registry/package node_modules/@cznethub/cznet-vue-core
if [ "${1:-full}" != panel ]; then exec sh full-build.sh; fi
VITE_PILOT=1 VITE_APP_BASE=/ VITE_APP_S3_PROXY_URL=http://127.0.0.1:18761 npm run build

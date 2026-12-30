#!/bin/sh
# Local images only. Cloud builds must target linux/amd64.
set -eu
cd "$(dirname "$0")/../.."
src=.lab-tls/migration
if [ ! -d "$src/.git" ]; then
  git clone --branch case-insensitive --single-branch https://github.com/CUAHSI/keycloak-user-migration.git "$src"
  git -C "$src" checkout --detach 70fdeaa2f64ec4ff57fc219bf898e07cdfb735af
fi
test "$(git -C "$src" rev-parse HEAD)" = 70fdeaa2f64ec4ff57fc219bf898e07cdfb735af
test -z "$(git -C "$src" status --porcelain)"
docker build -t hs-next-provider -f infra/keycloak/Dockerfile "$src"
(
 cd discovery-atlas/frontend
 npm ci --legacy-peer-deps --ignore-scripts --no-audit --no-fund
 VITE_APP_NAME=HydroShare VITE_LOCAL_ZONES=1 VITE_APP_BASE=/ VITE_APP_API_URL=/api/discover npm run build
)
for component in base app identity; do
  tag=$component
  if [ "$component" = identity ]; then tag=id; fi
  docker build -t hs-next-"$tag" -f infra/run/"$component".Dockerfile .
done

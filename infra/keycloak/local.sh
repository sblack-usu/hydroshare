#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
export PROFILE="${PROFILE:-scientific}" COMPOSE_PROJECT_NAME=hs-oidc-local
case "$PROFILE" in scientific|generic) ;; *) exit 2;; esac
export REPO_PORT=19680 REPO_S3_PORT=19681 SNAPSHOT_PORT=19682 REPOSITORY_API_IMAGE=hs-oidc-api
export PROXY_IMAGE=hs-oidc-proxy EXTRACT_IMAGE=hs-oidc-worker DOI_MODE=mock
export COMPOSE_FILE=compose.yaml:compose.native.yaml:compose.oidc.yaml
case "${1:-start}" in
  start)
    python3 infra/keycloak/prepare.py
    sh scripts/tls.sh
    src=.lab-tls/migration
    if [ ! -d "$src/.git" ]; then
      git clone https://github.com/CUAHSI/keycloak-user-migration.git --branch case-insensitive --single-branch "$src"
      git -C "$src" checkout --detach 70fdeaa2f64ec4ff57fc219bf898e07cdfb735af
    fi
    test "$(git -C "$src" rev-parse HEAD)" = 70fdeaa2f64ec4ff57fc219bf898e07cdfb735af
    test -z "$(git -C "$src" status --porcelain)"
    docker build -t hs-local-identity -f infra/keycloak/Dockerfile "$src"
    docker build -t hs-oidc-api -f infra/keycloak/api.Dockerfile .
    docker compose build worker proxy
    (cd discovery-atlas/frontend && npm ci --legacy-peer-deps --ignore-scripts && VITE_APP_NAME=HydroShare VITE_LOCAL_ZONES=1 VITE_APP_BASE=/ VITE_APP_API_URL=/api/discover npm run build)
    docker compose up -d --no-build
    for i in $(seq 1 90); do
      if curl -fs http://127.0.0.1:19683/auth/realms/river >/dev/null; then break; fi
      sleep 2
    done
    python3 infra/keycloak/policy.py
    ;;
  stop) docker compose down ;;
  test)
    sed -n 's/^LEGACY_PASSWORD=//p' .env |docker compose exec -T api python tests/integration/oidc_fixture.py
    docker compose exec -T api python tests/integration/oidc_denials.py
    node tests/ui/oidc.mjs
    ;;
  *) exit 2;;
esac

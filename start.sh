#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh scripts/tls.sh
if [ ! -e .env ]; then
  umask 077
  for key in STORE_KEY SIGN_KEY BOB; do
    echo "$key=$(openssl rand -hex 20)"
  done > .env
fi
(cd tests/ui && npm ci --ignore-scripts)
(cd discovery-atlas/frontend && npm ci --legacy-peer-deps --ignore-scripts && VITE_APP_NAME=HydroShare VITE_LOCAL_ZONES=1 VITE_APP_BASE=/ VITE_APP_API_URL=/api/discover npm run build)
docker compose up -d "$@"
for attempt in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:${REPO_PORT:-19190}/api/config >/dev/null 2>&1 &&
     curl -fsS http://127.0.0.1:${REPO_S3_PORT:-19191}/health >/dev/null 2>&1; then
    echo "Open http://127.0.0.1:${REPO_PORT:-19190}/ and sign in as asdf / asdf or bob with the password from .env"
    exit 0
  fi
  sleep 1
done
echo "Check docker compose logs for startup errors" >&2
exit 1

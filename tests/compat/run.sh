#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
test "$COMPOSE_PROJECT_NAME" = hs-native-proof-76
test "$REPO_PORT" = 19480
test "$DOI_MODE" = mock
test "$COMPOSE_FILE" = compose.yaml:compose.native.yaml
git show 4d2ac28c4:pg.development.sql | python3 tests/compat/schema.py | cmp - repository_api/native.sql
docker compose exec -T -e NATIVE_FIXTURE=isolated-76 api python - <tests/compat/prove.py

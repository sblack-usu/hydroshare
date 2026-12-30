#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
: "${HEADLESS_CHROME:?Set HEADLESS_CHROME to a Chromium executable}"
test "${DOI_MODE:-mock}" = mock
docker compose exec -T api python tests/unit/test_doi.py
docker compose exec -T api python tests/unit/test_fold_groups.py
docker compose exec -T worker python tests/unit/test_generations.py
docker compose exec -T api python tests/integration/test_publication.py
for check in acceptance group_test file_test membership_test; do
  python3 "tests/integration/$check.py"
done
uv run --with boto3 tests/integration/scoped_test.py
for check in docs files access bulk groups; do
  node "tests/ui/$check.mjs"
done
if [ "${PROFILE:-generic}" = scientific ]; then
  for check in raster_test folder_test identity_test; do
    python3 "tests/integration/$check.py"
  done
fi
sample=$(python3 tests/integration/discover_test.py)
node tests/ui/browser.mjs $(printf '%s' "$sample" | head -1)

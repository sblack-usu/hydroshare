# Standalone HydroShare repository

[Isolated local Keycloak experiment](infra/keycloak/README.md)

[Current architecture checkpoint](docs/specs/checkpoint-response.md) · [Evidence and remaining work](docs/specs/architecture-checkpoint-assessment.md) · [Minimum cloud trial](infra/checkpoint/README.md) · [Native PostgreSQL setup and proof](docs/standalone/COMPATIBILITY.md) · [Python SDK and Jupyter notebook](clients/python/README.md) · [Remote S3](infra/checkpoint/S3.md)

This branch tests a fresh, local repository with two selectable profiles. Start here and read [the checkpoint specification and inventory](docs/standalone/STANDALONE.md). See the [endpoint inventory and consolidation decisions](docs/standalone/API.md). Other inherited historical material under docs, .ai and the inherited upstream workflows describes the parent project. Do not use those workflows to operate this demo.

The landing page reads a small Dataset summary and loads file metadata on demand. [Snapshot contract and upgrades](docs/standalone/INVENTORIES.md) explains manifest resolution and legacy compatibility. Keep the loopback HTTPS port (`SNAPSHOT_PORT`, default 19442) fixed for the lifetime of the volumes. Startup generates a local certificate in .lab-tls. Use its cert.pem as the client trust anchor for test links.

## Layout

The FastAPI entry point is `repository_api.main:app`. Public endpoints live in `repository_api/routers/` and request, response and metadata schemas in `repository_api/models/`. Shared identity and S3 helpers live in `dependencies.py`. The signed storage gateway, authorization service and Celery worker retain separate processes. Django access relationships remain in `hs_access_control`. The package name avoids shadowing the S3 services' own `api` packages.

See [tests](tests/README.md) for verification and [bench](bench/README.md) for isolated load tests.

## Start locally

Install Docker Compose v2, Node 24.3+ (24.x) with npm, OpenSSL and curl. From this checkout run one of these commands. The default is generic. Changing profiles restarts services and selects separate persistent volumes, so each profile has its own resources.

```sh
./start.sh
PROFILE=scientific ./start.sh
```

Use [the repository](http://127.0.0.1:19190/), [OpenAPI](http://127.0.0.1:19190/docs) and [the JSON contract](http://127.0.0.1:19190/openapi.json). Only the API and signed S3 proxy (port 19191) bind to loopback. The script creates ignored .env credentials once. Use **asdf / asdf** for this loopback demo or sign in as bob using BOB from .env. Never expose the demo or use its credentials in cloud deployments. Initialization preserves the asdf account and existing memberships. If only the original ID 1 alice account exists it is renamed in place. Keep .env with these volumes. Use separate browser contexts for HTTP Basic identities. Use synthetic data only.

1. Sign in and create a dataset. Edit its description and keywords, save and use Upload files to select tests/fixtures/test.tif and a second file. Try Copy and Move or rename with a folder path.
2. Refresh after processing. Check the canonical document, file link, download and Discover. Scientific shows GeoTIFF dimensions and a filter. Try editing a band name, then reset overrides. Generic shows ordinary file facts.
3. Grant bob view, change to edit, then choose none. Select group and share with researchers to exercise membership grants. Confirm access changes in Bob's window. Check My Resources and Collaborate in each account.
4. In default mock mode, publish to freeze writes and allow anonymous reads. The mock identifier never resolves or contacts a DOI service.

Atlas Local ties its replica set to the container hostname. Fresh installs use the stable hostname atlas. Before refreshing a pre-change volume, record the old hostname with `docker compose exec -T atlas hostname` from the original project and set ATLAS_HOSTNAME to that value in its local .env. Keep separate settings for each existing volume.

Use `docker compose logs --tail 40 api auth proxy worker` for diagnosis. Stop with `docker compose stop`. Use the same PROFILE setting for Compose commands. Compose may warn about preserved volumes for other profiles. Rebuild changed images with `./start.sh --build`. The local run used an existing MinIO image via MINIO_IMAGE=local-pilot-minio:2025-02 in .env. The default public image pull was not tested.

In Collaborate, use Find Groups, Create Group or Group details. The owner can open a group to review applications. In the file explorer, right-click Rename and press Enter or Save. Escape cancels. Use Shift for a range or Command/Ctrl to toggle siblings. See the [5,000-file benchmark](bench/README.md) before testing large inventories.

## Verify

With one profile running, use Python 3.11+, uv and a Chromium executable. The tests create persistent demo resources and mock publications.

```sh
python3 tests/integration/acceptance.py
python3 tests/integration/group_test.py
export HEADLESS_CHROME=/path/to/chromium
python3 tests/integration/file_test.py
node tests/ui/files.mjs
node tests/ui/docs.mjs
node tests/ui/access.mjs
node tests/ui/bulk.mjs
python3 tests/integration/membership_test.py
node tests/ui/groups.mjs
# Scientific profile only
if [ "${PROFILE:-generic}" = scientific ]; then python3 tests/integration/raster_test.py && python3 tests/integration/folder_test.py && python3 tests/integration/identity_test.py; fi
docker compose exec -T api python tests/unit/test_doi.py
docker compose exec -T api python tests/integration/test_publication.py
uv run --with boto3 tests/integration/scoped_test.py
sample=$(python3 tests/integration/discover_test.py) && HEADLESS_CHROME=/path/to/chromium node tests/ui/browser.mjs $(printf '%s' "$sample" | head -1)
PYTHONPATH=hs_s3_proxy uv run --python 3.11 --with-requirements hs_s3_proxy/requirements.txt --with pytest --with pytest-asyncio --with email-validator python -m pytest -q tests/s3_proxy tests/schemas
```

The 372-byte synthetic GeoTIFF can be regenerated with `docker compose exec -T worker python - < tests/fixtures/fixture.py > tests/fixtures/test.tif`. The browser test uses playwright-core installed by start.sh. Wait for Atlas Search to index new writes. Swagger assets are served locally. Validate the generated contract with `curl -fsS http://127.0.0.1:19190/openapi.json > /tmp/repository-openapi.json && uvx openapi-spec-validator /tmp/repository-openapi.json`.

## Isolated checkpoint

Use a separate checkout with its own ignored .env and these shell exports before startup and testing. The original demo can stay on 19190. Use the same shell settings for all commands and open the port selected below. The failure test intentionally leaves one new private resource locked for reconciliation.

```sh
export COMPOSE_PROJECT_NAME=standalone-checkpoint REPO_PORT=19290 REPO_S3_PORT=19291 SNAPSHOT_PORT=19292 DOI_MODE=mock
./start.sh
```

Only mock mode is appropriate for the acceptance scripts. The API supports an optional DataCite test-only adapter described in [the checkpoint specification](docs/standalone/STANDALONE.md#doi-deposits). No sandbox request or provider registration was performed.

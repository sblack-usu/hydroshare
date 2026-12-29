# Standalone HydroShare repository

This branch tests a fresh, local repository with two selectable profiles. Start here and read [the checkpoint specification and inventory](STANDALONE.md). Historical material under docs, .ai and the inherited upstream workflows describes the parent project. Do not use those workflows to operate this demo.

## Start locally

Install Docker Compose v2, Node with npm, OpenSSL and curl. From this checkout run one of these commands. The default is generic. Changing profiles restarts services and selects separate persistent volumes, so each profile has its own resources.

```sh
./start.sh
PROFILE=scientific ./start.sh
```

Use [the repository](http://127.0.0.1:19190/), [OpenAPI](http://127.0.0.1:19190/docs) and [the JSON contract](http://127.0.0.1:19190/openapi.json). Only the API and signed S3 proxy (port 19191) bind to loopback. The script creates ignored .env credentials once. Sign in as alice using ALICE or as bob using BOB. Keep .env with these volumes. Use separate browser contexts for HTTP Basic identities. Use synthetic data only.

1. Sign in and create a dataset. Edit its description and keywords, save and upload test.tif.
2. Refresh after processing. Check the canonical document, file link, download and Discover. Scientific shows GeoTIFF dimensions and a filter. Generic shows ordinary file facts.
3. Grant bob view, change to edit, then choose none. Select group and share with researchers to exercise membership grants. Confirm access changes in Bob's window. Refresh any loaded page to recheck.
4. In default mock mode, publish to freeze writes and allow anonymous reads. The mock identifier never resolves or contacts a DOI service.

Use `docker compose logs --tail 40 api auth proxy worker` for diagnosis. Stop with `docker compose stop`. Use the same PROFILE setting for Compose commands. Compose may warn about preserved volumes for other profiles. Rebuild changed images with `./start.sh --build`. The local run used an existing MinIO image via MINIO_IMAGE=local-pilot-minio:2025-02 in .env. The default public image pull was not tested.

## Verify

With one profile running, use Python 3.11+, uv and a Chromium executable. The tests create persistent demo resources and mock publications.

```sh
python3 acceptance.py
python3 group_test.py
docker compose exec -T api python runtime/test_doi.py
docker compose exec -T api python runtime/test_publication.py
uv run --with boto3 scoped_test.py
HEADLESS_CHROME=/path/to/chromium node ui/browser.mjs
PYTHONPATH=hs_s3_proxy uv run --python 3.11 --with-requirements hs_s3_proxy/requirements.txt --with pytest --with pytest-asyncio --with email-validator python -m pytest -q hs_s3_proxy/tests hs_cloudnative_schemas/tests
```

The 372-byte synthetic GeoTIFF can be regenerated with `docker compose exec -T worker python - < fixture.py > test.tif`. The browser test uses playwright-core installed by start.sh. Wait for Atlas Search to index new writes. The OpenAPI UI may need internet for its assets.

## Isolated checkpoint

Use a separate checkout with its own ignored .env and these shell exports before startup and testing. The original demo can stay on 19190. Use the same shell settings for all commands and open the port selected below. The failure test intentionally leaves one new private resource locked for reconciliation.

```sh
export COMPOSE_PROJECT_NAME=standalone-checkpoint REPO_PORT=19290 REPO_S3_PORT=19291 DOI_MODE=mock
./start.sh
```

Only mock mode is appropriate for the acceptance scripts. The API supports an optional DataCite test-only adapter described in [the checkpoint specification](STANDALONE.md#doi-deposits). No sandbox request or provider registration was performed.

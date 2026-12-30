# Standalone checks

Run from the checkout root against a disposable Compose project. Set PROFILE, REPO_PORT, REPO_S3_PORT and COMPOSE_PROJECT_NAME consistently with the running stack. Use mock DOI only. Set HEADLESS_CHROME to a local Chromium executable. Run `sh tests/check.sh` for the HTTP, storage and browser suite. These tests write synthetic resources, grants and publications. Run individual commands from the [repository README](../README.md) for narrower checks.

* integration contains HTTP scenarios, including the acceptance helper and an API-container publication test.
* unit contains DOI adapter and worker generation checks with their respective container dependencies.
* ui contains Playwright scripts and their npm lockfile. start.sh installs Playwright Core.
* fixtures contains the synthetic raster and its generator.
* s3_proxy and schemas use their own dependency set. Run the pytest command in the root README separately.

## Snapshot regression tests

Use a disposable checkout and unique Compose project hs-compat-lab-92, REPO_PORT=19460, REPO_S3_PORT=19461, SNAPSHOT_PORT=19462 and DOI_MODE=mock. Export these variables, PROFILE and HEADLESS_CHROME before startup. Run each profile separately with its own volumes. The graph test removes its own synthetic Atlas row. Never target demo volumes.

For the upgrade test, run the old 88022a77d stack first. From the checkout with the new tests run `python3 tests/integration/upgrade.py seed /tmp/hs-compat-$PROFILE.json`. Then update the old checkout to this release and restart with the same settings and volumes. Run `python3 tests/integration/upgrade.py verify /tmp/hs-compat-$PROFILE.json` once. Verification edits the fixture twice and revokes the original collaborator.

```sh
uv run --with pyld==3.3.0 python tests/integration/graphs.py
python3 tests/integration/prehistory.py
python3 tests/integration/wide.py
```

For the optional [PostgreSQL compatibility proof](../docs/standalone/COMPATIBILITY.md), run `sh tests/compat/run.sh` from the root after building the API image.

## Packaged cloud trial on loopback

Run `sh infra/checkpoint/package.sh` from the reviewed commit first. Set HEADLESS_CHROME and install tests/ui node dependencies as above. Build the standalone API, worker and proxy images, and cache nginx:latest, Atlas Local, Redis and the selected MinIO image locally. Set REPOSITORY_API_IMAGE, EXTRACT_IMAGE, PROXY_IMAGE or MINIO_IMAGE to select equivalent local tags. With ports 8000 and 19472 free run `PROFILE=generic sh tests/checkpoint.sh` then `PROFILE=scientific sh tests/checkpoint.sh`. The script generates temporary credentials, binds the isolated stack and simulated HTTPS edge only to loopback, checks the UI, upload, processing and Atlas search, and removes its own random project and volumes. It makes no Google requests. Actual IAP and VM provisioning remain sandbox acceptance gates.

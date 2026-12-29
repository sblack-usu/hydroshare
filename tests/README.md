# Standalone checks

Run from the checkout root against a disposable Compose project. Set PROFILE, REPO_PORT, REPO_S3_PORT and COMPOSE_PROJECT_NAME consistently with the running stack. Use mock DOI only. Set HEADLESS_CHROME to a local Chromium executable. Run `sh tests/check.sh` for the HTTP, storage and browser suite. These tests write synthetic resources, grants and publications. Run individual commands from the [repository README](../README.md) for narrower checks.

* integration contains HTTP scenarios, including the acceptance helper and an API-container publication test.
* unit contains DOI adapter and worker generation checks with their respective container dependencies.
* ui contains Playwright scripts and their npm lockfile. start.sh installs Playwright Core.
* fixtures contains the synthetic raster and its generator.
* s3_proxy and schemas use their own dependency set. Run the pytest command in the root README separately.

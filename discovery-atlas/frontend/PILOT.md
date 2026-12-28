For the full Vue app use [FULL-PILOT.md](FULL-PILOT.md). The instructions below apply only to the earlier regression panel.

# Vue reference pilot

This worktree starts at hydroshare/hydroshare 6016-dedicated-landing-page commit 670ce676df4d186e91409a2e1992d449962147d9. The original Vite index, main.ts, router, resource-v2 landing page and fetchResource reader remain in use. VITE_PILOT selects a fixture panel with the same cookie S3 client, composed JSON Forms controls and save component as the upstream editor. The pilot skips ordinary bucket listing and addresses source files only through the reference document.

## Run on this Mac

1. From ~/projects/hydroshare-pilot-combined/discovery-atlas/frontend run `sh pilot-build.sh panel` for a fresh build. The existing dist is already built. The script replaces only this checkout's node_modules. It uses the app lock and published @cznethub/cznet-vue-core 0.4.0 artifact with dependencies installed from the publisher's pinned lock. The Mac's sibling library lacked CzFormComposed and CzField. A fresh core source build left JavaScript decorators untransformed, so use the published bundle. Tested on Node 25.6.1 with an engine warning (package requests Node 24), npm 11.9.0.
2. In ~/projects/hydroshare-pilot-combined run `sh pilot_proxy/browser_atlas.sh`. Requires the cached Atlas Local Docker image, the pinned sibling Discovery demo.js, GDAL and the existing sibling HydroShare Python environment. Wait for the URL. The temporary container uses an internal network without public ports. For an in-memory search fallback run `../hydroshare/.venv/bin/python -B pilot_proxy/browser_demo.py` instead.
3. Open http://127.0.0.1:18761/resource-v2/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa . Choose Register prefix. Inspect the read-only GeoTIFF and bounds. Change the title from Watershed to Bear River, wait for the pending title and save. Reload, search for bear and inspect the GeoTIFF facet and Canonical JSON-LD. The prior title should return no matches.
4. For an automated check start with a fresh server, then run the following from the frontend directory. Playwright uses a headless shell with a new context and blocks external page requests. On another machine install Playwright with Chromium and omit the machine-specific HEADLESS_CHROME and NODE_PATH settings.

```sh
EXPECT_ATLAS=1 HEADLESS_CHROME="$HOME/Library/Caches/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-mac-arm64/chrome-headless-shell" NODE_PATH="$HOME/.npm/_npx/e41f203b7505f1fb/node_modules" node pilot-check.cjs
```

Stop the server with Ctrl-C to remove the temporary container and network. All changes are ephemeral. Restart for a fresh fixture.

## Boundaries

The browser uses conditional S3 PUT for both the fixed reference manifest and title. The loopback bridge mocks browser identity and CSRF, validates the one supported manifest locally and signs the authored JSON request into the standalone proxy. It consumes the successful write event synchronously for deterministic testing. The existing async retry test is separate. No metadata submission API or Django page was introduced.

The demo reads generated GeoTIFF bytes via botocore Stubber. One approved prefix, simulated owner and source entitlement, pilot-only manifest, mock upstream and synthetic revisions are intentional. Atlas Local indexes the actual merged document with the Discovery prototype's projection and query helpers. Index refresh waits in the request and search uses a one-resource allowlist. The browser compares the rendered JSON-LD with the canonical GET response, checks updated and stale searches, and verifies source PUT 403, malformed JSON 400 and stale conditional PUT 412 without changing the document. No beta, real OIDC, hosted Atlas, S3 IAM or public deployment was exercised. The local harness must stay on loopback.

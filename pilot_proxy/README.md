# File-based metadata pilot

This branch combines the standalone pilot proxy and the Vue 6016 landing page, editor, file explorer and Discover app. The current guide is [PILOT_STORAGE.md](PILOT_STORAGE.md). The earlier checkpoints below describe experiments.

## Local development

Use a checkout named `hydroshare-pilot-combined` beside `hydroshare` (Python virtualenv with boto3 and requests), `hsmodels` (its Python virtualenv), and `metadata-extractor` (cloud-native schemas and test raster). The probe currently expects Homebrew gdalinfo under /opt/homebrew/bin. Install Node, Docker, the MongoDB Atlas Local image and Playwright with Chromium. Set HEADLESS_CHROME to the executable and NODE_PATH to the directory containing the Playwright package.

From the repository root, prepare the frontend dependencies in a fresh checkout and run the current browser fixture.

```sh
cd discovery-atlas/frontend
sh pilot-build.sh
sh batch-search-map-build.sh
cd ../../pilot_proxy
sh editor_atlas.sh test
```

For a configured beta environment see [BETA.md](BETA.md). The launcher requires PILOT_BETA_RESOURCE_ID in the process environment to match the locally provisioned disposable-beta-rid marker. Keep both outside source control. The marker is a startup check. The pilot also allows explicit owner actions on other eligible private resources. Use only authorized test resources. Start with `sh editor_atlas.sh beta` from this directory and visit http://127.0.0.1:18762/. Never point this prototype at production.

# Local two-proxy checkpoint

From this worktree run `../hydroshare/.venv/bin/python -B pilot_proxy/check.py` (tested with boto3 1.42.95). Alternatively use a Python 3.10+ environment with that boto3 release. The fixture imports only the standard-library SigV4 helper from this checkout. No Django startup, database, real credentials or external endpoints. The two ephemeral HTTP servers bind to loopback and close after the run.

## Contracts inspected at 1f8a361d3

- hs_core/authentication.py matches preferred_username case-insensitively. hydroshare/settings.py registers OAuth2 and conditionally DRF OIDC authentication. This does not demonstrate a token exchange for S3.
- hs_rest_api2/urls.py and views/metadata.py expose resource/<pk>/permission/json/ returning permission owner, edit, view or none. This coarse privilege alone cannot prove an operation is allowed.
- hs_s3_auth/api/database.py and routers/minio.py resolve username:service-account keys, verify signatures and separately handle browser session/CSRF. Edit actions depend on configuration, path, quota and edit access. The path check includes .hsmetadata/ and does not establish service-exclusive protection. Both fixture hops reuse hs_s3_auth/api/sigv4.py.

## What the test proves

Real boto3 calls the pilot, which verifies fixture signatures and signs upstream calls separately. Fixed synthetic claims, permission responses, delegation, storage and version-like ETags replace live services. Only GET and conditional PUT of a single reserved object are demonstrated. A title-only validator rejects malformed JSON and extra fields. Queries, copies and other keys are denied. Seven rejection cases check byte preservation and no new events. A worker retries one injected 503, deduplicates a replay and merges system identity and authored title in memory. Inspect stdout for the second revision.

## Before any live trial

This is a test harness, not a deployable authentication service. No real tokens, session exchange, full signature freshness checks, full schema engine, durable queue, file extraction or publication. The single-threaded upstream simulates atomic preconditions. Fixture ETags uniquely identify revisions, which real ETags need not do. In-memory delivery can lose work on a crash. Direct upstream edits bypass this proxy.

On an approved isolated resource verify delegated credentials and revocation, reserved namespace availability, quota and publication checks, conditional headers through both hops, service-only outputs, version identity, durable recovery after commit and before enqueue, and concurrent UI/publication changes. Do not infer these capabilities from this test. See the [pilot checkpoints](https://github.com/sblack-usu/hydroshare/blob/spec/file-based-metadata/docs/specs/thin-slice.md#pilot-proxy-boundary).

## Reference and beta checkpoints

From the worktree root:

- `../hydroshare/.venv/bin/python -B pilot_proxy/test_boundary.py` exercises the mocked beta API and reference registration. Requires gdal_create and gdalinfo. Both tests passed.
- `sh pilot_proxy/atlas.sh` repeats registration and projects its merged fixture through the existing Discovery prototype. Requires the pinned demo.js in ~/projects/hydroshare-file-discovery/prototypes/discovery, Docker and the cached mongodb/mongodb-atlas-local:latest image. The script checks the source hash, uses only the projection/search helper definitions, exposes no ports and removes its disposable container and network. No changes to the Discovery checkout.
- `../hydroshare/.venv/bin/python -B pilot_proxy/check.py` passed the separate two-hop loopback test. This is still a mock upstream.

Evidence: real GDAL extracted a generated 2x2 WGS84 GeoTIFF with bounds [-112,41,-111,42]. Botocore Stubber recorded one ListObjectsV2 and three GetObject calls for prefix registration, explicit selection and manual version refresh. No source mutations. Source inventory equality is a fixture assertion, not proof of real bucket policy. The local access double denied stale views after either authority revoked access. Atlas Local 9.0.4 matched Watershed by title and spatial intersection, reported one GeoTIFF facet, withheld the stale result with an empty authorized set, then removed the pilot rows. The projection's published flag means processed content available to authorized viewers, not public HydroShare publication. File aliases are illustrative, not live links. No Vue, hosted Atlas, durable jobs, external storage or live identity was exercised. Processing is synchronous for the reference fixture and refresh changes a mocked version. Avoid embedding unbounded manifests in Atlas. The query fixture uses separate child rows.

## Resume beta

Firefox control was not approved. When back at the Mac, tell the coordinating assistant to resume, approve Firefox access in the native Mac prompt and sign in to https://beta.hydroshare.org/ as sblack using the site's CUAHSI flow. Complete MFA personally if requested. Return to the beta tab and confirm sign-in. Do not send passwords, cookies or tokens in chat. Do not export a browser session. Browser login alone does not give Python an authenticated session.

The public beta login redirected to the CUAHSI authorization code flow. Anonymous userInfo returned 403 and service-account listing returned 401. The public hsapi and hsapi2 schemas advertise the routes used here. beta.py expects a separately authorized session, with CSRF handling where applicable. The mocked contract checks sblack, fixture ownership, bucket/prefix lookup, one-day service account creation, conditional S3 write, loss of ownership and cleanup of the issued key. No live credential was issued. The adapter is not wired to the HTTP fixture. It only accepts the beta origin as a placeholder and requires an explicitly verified endpoint, region and prefix before live use. A zone name alone is insufficient. No token exchange, renewal or real revocation is proven.

Next verify userInfo, create a new private disposable pilot resource only, check owner permissions and resolve beta storage routing. Validate scoped access before enabling writes. Confirm reserved namespace and service-only protections, then exercise conditional conflicts, rejected edits, post-success events and regeneration. Test renewal by replacement and revoke only test-issued credentials. Preserve the resource ID and cleanup status without logging secrets. Never use production or unrelated beta resources.

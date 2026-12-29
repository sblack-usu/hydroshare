# Standalone HydroShare zones pilot

Standalone development deployment on the refreshed develop base. The local fixtures require no Django, production database or login at HydroShare. The optional beta profile uses HydroShare for sign-in and read-only access to an owner’s existing resources.

## Run from deploy/pilot

Use Docker Compose v2 with additional build contexts, Python 3.10+ and an available Atlas Local image for your platform. Start with empty pilot volumes for the fixture test. If your registry blocks Quay, set MINIO_IMAGE in an ignored .env to an equivalent local MinIO server image with /bin/sh and minio on PATH.

```sh
python3 -B init.py
docker compose config -q
docker compose up -d --build
docker compose ps -a
# initialize should exit 0. Wait for API and proxy startup.
python3 -m venv .local/test
.local/test/bin/pip install 'boto3>=1.38' requests
sh fixture.sh
.local/test/bin/python smoke.py .local/logan.tif
```

Open http://127.0.0.1:19080/ with Basic user **river** and the generated password in .local/users/river. Select **Logan terrain** and **logan.tif** to see the band, projected bounds and digest. In a separate browser profile use **ciroh** and its own generated password to see only the second fixture. For automation, install Playwright with Chromium outside the source tree and run `node browser.cjs` with NODE_PATH set to its node_modules. Use `docker compose down` to stop and keep volumes. Keep .local with the volumes. Never share or commit it. Replacing a fixture with different bytes under the same key is intentionally refused.

## Boundaries and reuse

* runtime/zones.json maps each local zone to a unique MinIO bucket. A fixture zone has a 32-hex fixture ID. Creation zones accept dynamic pilot IDs. Add a local entry like river with distinct name, bucket and ID, rerun init.py and recreate the stack. initialize.py creates missing **local** buckets and the hs_discover fuzzy_search index. MinIO, Atlas Local and Redis are internal. The proxy and worker are trusted with local MinIO admin access for this development stack. Tenant separation is enforced by proxy policy, not separate MinIO IAM accounts.
* Port 19090 runs the actual hs_s3_proxy ASGI app. gateway.py limits operations before forwarding. fixture_auth.py uses hs_s3_auth SigV4 verification and its event router with local grants instead of Django tables. Use path-style signed requests with zone name as access key and its generated password as secret. See smoke.py. Only small create-only data PUTs under RID/data/contents/ and reads are supported. Authored JSON goes only to pilot-metadata/RID/.hsmetadata/user_metadata.json with If-None-Match * or the current quoted If-Match ETag. The proxy validates the writable projection of the resource schema synchronously. Only name is mandatory in the authored sidecar. The projection excludes provider, lifecycle and extracted fields. No copy, multipart, overwrite of data or deletes.
* Beta is optional and disabled by default. See below before configuring a delegation.
* hs_s3_auth sends accepted writes through Redis to hs_event_s3's Celery app. jobs.py binds the existing s3_events and extract contracts to standalone handlers to avoid Django lifecycle writes and resource-side metadata. It reuses hs_extract's S3 helpers, media object and native raster schema encoder. A single serial worker skips unchanged file digests, writes extracted records and .hsjsonld/dataset_metadata.json only in pilot-metadata, then upserts the scoped Atlas document. Keep one worker. Delivery from proxy to broker is best effort. Retries after enqueue do not close the post-write delivery gap. There is no full rebuild or reconciliation service here.
* web.py serves the built current Discover Vue bundle and a scoped subset of its API. The search index uses the repository definition. The landing route ports the original pilot’s responsive Vue view, navigation and supporting components. CzForm and CzFileExplorer come from the current packaged CZNet library. The previous dedicated template used a local development dependency with additional field renderers. This adapter uses a generated JSON Forms layout and the current hs_cloudnative_schemas resource_edit_schema.json instead. It omits specialized map controls and some Discover filters. The Vue route change is gated by VITE_LOCAL_ZONES.
* Compared with pilot/file-based-metadata, this path omits the custom HTTP/S3 server, local_editor, beta_page, remote_store, conditional_store, raster_jobs, raster_probe and separate search cache. MinIO handles conditional writes and Redis/Celery runs the native extractor.

## Editor and explorer

Open a result and select **Edit metadata**. The form loads the latest authored S3 version. Cancel makes no changes. Save uses If-Match or create-only If-None-Match. The web container signs the exact same scoped S3 operations for the browser as smoke.py, using server-held keys and the existing proxy. It has no direct storage access. The explorer lists processed files for local zones. Upload is create-only and limited to 10 MiB. Failed or delayed extraction may leave an accepted upload pending. Run browser.cjs once on fresh fixtures after smoke.py because it adds browser.txt. It checks editing, reload and upload. Use the default loopback origin.

## HydroShare beta account

Use Compose v2.24.4 or newer. Stop the previous listener on 18762 first. The beta override mounts only the approved ~/.config/hydroshare-pilot/beta.env file read-only into the API. Keep it mode 0600. It must define HYDROSHARE_CLIENT_ID and HYDROSHARE_CLIENT_SECRET for the beta client registered with http://127.0.0.1:18762/auth/callback. HYDROSHARE_SCOPE=read write is required for temporary S3 accounts. With read scope alone the catalog can be listed but S3 downloads are unavailable.

```sh
cd deploy/pilot
python3 -B init.py
unset PILOT_BETA_RID
docker compose -p hs-beta -f compose.yaml -f beta.yaml up -d --build
docker compose -p hs-beta -f compose.yaml -f beta.yaml exec api python -m unittest test_beta
```

Open http://127.0.0.1:18762/ and select **Sign in with HydroShare**. The beta site handles sign-in, including upstream OIDC where enabled. This app uses HydroShare OAuth authorization code with S256 PKCE and userInfo. It does not accept an ID token or configure a second identity provider. One API worker holds the login in memory for up to 15 minutes. Sign out ends this app session only. The pilot is restricted to the sblack beta identity. Use PILOT_BETA_RID only for an optional single-resource restriction.

My Resources lists owned resources, filters and pages through the existing beta API, and checks each role. Open a resource to read the original descriptive metadata via sysmeta and scimeta and the repository schema.org adapter. No registration from an open or cancel. Only private, unpublished, editable resources can save a pilot overlay. Saving goes through the local proxy and Celery into pilot MinIO and Atlas. Discover filters registered IDs against current beta ownership. Existing storage from earlier pilot deployments is not automatically imported.

Existing beta files stay read-only. For each listing or download the API verifies owner, zone, bucket and prefix and requests a temporary S3 account. The API signs for s3.beta.hydroshare.org and the internal proxy forwards only scoped GET operations, retaining the beta signature. Temporary keys stay in memory and are revoked in a finally block. If cleanup fails, check the beta service account list for expiration. Empty listings can use the beta catalog. Only source keys served through the authorized S3 endpoint can download. The 10 MiB limit remains in effect. No beta writes, remote bucket provisioning or extraction solely from a page view. Large-account search, groups, public sharing and specialized map editing are outside this deployment.

Stop this project with `docker compose -p hs-beta -f compose.yaml -f beta.yaml down`. Keep its volumes and credentials for restart.

## Create a private pilot resource

Open **My Resources → New resource**, enter a title and select **Create resource**. The service selects the single local entry with both `creation` and `default` set to true in runtime/zones.json. The supplied `drafts` zone uses **pilot-resources**. Startup creates missing local buckets only. Repeating initialization preserves objects. Original river and ciroh fixtures keep their buckets. Existing HydroShare files remain in the remote beta zone.

- The browser generates a random UUIDv4 per creation and reuses it on retry. An authenticated, same-origin POST creates a title through a signed create-only metadata PUT. The existing proxy, schema validation and event path apply. A retry with a conflicting title is rejected. The page waits for indexing before navigating to the resource.
- A local locator binds the original zone, pilot principal and nonce. The canonical JSON-LD @id is a stable UUID URN derived from this locator. Never rename or repoint a zone containing resources. Add another unique local creation bucket and move only the default flag to change placement. Existing IDs continue to resolve in the old zone. There is no implicit data migration.
- Uploads land at `pilot-resources/<locator>/data/contents/<file>`. Authored, imported, extracted and canonical records remain in `pilot-metadata/<locator>/`. Local entries appear on **Pilot resources** and in the owner’s Discover results. Only the approved single beta identity maps to the overlay principal. Do not widen the login allowlist without mapping each identity to its own storage principal.
- The server accepts 10 MiB create-only uploads. There is no public release, transfer or outgoing HydroShare registration. See [metadata-only federation](FEDERATION.md) for the separate proposal.

## Add an existing beta resource to the pilot

**My Resources → HydroShare beta → Add to Pilot** confirms registration for a private, editable resource owned by the current user. Viewing and canceling do not register it. The API rechecks ownership, visibility and imported metadata before creating a pilot-only import snapshot. The snapshot is separate from user edits. Current authorization also gates the local overlay and search results. Metadata and file inventory are snapshots. Out-of-band changes need a future refresh operation.

The import reads up to 2,500 visible file names and processes up to three GeoTIFFs of at most 10 MiB each, with the existing 8 million sample and 32 band limits. Larger or unsupported rasters appear as inventory only. The pilot never submits metadata or file changes to beta. Short-lived beta S3 delegation still issues and revokes a temporary account. File bytes for decoding pass through a private 64 MiB RAM volume between the API and worker, never through the task broker. The worker removes temporary inputs after processing. A crash may leave scratch files until the volume is unmounted. The 1 MiB import limit covers the metadata and inventory. Atlas is updated from pilot storage by Celery. The status changes only after the record is indexed. If post-write event delivery fails, operator reconciliation is still required.

The landing view and My Resources shell adapt pilot/file-based-metadata at 34297bce4, based on upstream 6016-dedicated-landing-page. The desktop outline, responsive layout, author card, section styles, spatial grid, related records, funding and additional metadata use those templates. The registry version of CZNet exposes CzForm instead of the earlier local CzFormComposed/CzField components. The editor uses grouped schema forms. Specialized draw controls, access management, destructive actions and upstream uploads remain unavailable.

### Offline verification

Run `node create-browser.cjs` after the normal fixture tests. It checks the new resource, metadata edit, raster upload, download, extraction, Discover and cross-owner isolation. For the beta-shaped mock use a **fresh, separate** project and the generated .local/logan.tif. Never combine this test override with beta.yaml. Use the same Playwright environment as browser.cjs.

```sh
docker compose -p hs-import-check -f compose.yaml -f tests/mock.yaml up --build -d
docker compose -p hs-import-check -f compose.yaml -f tests/mock.yaml exec api python -m unittest test_beta test_creation
node tests/browser.cjs
docker compose -p hs-import-check -f compose.yaml -f tests/mock.yaml down
```

The mock uses port 19368, accepts only synthetic account data, exposes no S3 port and keeps the proxy off external networks. The test exercises both registration and creation. Its generated screenshots are in .local. Use a different project name for each clean run.

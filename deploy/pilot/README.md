# Standalone HydroShare zones pilot

Local development only. This is a smaller deployment experiment based on refreshed develop, independent of the running beta pilot. It does not require Django, a production database or a beta login.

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

* runtime/zones.json maps each local zone to one MinIO bucket and one unique 32-hex fixture ID. Add a local entry like river with distinct name, bucket and ID, rerun init.py and recreate the stack. initialize.py creates missing **local** buckets and the hs_discover fuzzy_search index. MinIO, Atlas Local and Redis are internal. The proxy and worker are trusted with local MinIO admin access for this development stack. Tenant separation is enforced by proxy policy, not separate MinIO IAM accounts.
* Port 19090 runs the actual hs_s3_proxy ASGI app. gateway.py limits operations before forwarding. fixture_auth.py uses hs_s3_auth SigV4 verification and its event router with local grants instead of Django tables. Use path-style signed requests with zone name as access key and its generated password as secret. See smoke.py. Only small create-only data PUTs under RID/data/contents/ and reads are supported. Authored JSON goes only to pilot-metadata/RID/.hsmetadata/user_metadata.json with If-None-Match * or the current quoted If-Match ETag. The proxy validates the writable projection of the resource schema synchronously. Only name is mandatory in the authored sidecar. The projection excludes provider, lifecycle and extracted fields. No copy, multipart, overwrite of data or deletes.
* Beta is optional and disabled by default. See below before configuring a delegation.
* hs_s3_auth sends accepted writes through Redis to hs_event_s3's Celery app. jobs.py binds the existing s3_events and extract contracts to standalone handlers to avoid Django lifecycle writes and resource-side metadata. It reuses hs_extract's S3 helpers, media object and native raster schema encoder. A single serial worker skips unchanged file digests, writes extracted records and .hsjsonld/dataset_metadata.json only in pilot-metadata, then upserts the scoped Atlas document. Keep one worker. Delivery from proxy to broker is best effort. Retries after enqueue do not close the post-write delivery gap. There is no full rebuild or reconciliation service here.
* web.py serves the built current Discover Vue bundle and a scoped subset of its API. The search index uses the repository definition. The landing route reuses the earlier author and extracted-file components because the full dedicated landing page is absent on this develop base. CzForm and CzFileExplorer come from the current packaged CZNet library. The previous dedicated template used a local development dependency with additional field renderers. This adapter uses a generated JSON Forms layout and the current hs_cloudnative_schemas resource_edit_schema.json instead. It omits specialized map controls and some Discover filters. The Vue route change is gated by VITE_LOCAL_ZONES.
* Compared with pilot/file-based-metadata, this path omits the custom HTTP/S3 server, local_editor, beta_page, remote_store, conditional_store, raster_jobs, raster_probe and separate search cache. MinIO handles conditional writes and Redis/Celery runs the native extractor. Keep the earlier branch for live beta workflows until those gaps are closed.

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

Files stay read-only. For each listing or download the API verifies owner, zone, bucket and prefix and requests a temporary S3 account. The API signs for s3.beta.hydroshare.org and the internal proxy forwards only scoped GET operations, retaining the beta signature. Temporary keys stay in memory and are revoked in a finally block. If cleanup fails, check the beta service account list for expiration. Empty listings can use the beta catalog. Only source keys served through the authorized S3 endpoint can download. The 10 MiB limit remains in effect. No beta writes, remote bucket provisioning or automatic background beta raster extraction. Large-account search, groups, public sharing and specialized map editing are outside this deployment.

Stop this project with `docker compose -p hs-beta -f compose.yaml -f beta.yaml down`. Keep its volumes and credentials for restart.

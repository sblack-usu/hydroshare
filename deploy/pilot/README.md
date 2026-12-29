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
* Port 19090 runs the actual hs_s3_proxy ASGI app. gateway.py limits operations before forwarding. fixture_auth.py uses hs_s3_auth SigV4 verification and its event router with local grants instead of Django tables. Use path-style signed requests with zone name as access key and its generated password as secret. See smoke.py. Only small create-only data PUTs under RID/data/contents/ and reads are supported. Authored JSON goes only to pilot-metadata/RID/.hsmetadata/user_metadata.json with If-None-Match * or the current quoted If-Match ETag. The small name, description and keywords subset is validated synchronously. No copy, multipart, overwrite of data or deletes.
* For an optional **read-only** beta route, supply a protected .local/remote/beta.json with access, secret and resource properties from an already authorized short-lived HydroShare S3 delegation. Confirm the beta bucket binding first. Recreate auth and s3-proxy after rotating or removing the file. Sign GET/HEAD with that delegation for its configured RID only. No automatic account issuance, bucket management, import, beta search or OAuth here. This remote route is unverified against beta. Never supply production credentials.
* hs_s3_auth sends accepted writes through Redis to hs_event_s3's Celery app. jobs.py binds the existing s3_events and extract contracts to standalone handlers to avoid Django lifecycle writes and resource-side metadata. It reuses hs_extract's S3 helpers, media object and native raster schema encoder. A single serial worker skips unchanged file digests, writes extracted records and .hsjsonld/dataset_metadata.json only in pilot-metadata, then upserts the scoped Atlas document. Keep one worker. Delivery from proxy to broker is best effort. Retries after enqueue do not close the post-write delivery gap. There is no full rebuild or reconciliation service here.
* web.py serves the built current Discover Vue bundle and a scoped subset of its API. The search index uses the repository definition. The landing route reuses the earlier author and extracted-file components because the full dedicated landing page is absent on this develop base. View only, with S3 client writes. No full editor, file explorer, all Discover filters or live user ACLs. The Vue route change is gated by VITE_LOCAL_ZONES.
* Compared with pilot/file-based-metadata, this path omits the custom HTTP/S3 server, local_editor, beta_page, remote_store, conditional_store, raster_jobs, raster_probe and separate search cache. MinIO handles conditional writes and Redis/Celery runs the native extractor. Keep the earlier branch for live beta workflows until those gaps are closed.

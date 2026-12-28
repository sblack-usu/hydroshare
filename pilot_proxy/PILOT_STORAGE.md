# Pilot storage and eventual cutover

This supersedes the older beta write experiments. The Vue editor uses a virtual S3 path. **No pilot metadata may be written to HydroShare.** The only upstream PUT permitted is the exact new ordinary file the user confirmed, directly below the owned resource's data/contents prefix. No copy, replacement, multipart, deletion, legacy metadata update or reserved-key mutation is supported. Old upstream .hsmetadata objects are left in place. Their opaque ETags may appear in the inventory guard but they are never opened, imported or published. The old probe and /open actions are disabled.

Build with `sh batch-search-map-build.sh` from the Vue frontend. The isolated launchd job uses `sh editor_atlas.sh beta` from pilot_proxy. Use http://127.0.0.1:18762/ and sign in again after a restart. The --exclusive-beta argument selects the authorized file gateway. The shared-writer limitation still applies because the beta proxy accepted a duplicate conditional create.

## User workflow

- My Resources checks effective owner access and displays Pilot Status. Filters operate on the current beta page. Local only means the development filesystem. Pilot bucket means separate pilot-owned storage.
- Open reads system metadata, science elements and custom properties through existing APIs. The adapter converts supported fields in memory. Edit and Cancel do not persist anything. The browser uses the pilot proxy for listings and previews. Authorized S3 reads issue and revoke temporary credentials. The credential is potentially user-wide so the pilot restricts requests to a fixed host and resource. The browser requests one tree. The proxy follows up to 100 consecutive S3 pages of 1,000 objects each and rejects repeated tokens, unexpected prefixes and incomplete results. Read-only owned resources use the beta-authorized bucket and prefix, including when published. Uploads stay pinned to the verified writable bucket. The UI exposes retry and permission errors. A failed listing must not be interpreted as an empty resource.
- Add to Pilot explicitly registers a snapshot without requiring an edit. Inventory extraction runs synchronously for this slice and records type by extension, size and name. It does not download existing data for scientific analysis. Registration stores the imported document, authored projection, inventory, provenance, extracted facts and canonical document together. Discovery indexing follows the storage commit. Failed indexing is retried on authorized search. Opening and canceling do not index.
- A first Save or upload can also register a resource. The historical disposable resource uses this identical path. Save requires a matching revision, confirmed owner and private status, no publication, immutability or discoverability, and schema validation. An upload commits the last saved metadata and leaves unsaved form fields in the editor. Uploads are single new root files up to 10 MiB. They include digest and simple file facts, including text line counts. Cancel never undoes an upload.
- Authorization, source snapshot and inventory are rechecked before publication. Conflicts stop the operation. A new file and a pilot snapshot cannot be committed as one distributed transaction. If verification fails, leave the uncertain marker and reconcile with an authorized operator before any retry. Never delete a source file automatically.

## Deployment configuration

Default `PILOT_STORE=filesystem` uses the existing private development directory `~/.config/hydroshare-pilot/exclusive-beta-v1`. The name is historical. No cloud bucket was provisioned. Opt in by setting the following in the isolated worker environment before launch, separately from beta.env.

```
PILOT_STORE=s3
PILOT_STORE_ENDPOINT=https://<approved-s3-endpoint>
PILOT_STORE_BUCKET=<dedicated-private-pilot-bucket>
PILOT_STORE_PREFIX=beta/sblack/v1
PILOT_STORE_REGION=us-east-1
PILOT_STORE_PROFILE=<dedicated-nondefault-aws-profile>
```

Alternatively omit the profile and inject PILOT_STORE_ACCESS_KEY_ID, PILOT_STORE_SECRET_ACCESS_KEY and optionally PILOT_STORE_SESSION_TOKEN through a private secret provider. Do not use HydroShare credentials. Scope the independent principal to prefix listing, GetObject and create-only PutObject. No bucket administration or deletion is required. Use server-side encryption, block public access and require strongly consistent listing and If-None-Match support. Use one pilot writer per prefix. No service is silently selected on bucket failure. Plain HTTP is accepted only for loopback tests.

Each immutable snapshot is one JSON object under <prefix>/<rid>/<sequence>.json. It includes the metadata files, source inventory and provenance with SHA-256 integrity metadata. File payloads are excluded. A write requires exact readback. Persistent filesystem state remains a cache and lock location, never a fallback when the configured bucket fails. Startup rebuilds missing resource directories from the latest snapshots and rejects conflicting caches. Atlas is disposable and rebuilt on the next authorized query. Keep the beta client and original designated resource marker provisioned separately. Anonymous requests never receive private index entries.

## Migration and rollback

Choose an approved account, region, endpoint and isolated private prefix first. Stop all pilot writers and back up existing local state. Inspect conflicts and unresolved markers. With explicit approval for each resource, an operator can use `pilot_bucket.config().import_one(overlay_path, rid)` from the pilot environment to import the latest verified local snapshot into an empty resource prefix. This helper never reads beta objects. It refuses existing keys. Earlier local history remains in the preserved backup. Do not import historical upstream metadata. Verify a fresh-cache restore and compare the authorized view before retiring any local storage. Never operate both backends as writers. Rollback requires reconciling any new revisions first.

Any future adoption by HydroShare is a separate project. Freeze pilot edits, verify permissions and inventory, compare schema versions and provenance, present conflicts for owner review, and require a separately authorized target and rollback plan. No upstream metadata cutover or automatic migration is implemented.

## Validation

Use the existing HydroShare virtualenv in pilot_proxy. Run `python -B -m unittest test_pilot_bucket test_owned test_remote_store test_conditional_store test_resources test_spatial test_beta_login test_beta_s3_check`. The bucket test uses real boto3 against a loopback HTTP fixture, synthetic credentials, empty cache directories and a separate fake beta object store. Run `sh editor_atlas.sh test` and `python -B test_geo.py` with the documented Playwright settings. Both use isolated resources. Test results do not establish actual provider precondition enforcement, production readiness or live beta performance.

## Read and search diagnostics

Registered views read stored metadata after fresh access checks. The explorer separately lists authorized contents. Aggregate pilot_read timings distinguish listing and metadata failures without filenames. Discovery checks current access concurrently, restores authorized revisions into a cold Atlas index in a batch and rechecks selected records before returning them. Search errors are retryable. Run the synthetic comparison with `sh editor_atlas.sh benchmark` and scope tests with `python -B -m unittest test_search_batch test_file_gateway`. The five-record benchmark uses simulated 20 ms API calls and real Atlas Local.

[Staged pilot drafts](DRAFT_RESOURCES.md) are a separate future design.

## Beta downloads and local Discover authorization

The Vue file explorer uses GetObject. For ordinary S3 files the pilot checks the listed ETag and size against the response. When S3 lists no visible keys, the pilot uses the authorized beta catalog and requests a fresh signed download through the existing beta REST download handler. It never follows the catalog URL. The signed object must use HTTPS, an allowed storage host, the configured beta bucket and the exact selected key. A separate HTTP session sends no OAuth credentials to storage and follows no redirects. Reserved paths and generated aggregation metadata are excluded from the REST fallback. The pilot buffers up to 128 MiB per file and checks owner access again before returning bytes. Live signed host compatibility still needs validation.

For the single-account beta server, the following supersedes the per-query remote checks above. Login starts a session-specific in-memory search scope. A worker checks identity, ownership, current visibility and immutable status for registered resources every 20 seconds after the last refresh completes. Grants expire 30 seconds from the start of each check, or earlier on logout, observed denial or refresh failure. A remote revocation may therefore remain visible in search for at most 30 seconds. A missing scope, registration mismatch, expired scope or failed refresh blocks search and suggestions with a retryable error. Current authorization is still required to open, download or edit. Never persist grants or treat Atlas as an authority.

The local search path filters by both grant and exact revision before pagination, then checks the session and scope again before returning. The pilot_search timer includes the local mongosh process and any cold indexing. The pilot_atlas timer measures only the aggregation inside mongosh. The pilot_scope timer records background API checks. Run `python -B measure_reads.py` for synthetic backend timings and `sh editor_atlas.sh test` for the Vue and Atlas checks.

A TIFF MIME type, size or hash does not prove GeoTIFF extraction. The reference demo uses GDAL on generated fixtures. The beta registration path inventories file metadata only, and ordinary uploads derive basic file facts. Neither path currently derives beta raster coverage.

## Background GeoTIFF checkpoint

This supersedes the TIFF limitation above for **new** registration and upload events. The earlier local registrations are not silently migrated. The pilot records pending status in the MediaObject description, queues one background worker and rechecks access before reading and before publication. A login resumes pending jobs. Viewing a page and searching never schedule extraction. Completed files are skipped. After completion, reload the landing page to see the derived details. A failed decode or source mismatch leaves an explicit file status. A missing session leaves work pending until sign-in.

The worker only reads selected, visible .tif or .tiff files. Object ETags are checked for direct storage. Catalog-only downloads require a fresh authorized listing and matching size plus the restricted signed-download flow. SHA-256 identifies the bytes actually processed. A mutable catalog source with no immutable version cannot prove stability between inventory and download. Limits are eight raster candidates per revision, 32 MiB each, and the existing 10 MiB browser upload cap. The probe restricts GDAL to GTiff header inspection, no auxiliary files, no PROJ network, no user credentials, a 16 MiB GDAL cache, 2 MiB output and CPU and elapsed time limits. These are process limits, not a security sandbox or a hard total memory limit.

The deployment currently requires the sibling hsmodels virtualenv, metadata-extractor cloud-native models and Homebrew gdalinfo. The probe emits ScientificDataset, GeographicRaster, Dimension, DataVariable and Place from the checked-out models. The file dataset retains the extractor's southwest/northeast box. The landing map receives the corresponding northeast/southwest box. One unambiguous extent can supply missing resource geometry. Authored geometry wins. The worker records the content digest, dimensions, types and extent without computing pixel statistics. It stages pilot-only metadata and replaces canonical JSON last under the resource lock. A configured bucket receives a new immutable snapshot. The authored ETag and upstream objects are unchanged. Search indexes the derived type, band data type and description. Try GeographicRaster or Float32.

Run `python -B -m unittest test_raster_jobs` and `sh editor_atlas.sh test` with the documented browser settings. The UI test uses the sibling metadata-extractor/tests/test_files/rasters/logan1.tif, simulated authority and storage, real GDAL and Atlas Local. For a live check use only the designated disposable private beta resource. Select a unique unused filename. Verify 110 × 230, Float32 on reload, then search GeographicRaster. No live test is implied by the fixture results.

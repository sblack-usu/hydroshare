# Thousands of GeoTIFFs on one private resource

See the [5,000-file generic CSV comparison](csv/README.md).

Measured at bbb7084a2 in a disposable local scientific project. No cloud services, user data, production credentials or search schema changes. The JSON lines in results/ are observed values. Decimal MB below. One run per checkpoint, no extrapolated timings.

**The current worker cannot efficiently ingest this as an ordinary burst.** Twenty signed uploads took 0.535 s, queued up to 16 waiting extracts and generated 20 whole-resource merges in 3.14 s. There were 21 manifests including creation. A new sync is queued for every accepted extraction. Even identical replay produced a new retained generation. The worker repeatedly writes and reads system objects, fetches raw inputs, checks for overrides, verifies ETags, retains the document and manifest and replaces the search row. Adding one file at a time makes cumulative work roughly quadratic.

For the larger experiment only, a Celery router held redundant sync notifications on an isolated queue. After extraction drained, the harness enqueued one real jobs.sync and discarded only that batch's held messages after success. The shipping repository does **not** coalesce this way. Ingestion times include generating each file, serial SigV4 PUT to the proxy, Redis delivery and native raster extraction on the actual worker. All files had extracted subjectOf records. Files were 16 × 16 single-band int16 EPSG:4326, in 25 folders with varied coordinates, values, units, descriptions and keywords.

| Total | Added | Through extraction s | Files/s | Merge task s | Peak worker RSS MiB | Canonical MB | Latest manifest MB | Atlas BSON MB |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|100|100|1.86|53.7|0.79|162|0.736|1.710|0.071|
|1,000|900|17.65|51.0|8.22|230|7.350|16.765|0.713|
|2,000|1,000|17.30|57.8|16.77|343|14.702|33.496|1.430|
|5,000|3,000|51.00|58.8|43.52|647|36.757|83.688|3.577|

RSS sampled from worker PID 1 every 50 ms during the merge, including retained memory from previous batches. Peak sampled extraction queue length was one during held batches. The last batch held 3,000 sync messages. At 2,000 files replaying 100 extract tasks took 1.127 s plus 18.15 s for one merge. Changing one band name took 0.328 s through override acceptance and worker dispatch, plus 17.31 s for the merge. The corrected value was verified. That edit added 48.2 MB to generation history. A separate invalid TIFF in a three-file resource produced a visible extraction failure while both valid rasters survived. This is not a crash recovery test.

| Files | S3 objects | TIFF MB | Retained generations MB | All object payloads MB | HTTP metadata ms | Atlas search / facets ms |
|---:|---:|---:|---:|---:|---:|---:|
|100|408|0.159|2.487|3.594|135|147 / 169|
|1,000|4,010|1.591|26.602|37.659|171|144 / 153|
|2,000|8,012|3.183|74.800|96.921|184|169 / 150|
|5,000|20,020|7.959|291.642|346.951|267|240 / 140|

MinIO logical bytes and current keys under this resource only, including the 2,000-file replay and override before the 5,000-file checkpoint. The 5,000-file listing initially encountered an empty pagination page. The inspector was corrected and rerun against the same generation. Atlas Local 9.0.4 measured the stored row with $bsonSize. 3,576,678 bytes is 21.3% of 16 MiB. The larger JSON-LD and protected manifest live in S3. Search and facets are median wall times of four authenticated HTTP calls from the worker using term=Basinlab and contentType=GeoTIFF against a tiny catalog. The single search hit still returned 3.52 MB at 5,000, including file names and spatial details. No claim about many-resource latency.

| Files | Fresh / reload ready s | Folder open fresh / reload s | Fresh JS heap MB | DOM elements |
|---:|---:|---:|---:|---:|
|100|1.05 / 1.01|0.099 / 0.067|58|17,344|
|1,000|3.16 / 2.77|0.59 / 0.39|393|164,944|
|2,000|4.58 / 5.51|0.98 / 1.06|786|328,944|
|5,000|13.07 / crashed|4.16 / unavailable|1,861|820,942|

New authenticated Chromium page, then reload. Ready means the first folder is visible and the first file summary is attached. Opening measures time until the first child is visible. Heap comes from Chromium after opening. At 5,000 the metadata response finished 0.95 s after navigation, but the UI constructs even collapsed raster panels. The tab crashed during reload under a 2,560 MiB V8 old-space cap. Cause not independently isolated. Earlier runs used 640 MiB at 100 and 1,000 and 1,152 MiB at 2,000. Host had 36 GiB RAM, Docker 11 CPUs and 7.75 GiB. See compose.yaml for limits. Sampled worker and MinIO CPU were about 44% and 48% of one core during the final merge. No sustained load or cost estimate.

**Next design tests** — Coalesce by resource with durable dirty revisions and retry. Keep effective per-file sidecars and immutable manifest references, rewriting changed shards only. Page the inventory, lazy-render expanded details and cache by generation and current access. Keep a small independent search and listing projection. Compare these against snapshot reproducibility and recovery before changing storage. Large canonical exports could remain available on demand.

## Reproduce in an empty isolated project

Build the images and Vue assets per the repository README first. Supply LAB_API_IMAGE from a compatible local build, keep ports free and confirm the project name and volumes are unused. Use an empty project only. The test harness has privileged storage access and consumes its own held messages. Monitor docker stats and host memory. The last browser reload can crash.

```sh
export COMPOSE_PROJECT_NAME=hs-tiff-lab-71 PROFILE=scientific REPO_PORT=19430 REPO_S3_PORT=19431 SNAPSHOT_PORT=19432
export COMPOSE_FILE=compose.yaml:bench/compose.yaml ATLAS_HOSTNAME=atlas DOI_MODE=mock
export LAB_API_IMAGE=hs-discover-stage-api HEADLESS_CHROME=/path/to/chromium
sh scripts/tls.sh
docker compose up -d --no-build
# Wait until /api/config responds
lab_worker() { docker compose exec -T worker python -m "bench.$@"; }
lab_worker run init
rid=$(docker compose exec -T redis redis-cli --raw get rid)
lab_worker measure 100 batch
node tests/ui/scale.mjs "$rid" 100
lab_worker run upload 100 1000
lab_worker measure 1000 batch
node tests/ui/scale.mjs "$rid" 1000
lab_worker run upload 1000 2000
lab_worker measure 2000 batch
node tests/ui/scale.mjs "$rid" 2000
lab_worker measure 2000 replay
lab_worker measure 2000 edit
lab_worker run upload 2000 5000
lab_worker measure 5000 batch
lab_worker failure
node tests/ui/scale.mjs "$rid" 5000
```

After saving outputs, remove only the disposable test project and its own volumes. The measured project was removed.

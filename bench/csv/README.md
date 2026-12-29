# 5,000 ordinary CSV files on one private resource

This follow-up ran the generic profile on 6fabcc133 with the same Compose limits, 25 folders, signed S3 uploads, worker, MinIO, Atlas Local and Chromium checks as the [GeoTIFF run](../README.md). Each file contains a header and 52 hourly station observations, 1,587 bytes per file. File paths and contents vary. The generic worker generates file facts and provenance, without GeoTIFF parsing or scientific fields.

The control resource took 0.415 s to upload 20 files and 2.392 s through processing. It generated 20 full merges with up to 15 extracts waiting. For the separate 5,000-file resource the benchmark routed the sync notices to a holding queue and scheduled **one full merge per checkpoint**. Only the benchmark does this. Times below are measured single runs. Adding the per-stage intervals excludes initialization, benchmark inspection, browser tests and deliberate pauses.

The earlier GeoTIFF measurement predates the file identity change and used extra replay and override checkpoints. Compare current document sizes and merge times directly, with caution about the different revisions. Cumulative retained history depends on the number of checkpoints. File sizes use decimal MB. RSS is sampled worker memory, JS heap is Chromium's reported usage after opening a folder. Fresh and reload use the same signed-in page. Search and facet values are medians of four authenticated requests against a small catalog.

## Results

All 5,000 generated SHA-256 checksums matched, three sample downloads matched byte for byte and the completed record contained no scientific subjectOf entries. After restoring normal sync scheduling, changing just the resource description was accepted in 0.159 s. The new generation and Atlas update completed in 33.97 s, including a 33.77 s worker task. All file hashes were unchanged. No Celery failures were recorded.

Uploads and extraction across four batches took 84.84 s (58.9 files/s). Four merge tasks added 52.25 s. The combined 137.09 s is a sum of measured processing intervals with redundant syncs held. A final merge at 5,000 was 24.6% faster than the earlier 43.52 s GeoTIFF merge.

| Files | Added | Upload through extraction s | Merge s | Sampled RSS MiB | Metadata HTTP ms | Search / facets ms |
|---:|---:|---:|---:|---:|---:|---:|
|100|100|1.88|0.61|97.3|126|135 / 144|
|1,000|900|15.05|6.14|120.8|135|133 / 132|
|2,000|1000|17.24|12.68|148.8|155|142 / 141|
|5,000|3000|50.66|32.82|226.2|151|157 / 141|

| Files | Objects | Total S3 MB | Canonical MB | Latest manifest MB | Retained generations MB | Atlas BSON bytes |
|---:|---:|---:|---:|---:|---:|---:|
|100|408|1.20|0.163|0.608|0.81|8,763|
|1,000|4,010|12.06|1.607|5.733|8.15|83,463|
|2,000|8,012|30.61|3.212|11.428|22.79|168,463|
|5,000|20,014|78.88|8.027|28.513|59.33|423,463|

The 7.935 MB of CSV content accounted for about 10% of the 78.88 MB in logical object payloads before the final edit. The latest manifest is included in history. The stored Atlas document occupied 2.52% of the 16 MiB BSON limit. The single search hit returned 335,879 bytes. The worker process high-water mark before the final edit was 261.3 MiB, above the 50 ms sampled peak.

| Files | Ready fresh / reload s | Open folder fresh / reload s | Fresh JS heap MB | DOM elements |
|---:|---:|---:|---:|---:|
|100|0.94 / 0.86|0.12 / 0.11|45|4,870|
|1,000|1.77 / 1.67|0.70 / 0.63|210|40,870|
|2,000|2.73 / 2.71|1.74 / 1.71|469|80,870|
|5,000|7.00 / 7.27|7.55 / 8.10|1106|200,870|

Chromium completed both cycles with a 2,560 MiB V8 old-space cap. Reload heap reached 1.55 GB. The first folder contained 200 files. The initial canonical response finished at 0.57 s from navigation, yet opening the folder after rendering took the combined time to 14.55 s. The earlier TIFF run took 13.07 s to render, 4.16 s to open the folder and crashed on reload. Reducing scientific details helped the initial render, but folder interaction was slower in this run. Profile changes and explorer revisions prevent attributing that difference solely to format. Prioritize lazy file rendering, folder paging and job coalescing.

## Reproduction

Follow the [benchmark setup](../README.md#reproduce-in-an-empty-isolated-project) with unused ports, built local images, Vue assets, a local Chromium executable and an empty disposable project. The test uses privileged access within its isolated worker. Do not run against an existing repository.

```sh
export COMPOSE_PROJECT_NAME=hs-csv-lab-82 PROFILE=generic REPO_PORT=19430 REPO_S3_PORT=19431 SNAPSHOT_PORT=19432
export COMPOSE_FILE=compose.yaml:bench/compose.yaml ATLAS_HOSTNAME=atlas DOI_MODE=mock
export LAB_API_IMAGE=hs-discover-stage-api HEADLESS_CHROME=/path/to/chromium
sh scripts/tls.sh
docker compose up -d --no-build
# Wait for /api/config to respond on port 19430.
csv_worker() { docker compose exec -T worker python -m "bench.$@"; }
csv_worker run init
rid=$(docker compose exec -T redis redis-cli --raw get rid)
lo=100
for n in 100 1000 2000 5000; do
  if [ "$n" != 100 ]; then csv_worker run upload "$lo" "$n"; fi
  csv_worker measure "$n" batch
  node tests/ui/scale.mjs "$rid" "$n"
  lo=$n
done
csv_worker check_csv
```

Save the results before removing the disposable project. The .txt files here contain the original JSON lines.

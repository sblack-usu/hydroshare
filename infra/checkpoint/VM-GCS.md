# Scientific pilot storage and recovery

The existing `hs-check-scientific` pilot in cuahsi-workflows, us-central1 uses two unchanged HTTPS gateways, one e2-standard-2 VM and three private repository buckets. [Operations](../vm/README.md) · [Cost assumptions](COST.md) · [Terraform](objects.tf)

| Bucket under cuahsi-workflows-hs-check-scientific- | Function |
|---|---|
| data | Versioned repository bytes |
| metadata | Versioned authored, extracted and system records, JSON-LD snapshots, manifests and protected history |
| pending | Coalesced durable work records, removed after successful projection |


The repository buckets use regional Standard storage, uniform bucket access and public access prevention. The VM service account has objectUser on the three repository buckets. The two Cloud Run entry points received no new bucket grants. Browser sign-in still requires the existing IAP allowlist, then the existing Keycloak realm. The S3 endpoint uses scoped SigV4 credentials and live local ACLs. No storage keys are given to clients.

## Transfer and recovery

A private check counted seven auth rows (including the visitor), two groups and sixteen resources at freeze. The cutover retained all rows, without attempting to classify user content by owner. Source and destination matched for 31 data objects (13,018 bytes) and 419 metadata objects (2,608,496 bytes). These counts exclude later test objects. The transferred 2.50 MiB costs under $0.001/month for the original bytes alone. At list price 450 creates plus three class B checks each cost about $0.0028 before lists, retries, soft deletes and test writes. Regular polling is a separate ongoing operation cost.

The old release was pinned to a verified archive that routed both repository buckets to its local development backend. The application migration uses the same SQLite and Keycloak PostgreSQL volumes, Atlas Local index, account identifiers, membership and resource records. A new Redis queue begins with durable GCS work markers. Existing credentials and roles stay in their original stores. No relational conversion, public bucket, hosted Atlas, new gateway or host replacement is involved.

The private regional pre-switch snapshot `hs-check-scientific-pre-gcs-20261230-2108` initially reported 62,789,696 billed bytes, roughly $0.003/month if unchanged. This was a running-disk snapshot. It supplements the frozen SQLite backup and retained original object volume. A complete snapshot restore has not been proven. The original containers and storage must stay inactive and available pending a separate disposal decision.

The transfer rejects source versioning and unexpected destinations. It copies a frozen source, verifies each destination SHA-256 and metadata, and checks the complete key set. Existing imported validators remain available for immutable references. Newly created or replaced objects receive opaque, generation-derived validators. All normal writes use GCS generation preconditions. No legacy data is rewritten to change historical identifiers.

For rollback, close both write paths, drain and inspect pending work and preserve new account and database state. Before new writes, stop the new stack and restore the original startup metadata, network bindings and containers. After new writes, also reconcile a reverse delta including deleted paths, source records, protected data, publication and the search index. Verify the restored service with read-only comparisons before reopening either entry point. The initial switch can automatically revert during private read checks. Once the gateways open, failures require operator review. The signed write checks run after reopening. Never restore a stale SQLite file over a newer account database.

## Verification

The first readiness check hit a blocked path. The corrected OpenID discovery check returned 200 and the repeat transfer matched every imported object. The service opened with no running MinIO container. The original four reviewer and fixture logins passed through the VM web ingress. My Resources and Discover returned matching RiverLab subsets of 7, 3, 5 and 2. Checks covered both groups, a private denial, GeoTIFF metadata, 16 file downloads and logout.

The post-switch test registered two synthetic users and created two resources. It exercised the public HTTPS S3 gateway with boto3, including signed list, upload, byte round trip, conditional writes, grant and revoke using the same key, concurrent writers, GeoTIFF processing, Atlas visibility, PROV-O sources, pinned historical manifests and mock publication freeze. The external web gateway redirected to Google sign-in and unsigned S3 returned 403. IAP retained exactly three members. Interactive Google login was not tested. Local Chromium covered registration and session handling. The worker interruption and replay exercise used the isolated local stack.

## Disk sizing and recovery

Pre-cutover host measurements in MiB, rounded up by du. The attached 50 GiB state filesystem reported 309 MiB used including old objects. The 30 GiB boot filesystem reported 10,079 MiB used. Docker reported 7.128 GB of images and 1.902 GB of build cache. Shared layers can overlap, so use filesystem high water marks instead of adding these figures.

| State component | Before cutover, MiB |
|---|---:|
| SQLite volume including ACLs | 1 |
| Keycloak PostgreSQL | 68 |
| Atlas Local database, search and configuration | 225 |
| Redis queue | 1 |
| Prior objects retained for reversal | 8 |
| Docker container directory including logs | 9 |

After cutover the VM reported 11,046 MiB boot and 310 MiB state used, including retained rollback assets. Docker reported 7.939 GB images and 1.902 GB build cache. SQLite used at most 1 MiB, Keycloak PostgreSQL 68 MiB, Atlas and search/configuration 222 MiB, the new queue at most 1 MiB and container directories 12 MiB.

Fresh state defaults to **10 GiB**, the minimum returned for pd-balanced in us-central1-a. Use a working budget of 4 GiB for Atlas including rebuilds, 1 GiB for databases, 1 GiB for queue and working space, 2 GiB for logs and runtime files and 2 GiB free. These are limits to monitor, not observed load peaks. The single extraction process reads small TIFFs in memory. Local rehearsal left 36 KiB under worker /tmp. Neither this nor the cloud samples establish peak temporary usage. For larger catalogs measure the index during rebuild and grow before the working budget is exceeded. Retain 30 GiB boot for image unpacking, build cache and rollback releases.

Keep Docker's rotating local log driver, monitor both filesystems, object history, queue drain and build cache. Configure alerts at 70% and 85% used before expanding testing. Stop uploads or builds at the upper threshold. Review old unreferenced build cache and rotated logs first. Never prune volumes, retained images or backups as routine cleanup. These alerts are proposed, not installed.

GCE disks [cannot shrink in place](https://cloud.google.com/compute/docs/disks/resize-persistent-disk). A future downsize requires quiescing writers, a new private backup and a separate 10 GiB disk. Restore application-consistent database dumps and volume data at file level, preserving permissions. Do not block-copy a 50 GiB filesystem into a smaller device. Verify credentials, identity subject mappings, resource and group keys, grants, search and DOI states before switching the mount. Keep the original disk for rollback, reconcile subsequent changes before reverting, and obtain separate disposal approval. No savings accrue until the old allocation is retired.

After the smoke test, GCS contained 33 current file objects, 457 metadata objects including 18 dataset summaries and 52 manifests, and zero pending markers. The original 31 file and 419 metadata objects still carried their import validators.

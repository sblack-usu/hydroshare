# Independent repository · technical assessment

[Decision brief](checkpoint-response.md) · [Earlier assessment](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/architecture-checkpoint-assessment.md) · [Trial infrastructure](../../infra/checkpoint/README.md)

**Recommendation.** Proceed with a time-limited evaluation of a standalone repository.

The repository is an independent deployment built from existing HydroShare components. Keycloak handles sign-in. HydroShare’s S3 proxy checks resource permissions, and a thin API documented with OpenAPI serves the schema-driven Vue resource page and file browser. File changes trigger extraction and metadata updates for Atlas Discover.

## Code and service counts

- **Python.** The [recorded comparison](https://github.com/sblack-usu/hydroshare/blob/5b39df8c3/docs/specs/architecture-checkpoint-assessment.md#demonstrated-locally) from develop `4d2ac28c4` to `e1024688f` counted 940 → 92 tracked Python files and 162,530 fewer lines (169,237 deleted, 6,707 added). [Changes through 674baa815](https://github.com/sblack-usu/hydroshare/compare/e1024688f...674baa815) and [through 5b39df8c3](https://github.com/sblack-usu/hydroshare/compare/674baa815...5b39df8c3) added a net 232 files and 22,415 lines. That brings `5b39df8c3` to **324 Python files and 140,115 fewer lines than develop**. This includes tests, migrations and 200 generated SDK files (19,014 lines). Excluding only that SDK leaves 124 files. Reproduce with `git ls-tree -r --name-only REV | grep -c '\.py$'` for each revision and `git diff --shortstat 4d2ac28c4 5b39df8c3 -- '*.py'`.
- **Local Compose.** [Develop](https://github.com/sblack-usu/hydroshare/blob/4d2ac28c4/local-dev.yml) defines **13** long-running services. The [standalone default](https://github.com/sblack-usu/hydroshare/blob/5b39df8c3/compose.yaml) defines **7** (API, auth, proxy, worker, Redis, Atlas Local and MinIO) and a one-time initializer. Both counts include dependencies and exclude optional overlays. SQLite replaces PostGIS and PgBouncer locally, one worker handles events and extraction, and the default stack omits Companion and nginx. These are service definitions, not measured replica counts.
- **Cloud pilot.** The [VM stack](../../infra/vm/compose.yaml) defines **12** long-running services, including three GCS storage agents, Keycloak, its PostgreSQL database and nginx. Two separate Cloud Run gateways serve [web](../../infra/checkpoint/main.tf) and [S3](../../infra/checkpoint/s3.tf) traffic. Transfer and verification containers exit. This inventory makes no claim about production container savings.

## Progress against refactor objectives

[Issue #6650](https://github.com/hydroshare/hydroshare/issues/6650) asks about lighter configurations, representative costs and obstacles to the three objectives. The proof supports a fresh, lighter instance for evaluation. Tiered protection remains the least resolved design objective. The development cost comparison lacks current billing evidence. Neither gap blocks a disposable trial.

**(a) Isolate hydrology-specific code.** The standalone branch removed the descriptive metadata ORM and legacy content-type modules. Generic and scientific profiles use the same core. The [profile catalog](../../repository_api/settings.py) controls GeoTIFF processing and presentation, while the [shared worker](../../repository_api/worker.Dockerfile) still installs rasterio and pyproj. To demonstrate full isolation, build and test a generic image without those dependencies and compare image size, startup time and ongoing support effort.

**(b) Reduce the development-mode architecture cost penalty.** HydroShare 4.0 moved the Django application, S3 authorization proxy and Celery workers from GKE to Cloud Run. The application clusters for production, beta and development were retired, along with MinIO and Redpanda. This removes the need for a dedicated always-on application cluster per environment and enables usage-based scaling. [Earlier optimization](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/checkpoint-response.md) reduced monthly GCP spend from approximately $11,000 to $8,000 by December 2025. iRODS retirement separately eliminated approximately $36,000 per year. These historical savings leave the current development-to-production cost ratio unmeasured. The remaining financial work is verifying current environment costs and modeling the minimum cost of an independent instance.

**(c) Tiered data protection.** Resource data now resides in GCS directly, allowing bucket-level lifecycle and storage-class policies. Autoclass moves infrequently accessed data to lower-cost classes, including Archive. Separating data by bucket makes it possible to apply different retention, backup and redundancy policies to published resources, private data and temporary workspaces. The archive-only proof of concept should inform those policies. Storage-class tiering is in place. The precise redundancy and recovery guarantees for each tier still need to be documented and validated.

The [deployed scientific pilot](../../infra/checkpoint/VM-GCS.md) keeps the application and databases on one VM. Cloud Run provides HTTPS/IAP and signed S3 gateways. Private GCS buckets hold files and metadata. [Estimated monthly costs](../../infra/checkpoint/COST.md) are $60.29 low and $251.19 higher with a 10 GiB state disk. The current 50 GiB allocation adds $4/month. The transfer verified 31 files and 419 metadata objects. The prior volume remains offline for recovery. The [Atlas Local Docker image](https://www.mongodb.com/docs/search/self-managed/current/installation/quick-start/) is for development and testing. Its zero incremental cost applies only to the pilot.

## Demonstrated locally

- A fresh instance owns its identities. The existing SQLite trial retains six application tables for resource identity, lifecycle, user and group privileges, group settings and membership requests, plus eight framework tables. The reduced BaseResource combines only selected upstream BaseResource and ResourceAccess fields. The separate [native PostgreSQL overlay](../standalone/COMPATIBILITY.md) directly uses 12 retained tables, including both page and resource identities, six access-control tables and four auth tables. Both profiles passed synthetic read/write and browser tests without compatibility views. The scientific cloud trial remains on its original schema.
- Compared with develop 4d2ac28c4, application checkpoint e1024688f deletes 2,084 tracked paths and adds 144 with rename detection off. The historical SQL lists 206 tables, including 92 in core, file types, tools, collections and ODM2. Those 92 are absent in fresh standalone SQLite. This compares two schemas, not a deletion against an existing database. Direct worker requirements fell from 29 to seven. [Dependency trace](../standalone/STANDALONE.md).
- The reused Vue landing page, file browser, My Resources, Collaborate and Atlas Discover call a [thin API](../standalone/API.md). Authorized writes pass through the S3 proxy with conditional ETags. Redis/Celery and hs_extract combine authored, extracted and system values. A compact schema.org Dataset links generation-pinned file and content-type inventories through subjectOf and about. PROV-O links source revisions and merge activities. Protected history retains superseded values. [Resolution and export](../standalone/INVENTORIES.md).
- Generic omits scientific extraction and facets. Scientific enables GeoTIFF, schema-based file overrides and map previews. Atlas retains filename matching and type facets. Individual extracted values are outside search scope. Tests covered access revocation, group and direct roles, uploads, edit conflicts, publication freeze, pinned generations and RDF graph equivalence. A mock DOI and local HTTP contract passed. A real sandbox deposit needs separate approval and DataCite test credentials. The cloud trial forces mock mode.
- On 19390 the split rollout preserved the checksum over 31 accessible listings and full metadata for 36 files. All 62 manifest links resolved. The later [group upgrade](../standalone/STANDALONE.md#upgrade-from-e2791beea) preserved the four existing groups and normalized database checksum. A separate 1,201-file folder exercised selection across pages.

### Scale evidence

Earlier isolated 5,000-file prototype runs, one resource per profile. [Measurements and method](../standalone/INVENTORIES.md#earlier-isolated-prototype-measurements). These runs were not repeated on the integrated release or in Google Cloud.

| Workload | Inline → compact root | Landing readiness | Initial rebuild | Description edit |
| --- | --- | --- | --- | --- |
| Generic CSV | 8.03 MB → 3,804 B | 7.00 → 1.03 s | 32.82 → 39.46 s | 33.97 → 0.86 s |
| GeoTIFF | 36.76 MB → 4,573 B | 13.07 → 0.95 s | 43.52 → 46.93 s | 0.86 s after split |

The split deferred file detail, used a coalesced batch and excluded Atlas write time from the new initial merge. Readiness and history counts differ. Initial builds remained expensive. Full export, retained revisions and changing the search filename array still scale with inventory size.

## Evaluating repository approaches

HydroShare has two distinguishing capabilities. It delegates access through standard S3 clients according to resource permissions, and it supports configurable scientific content types for metadata extraction, editing, display and discovery. Evaluate the value of each capability relative to a generic repository. If neither adds meaningful value, evaluate a community-supported alternative such as [Zenodo](https://about.zenodo.org/) or [InvenioRDM](https://inveniosoftware.org/products/rdm/).

### Remote S3 client validation

The scientific trial now offers [direct S3 access](../../infra/checkpoint/S3.md) using the application’s own authorization. The proxy checks current permissions on each request with 15-minute resource-scoped credentials. From a Mac, [boto3 and AWS CLI tests](../../tests/integration/remote_s3_check.py) verified a conditional upload, listing, reads and a SHA-256 download. Anonymous requests, invalid signatures and access to another private resource failed. Revocation blocked listing, reads and writes before the credentials expired.

The proxy limits uploads to 10 MiB, below the Cloud Run [HTTP/1 limit](https://cloud.google.com/run/quotas) of 32 MiB per request. Multipart uploads are unsupported. Remote s3fs compatibility, group revocation, publication freeze and incremental operating costs remain to be measured.

## Remaining trial work

The scientific deployment is running behind IAP with three approved reviewers. The VM restarted with its ACLs and credentials preserved. All 16 RiverLab downloads matched the generated bytes, both GeoTIFFs extracted and the four accounts saw 7, 3, 5 and 2 examples respectively in My Resources and Atlas. These are VM-local API checks. Keycloak signup, preserved legacy IDs across an email change and live revocation were tested locally. Cloud Keycloak passed synthetic registration without email verification, existing logins and logout at the VM ingress. A backup comparison found all original users, credentials, groups, resources and grants unchanged. The public URL redirects to Google sign-in. An authenticated browser session through IAP remains unverified.

| Estimated engineering days | Exit condition |
| --- | --- |
| 0.5–1 | Confirm browser sign-in, registration, logout and denied access. Recheck the example inventory, permissions and mock publication through the IAP entry point. |
| 0.5–1 | Run the two workflow exercises with colleagues locally or with separately approved trial access. Record successes, friction and ongoing maintenance needs. |
| 1 | Measure one idle day, three light days and three busier days. Record queue drain, failures, disk and memory headroom, latency and billing SKUs. Report actual spending and normalized monthly cost against both targets. Agree on teardown or renewal. |

Estimate **2–3 engineering days** plus seven elapsed observation days and billing lag. This excludes resolving unexpected rollout defects and external approval delays. [Cost assumptions and estimates](../../infra/checkpoint/COST.md). The list-price scenarios are unmeasured. The trial Keycloak JVM adds up to 512 MiB of heap plus native memory. Its PostgreSQL database shares the existing VM and disk. The native repository schema remains a separate local proof. At startup 5,749 MiB of 7,934 MiB was available and the data filesystem reported 47 GiB free. Measure again under load.

**Separate reliability decision.** Before unattended ingestion, add durable dirty revisions, idempotent retry, missed-event reconciliation and a multi-worker promotion guard. Budget roughly 2–4 engineering days for a tested reconciliation prototype or 1–2 weeks for a production-quality implementation of that component. These are alternative estimates, not measured work or a complete production schedule. Retention, backup/restore, scalable ACL evaluation, security review, worker isolation, service monitoring and preservation policy require separate scope.

## Future migration plan · outside the trial

1. With read-only approval inventory deployed models, PKs, UUIDs, FKs, ACLs, publication and DOI flags, canonical URLs, object paths, versions, checksums and bytes. Preserve page keys and short IDs. Keep existing S3 objects, proxy paths, users and grants in place wherever verified. The [synthetic PostgreSQL proof](../standalone/COMPATIBILITY.md) verified native integer joins, grant changes, publication and unchanged original rows. Aim for database changes limited to retiring unused tables. First verify later model fields, required site and framework references, review and download policies, quotas and foreign-key dependencies on a separately approved snapshot.
2. Run throttled, resumable batches in a separate namespace. Key each result by resource ID, source revisions and processing version so retries are idempotent. Convert authored metadata, relations and overrides. Extract file and content-type metadata from existing objects and write versioned schema.org JSON-LD, manifests and provenance. Record exceptions. Verify collection membership and Web App Connector relationships against the separate local prototypes before cutover. Neither prototype is in the cloud trial.
3. Capture deltas during backfill. Rebuild a parallel Atlas index for Discover from the file-based metadata. Reconcile counts, checksums, metadata, identity, private and discoverable access, published immutability, DOI links, search and facets. Require a reversible write adapter and tested backups before cutover.
4. Use controlled dual writes with reconciliation or freeze writes for the final delta. Switch reads and compare again. Retain old routes, database and index for rollback and replay captured changes. Retire obsolete tables only after incoming FK checks, a restore drill, validation and approval.

Size separately using measured conversion rates by type, resources and file counts, bytes divided by safe extraction throughput, retries, indexing and validation time. No migration duration is justified yet. [Historical migration notes](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/metadata-migration.md) · [Retention](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/metadata-retention.md) · [Processing](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/metadata-processing.md).

## Future architecture

The [Compose pilot](https://github.com/sblack-usu/hydroshare/blob/45bf0c641/deploy/pilot/README.md) mapped each S3 zone to a distinct MinIO bucket. The [earlier assessment](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/architecture-checkpoint-assessment.md) also described a separate read-only demonstration that referenced existing objects in place. Multi-tenancy and federation remain unvalidated and outside this single-instance trial.

- **Multi-tenancy.** A configurable zone could route authorized requests to a tenant’s storage endpoint or a compatible S3 proxy. Each tenant would retain control of its storage and access policies.
- **Federated data.** Instances could share selected metadata for discovery using common schemas and mapped identities. Files could stay in place, with the source instance enforcing access on each request.

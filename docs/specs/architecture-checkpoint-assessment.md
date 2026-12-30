# Independent repository · technical assessment

[Decision brief](checkpoint-response.md) · [Earlier assessment](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/architecture-checkpoint-assessment.md) · [Trial infrastructure](../../infra/checkpoint/README.md)

## Progress against refactor objectives

[Issue #6650](https://github.com/hydroshare/hydroshare/issues/6650) asks about lighter configurations, representative costs and obstacles to the three objectives. The proof supports a fresh, lighter instance for evaluation. Tiered protection remains the least resolved design objective. The development cost comparison lacks current billing evidence. Neither gap blocks a disposable trial.

**(a) Isolate hydrology-specific code.** The standalone branch removed the descriptive metadata ORM and legacy content-type modules. Generic and scientific profiles use the same core. The [profile catalog](../../repository_api/settings.py) controls GeoTIFF processing and presentation, while the [shared worker](../../repository_api/worker.Dockerfile) still installs rasterio and pyproj. The counts below establish a smaller codebase. To demonstrate full isolation, build and test a generic image without those dependencies and compare image size, startup time and ongoing support effort.

**(b) Reduce or eliminate the development-mode architecture cost penalty.** The [earlier response](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/checkpoint-response.md) records HydroShare 4.0 moving Django, S3 authorization and Celery from GKE to Cloud Run and retiring dedicated application clusters. It reports GCP spending falling from about $11,000 to $8,000 per month by December 2025 and separately cites about $36,000 per year from iRODS retirement. Do not add those historical figures or infer a current ratio. Recalculate the original nearly 3× comparison using development-mode spend divided by the cost of one production instance for the same period. Document included environments, shared charges, workload, storage and protection levels. The [standalone model](../../infra/checkpoint/COST.md) instead prices one Cloud Run entry point and an always-on VM. Only the entry point scales to zero.

**(c) Design tiered redundancy policies.** The earlier assessment describes direct GCS storage and Autoclass. Moving infrequently read objects to cheaper storage changes retrieval economics. It establishes no independent backup. Use archive-only findings to propose independently recoverable copies for published data, agreed recovery windows for dormant private data and explicit expiry for disposable scratch space. For each tier, define acceptable data loss, recovery time, copy locations and retention. Test loss and restore, verify checksums and permissions, and measure storage and retrieval costs before promising protection. The trial keeps MinIO and metadata generations on one zonal disk. This separate protection work falls outside the 4–7 day estimate.

## Demonstrated locally

- A fresh instance owns its identities. The existing SQLite trial retains six application tables for resource identity, lifecycle, user and group privileges, group settings and membership requests, plus eight framework tables. The reduced BaseResource combines only selected upstream BaseResource and ResourceAccess fields. The separate [native PostgreSQL overlay](../standalone/COMPATIBILITY.md) directly uses 12 retained tables, including both page and resource identities, six access-control tables and four auth tables. Both profiles passed synthetic read/write and browser tests without compatibility views. The scientific cloud trial remains on its original schema.
- Compared with develop 4d2ac28c4, application checkpoint e1024688f deletes 2,084 tracked paths and adds 144 with rename detection off. Python files fell from 940 to 92, with 169,237 lines removed and 6,707 added including tests. The historical SQL lists 206 tables, including 92 in core, file types, tools, collections and ODM2. Those 92 are absent in fresh standalone SQLite. This compares two schemas, not a deletion against an existing database. Direct worker requirements fell from 29 to seven. [Dependency trace](../standalone/STANDALONE.md).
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

## Independent decision gates

Use the two profiles to test separate hypotheses. For each, record a recurring use case, the user’s current alternative, observed task completion and errors, reviewer feedback and expected frequency. Compare measured operating costs with estimated ongoing support, security and upgrade effort. Mark missing evidence as unresolved. Proposed features do not count as benefits.

- **A · Permission-aware S3 delegation.** In the generic profile, ask a colleague to use a standard S3 client with short-lived credentials to read and write one shared resource. Verify denial outside the resource and after revocation with the same credentials. Compare the steps and support burden with their existing file workflow. Run this exercise locally using the [scoped client test](../../tests/integration/scoped_test.py). The [minimum cloud trial](../../infra/checkpoint/README.md) exercises browser and API access only. It cannot establish remote S3 usability or the cost of securing a remote endpoint.
- **B · Configurable scientific content types.** Ask a researcher to interpret the same GeoTIFF in each profile. Check whether automatic extraction, editable band metadata, source attribution and map display improve interpretation or reduce manual entry. Record corrections, processing delays and the effort to maintain extractors, schemas and views. GeoTIFF is the tested example. Other formats need separate evidence.

Apply the [four outcomes](checkpoint-response.md#what-would-justify-keeping-hydroshare) after review. **A alone** can sustain generic HydroShare. **B alone** calls for comparing scientific extensions and their maintenance across community platforms. **Both** support retaining both profiles if affordable. **Neither** warrants a serious adoption assessment of [Zenodo](https://about.zenodo.org/) or [InvenioRDM](https://inveniosoftware.org/products/rdm/) before funding a custom generic repository. Check actual workflow fit, preservation requirements and staffing before choosing.

## Remaining trial work

Planning ranges for one engineer from the tested local proof. No measured delivery commitment. Local code, IaC preparation, two profiles and database experiments are already complete.

| Engineering days | Exit condition |
| --- | --- |
| 1–2 | Review an approved project-specific plan, limits and identities. Start one profile, confirm VM bootstrap, cold start, restart persistence and an authenticated HTTPS route with no direct backend ingress. |
| 1–2 | Two named reviewers independently sign in. Verify anonymous and removed users are denied, private resources stay private, group sharing and revocation affect search, metadata and files. Exercise mock publication and a profile-specific upload through the browser. |
| 1–2 | Run idle, light and busier synthetic workloads, including extraction and a one-file edit. Record queue drain, failed tasks, disk growth, latency, resource headroom and billing SKUs. Reconcile an interrupted upload manually. |
| 1 | Report actual spend and a normalized monthly range, compare both targets, document exceptions and shut down or obtain renewed approval. |

Total **4–7 engineering days** plus seven elapsed observation days and billing lag. Approval and organizational IAM lead time are external. [Cost assumptions and validation](../../infra/checkpoint/COST.md). A failed identity, privacy or persistence check blocks colleague access.

**Separate reliability decision.** Before unattended ingestion, add durable dirty revisions, idempotent retry, missed-event reconciliation and a multi-worker promotion guard. Budget roughly 2–4 engineering days for a tested reconciliation prototype or 1–2 weeks for a production-quality implementation of that component. These are alternative estimates, not measured work or a complete production schedule. Retention, backup/restore, scalable ACL evaluation, security review, worker isolation, service monitoring and preservation policy require separate scope.

## Future migration plan · outside the trial

1. With read-only approval inventory deployed models, PKs, UUIDs, FKs, ACLs, publication and DOI flags, canonical URLs, object paths, versions, checksums and bytes. Preserve page keys and short IDs. Keep existing S3 objects, proxy paths, users and grants in place wherever verified. The [synthetic PostgreSQL proof](../standalone/COMPATIBILITY.md) verified native integer joins, grant changes, publication and unchanged original rows. Aim for database changes limited to retiring unused tables. First verify later model fields, required site and framework references, review and download policies, quotas and foreign-key dependencies on a separately approved snapshot.
2. In a separate shadow namespace convert authored resource and type metadata, relations and overrides in throttled batches. Read existing files for extraction, generate provenance, JSON-LD and manifests and record exceptions. No bulk copying of file bytes is assumed. Collections and Web App Connectors require separate continuity experiments before conversion.
3. Capture deltas during backfill. Rebuild a parallel Atlas index. Reconcile counts, checksums, metadata, identity, private and discoverable access, published immutability, DOI links, search and facets. Require a reversible write adapter and tested backups before cutover.
4. Use controlled dual writes with reconciliation or freeze writes for the final delta. Switch reads and compare again. Retain old routes, database and index for rollback and replay captured changes. Retire obsolete tables only after incoming FK checks, a restore drill, validation and approval.

Size separately using measured conversion rates by type, resources and file counts, bytes divided by safe extraction throughput, retries, indexing and validation time. No migration duration is justified yet. [Historical migration notes](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/metadata-migration.md) · [Retention](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/metadata-retention.md) · [Processing](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/metadata-processing.md).

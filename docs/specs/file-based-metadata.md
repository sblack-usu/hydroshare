# HydroShare file-based metadata implementation plan

Both [thin-slice demos](thin-slice.md#reference-dataset-demo) use a pilot-only MongoDB Atlas collection and search index. Index only pilot-processed resources from the same canonical merged JSON-LD served to Vue. HydroShare governs current access. The second demo registers existing S3 objects by reference through a read-only connection, without bucket-zone integration or source mutation.

Proposed design · 2026-12-21 · [Architecture checkpoint #6650](https://github.com/hydroshare/hydroshare/issues/6650)

**Architecture package:** [Target architecture](architecture.md) · [Implementation roadmap](roadmap.md) · [Architecture diagrams](architecture-diagrams.md).

## Current demonstration scope (December 24, 2026)

The fresh demo excludes legacy aggregations, migration, full resource versioning and Keycloak authorization migration. The [pilot](thin-slice.md) deploys independently alongside HydroShare. Map OIDC identities to existing users. Use HydroShare’s APIs for resource IDs, current permissions, sharing and lifecycle, and its scoped S3 access for files. Reuse modules without sharing Django models or databases. Do not create parallel resource or grant records or a Django landing page. Start from [Mauriel’s Vue frontend](https://github.com/hydroshare/hydroshare/tree/6016-dedicated-landing-page) and verify the [S3 edit path](thin-slice.md#client-acceptance-checks). The checkpoint's 30–51 engineer-week estimate overlaps the supporting estimates below; do not add them.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

## Supporting production work packages (not the demo estimate)

Read with the existing [resource landing page](resource-landing-page.md), [HS Extract](hs-extract.md) and [Discovery](discovery-content-metadata.md) designs. These proposals define implementation and acceptance criteria. They do not change production behavior.

| Work item | Benefit | First-pass engineer-days |
| --- | --- | ---: |
| [Schema registry](schema-registry.md) | Evolve forms and audience views independently | 5–9 |
| [Access policy](metadata-access-policy.md) | Enforce the same rules across write paths | 7–12 |
| [Generation and provenance](metadata-generations.md) | Explain and reproduce merged values | 9–14 |
| [Processing](metadata-processing.md) | Recover missed updates and prevent stale results | 6–10 |
| [Versioning and publication](resource-versioning.md) | Keep citations and discoverability stable during edits | 12–21 |
| [Migration](metadata-migration.md) | Verify legacy chains and switch incrementally | 7–13 |
| [OpenAPI and clients](openapi-clients.md) | Reduce client maintenance and preserve existing workflows | 12–22 |
| [Metadata retention](metadata-retention.md) | Preserve published history and safely limit intermediate storage | 4–7 |
| **Total** | **Eight proposed work items** | **62–108** |

These are planning ranges, including focused tests and documentation, not measured delivery rates. The incremental 4–7 engineer-days cover reviewable retention plans, dependency-safe intermediate cleanup and audits beyond lifecycle protection and processing already estimated above. They assume existing Django authorization, S3 proxy, Celery, extraction and search foundations. They expand the earlier lifecycle-only estimate and overlap it. Do not add the two. Excludes bulk migration execution, storage deduplication, new domain extractors, landing-page redesign, Atlas benchmarking, permanent purge and external governance review. Re-estimate after proxy capability tests, a representative migration sample and a generated-client pilot.

## Existing foundation and incremental delta

The design assumes the 4.x S3-oriented architecture. Reuse the components already introduced rather than estimate their replacement. The public [MinIO transition issue](https://github.com/hydroshare/hydroshare/issues/6390) describes the authorization proxy, Django quota enforcement and move to Celery as prerequisites for running without the HydroShare application Kubernetes cluster. The following implementation references establish useful starting points; verify actual capabilities and deployment configuration before calling an acceptance criterion complete.

| Existing foundation | Remaining change for this design |
| --- | --- |
| Resource metadata sidecars ([#5874](https://github.com/hydroshare/hydroshare/issues/5874)) and generated schema.org JSON-LD | Make authored files authoritative for migrated resources; add versioned validation, merge provenance, coherent generations and a file-based landing page. Preserve FAIR and citation behavior, including the [existing JSON-LD improvements](https://github.com/hydroshare/hydroshare/issues/6408). |
| S3 proxy with HydroShare permissions and short-lived credentials ([#6390](https://github.com/hydroshare/hydroshare/issues/6390), [#5908](https://github.com/hydroshare/hydroshare/issues/5908)) | Extend the existing authorization boundary with revision-aware, field-level metadata and publication policy; verify conditional operations and generation reads. No separate file transfer API or independent permissions database. |
| [HS Extract Celery tasks](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_extract/tasks.py) and [S3 event routing](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_s3_auth/api/routers/events.py) | Extend current dispatch and extraction, add coalescing, coherent promotion, durable status and reconciliation. Reuse the existing Celery broker; do not introduce a second event platform or distributed lock service. |
| [Discovery sync worker](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_event_s3/tasks.py) and Atlas search | Evolve indexing from the existing JSON-LD sync to successful generation and policy identities. Benchmark scientific and file search and choose a layout before expanding the index. |
| [HS Extract container and dependencies](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_extract/Dockerfile) ([requirements](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_extract/requirements.txt)) | Evaluate separation of generic metadata merge/inventory from optional scientific extractors. The current image includes geospatial/scientific dependencies; a lighter tenant must not require unneeded domain dependencies just to process generic metadata. The precise module boundaries and deployment profiles need their own scope decision. |

Existing application and storage migrations are historical investments, not new work in this estimate. The remaining design targets current interfaces. Refer to [metadata access policy](metadata-access-policy.md), [processing](metadata-processing.md) and [migration](metadata-migration.md) for their respective boundaries. Existing behavior alone does not establish correctness of the new generation, authorization or retention contracts.

## Additional architectural investigation: resource authorization

[Mapping hs_access_control to Keycloak](keycloak-access-control-investigation.md) is an early, separately sized investigation. Existing Keycloak/OIDC identity does not by itself replace Django's resource sharing and membership graph or HSAuth's direct access-control SQL. Compare current Django-backed authorization, Keycloak group/identity integration, native Keycloak Authorization Services, and a hybrid approach if necessary. Verify action parity, bulk permission listings, revocation and cost at representative scale before deciding on an authorization authority.

Provisional investigation effort: **7–12 engineer-days**, outside the eight-work-package subtotal of 62–108. Production implementation and grant migration are not estimated. Review overlaps with the existing access-policy package before summing. Run alongside schema and proxy feasibility; preserve current authorization as the baseline until a provider decision is approved.

## Shared terminology and dependencies

A series groups resource versions. Each version can have many metadata generations. A generation pins input revisions and schema and policy versions. A file manifest freezes a version's inventory. A generation manifest describes one metadata result. The stable current pointer selects the last verified result. Publishing a resource freezes its original snapshot. Promoting a metadata generation does not publish a resource or mint a DOI.

The [pilot proxy](thin-slice.md#pilot-proxy-boundary) sits in front of HydroShare’s existing production S3 proxy. It validates locally and emits pilot events only after confirmed upstream success. Direct production writes bypass these checks and events. Production-wide reconciliation is optional future work. Keep schema validation, metadata processing, extraction and Discovery local to the pilot. Use only OIDC, existing HydroShare APIs/access control and the upstream S3 proxy for production integration.

For the fresh demo, start with existing HydroShare IDs, schema and policy contracts. Deliver one complete path from a conditional metadata edit through provenance, processing and an authorized Discovery update. Verify proxy conditional writes, exact object generation reads, retention protection and browser ETag access early. Implement publication snapshots against these contracts. Full series version creation and shadow migration belong to future production adoption. Design the public API in parallel and use the same acceptance fixtures for both client languages.

## Retention boundary and remaining decisions

Track dependencies from each published snapshot and successful published generation to exact retained inputs, referenced schemas, policy revisions and outputs. Refuse cleanup that would break an unresolved dependency. Retention does not grant read access. Record deletion requests, actor, policy revision, decision and outcome. If restoration is permitted, append a restoration event. Test that removing a source cannot silently break an existing publication.

The [retention specification](metadata-retention.md) establishes retention classes, safeguards and dry-run cleanup. Keep destructive deletion policy open for group review. No purge schedule, hard-delete authority, privacy exception or restoration window is approved here. The initial release keeps the current physical copy behavior. Stable file IDs, shared object storage and a historical generation browser are deferred.


## Architecture checkpoint dependencies

The file-based metadata design package is one component of [issue #6650](https://github.com/hydroshare/hydroshare/issues/6650), not the completed architecture assessment. The three refactor objectives require distinct evidence:

| Objective | Contribution from file-based metadata | Remaining checkpoint evidence |
| --- | --- | --- |
| Isolate domain functionality | Shared schema-driven forms, canonical JSON metadata and optional extraction extension points reduce coupling to domain-specific Django models. | Define the minimal tenant profile, inventory domain dependencies and test that disabled scientific functionality does not require its packages, workers or linked services. Keep generic file inventory and metadata processing available. |
| Reduce development-mode cost penalty | Reuse Cloud Run-compatible application, S3 and Celery components; eliminate avoidable database metadata work where parity allows. | Measure current production and development environment baselines after infrastructure migration, including fixed service floors and cost under representative load. Separate completed infrastructure changes from future code savings. |
| Right-size redundancy to data value | Explicit publication snapshots, immutable generations and dependency-aware retention identify what must survive. | Design and cost protection classes separately from access frequency and logical retention. Storage-class lifecycle/Autoclass savings do not by themselves demonstrate different redundancy or recoverability guarantees. Use archive-only proof-of-concept findings if available rather than assume the work needs repeating. |

The [Keycloak access-control investigation](keycloak-access-control-investigation.md) needs a synthetic sandbox, permission parity fixtures and a measured decision before any change of authority. The [Discovery indexing investigation](discovery-indexing-investigation.md) still needs representative data and benchmark execution. Proxy capability tests, migration sampling and a generated-client pilot refine these estimates.

The eight-work-package subtotal is **not** an estimate for a complete lighter tenant. Separately size the landing-page implementation, content-type extraction/UI changes, Discovery implementation and benchmark, migration execution, and remaining domain modularization and deployment/redundancy work. Account for overlap with the eight existing packages before summing. Advanced versioning, publication/DOI changes and the new API may be staged after an initial repository pilot if stakeholders accept existing behavior for that pilot; scope and sequencing are open.

For the cost assessment, use a current representative billing period, separating shared/fixed services (database, identity, search, event broker, networking and worker floors), storage capacity and backup/replication, requests, data transfer and usage-driven processing. Distinguish configuration-specific charges from shared allocations; compare like-for-like production versus development environments. Model current HydroShare alongside candidate lighter tenant configurations, with explicit assumptions for storage, retention, activity, enabled modules, and protection/recovery requirements. Show the historical cost changes separately from forward estimates; do not assume that a historical savings figure also applies to the current baseline. Capture uncertainties and sensitivity to demand. No additional cost savings are claimed here without measurements.

The formal checkpoint still requires a consolidated assessment, LOE and review with the team. No cost or timeline commitment is implied by this design package.

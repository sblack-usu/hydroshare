# HydroShare architecture checkpoint and implementation assessment

Both [thin-slice demos](thin-slice.md#reference-dataset-demo) use a pilot-only MongoDB Atlas collection and search index. Index only pilot-processed resources from the same canonical merged JSON-LD served to Vue. HydroShare governs current access. The second demo registers existing S3 objects by reference through a read-only connection, without bucket-zone integration or source mutation.

December 28, 2026 — revised draft for technical and leadership review. Start with the [brief checkpoint response](checkpoint-response.md). Related: [#6650](https://github.com/hydroshare/hydroshare/issues/6650), [existing roadmap](roadmap.md), [architecture](architecture.md). This document records the latest architect discussion and supersedes earlier open POC scope questions where explicitly resolved; detailed designs still require reconciliation.

## Executive assessment

Proceed with the remaining architectural demonstration of a configurable, independently deployed scientific view of HydroShare, not a production-ready migration. One independently configured deployment per tenant, optionally sharing managed infrastructure with separate data, credentials and access boundaries. Demonstrate a lightweight general research repository and a hydrology repository using the same core and different packages. Direction is technically credible; costs, effort and feasibility remain provisional.

| Checkpoint objective | Assessment |
|---|---|
| Isolate hydrology code | Strong direction; demonstrate generic-only deployment without scientific dependencies |
| Reduce development-mode cost penalty | Cloud Run replaces dedicated application clusters; measure current production/development bills and tenant floor |
| Tiered redundancy | Direct GCS and Autoclass enable differentiated storage classes and lifecycle policies; define and validate protection/recovery objectives in a separate workstream |

## Resolved evaluation scope (December 24)

- Exactly two demonstration profiles: general research and hydrology. No third domain package is required.
- Compare current HydroShare with an equivalent new deployment using comparable workloads, data volumes and protection requirements; separately estimate and demonstrate the operating-cost floor for a small independent repository. Actual billing and provider costs remain to be validated.
- Document storage classes, lifecycle policies and redundancy/protection trade-offs, including archive-only findings where available. Compare durability, recovery, retrieval latency and cost; storage temperature alone is not redundancy. Implementation is deferred to the separate archive/protection workstream.
- File operations need not wait for scientific extraction. A short asynchronous delay before refreshed descriptive metadata appears is acceptable; publish coherent generations and enforce current permissions independently of processing lag.
- Demonstrate configurable Discovery end to end in both profiles; no formal search latency, throughput or indexing performance targets are required for this demo. Production benchmarking remains separate.
- Cost comparison is agreed; the broader choice of quantitative versus qualitative benefit evaluation remains open. Existing suggested measurements are candidates, not additional acceptance gates.

## Architecture decisions

- The [pilot](thin-slice.md) deploys independently alongside HydroShare. Map OIDC identities to existing users. Use HydroShare’s APIs for resource IDs, current permissions, sharing and lifecycle, and its scoped S3 access for files. Reuse modules without sharing Django models or databases. Do not create parallel resource or grant records or a Django landing page. PostgreSQL is the first option for pilot-specific operational state. Alternative databases and Keycloak authorization remain separate investigations.
- JSON in object storage is authoritative descriptive metadata. JSON Schema validation; schema.org JSON-LD default but canonical vocabulary configurable. Multiple resource schemas per deployment, default and per-resource selection, pinned schema identifiers and versions.
- Version-controlled domain packages register resource and content schemas, extension/MIME/content recognition, grouping rules, extractors, presentation, lifecycle/editability policies, adapters, Discovery fields/facets, visualization components and necessary processing services. Core security and publication guarantees cannot be overridden.
- Automatic and manual content grouping, overlapping membership, persistent manual corrections; removing groups never deletes files. Extraction triggers configurable. Celery first; define extension interface for remote extractors but defer implementation.
- User descriptive values override extracted values; protect system fields. Preserve value-level provenance, metadata revisions and immutable publication metadata/schema snapshots. Conditional writes, deterministic merges, coherent generations and recovery should follow existing detailed designs.
- Atlas is derived search index; queries and facets execute there. Landing pages and exports use merged object-storage documents. Optional shared resource-document cache in Redis; Redis remains for Celery. Enforce current authorization even with stale indexes/cache.
- Build [Mauriel’s Vue frontend](https://github.com/hydroshare/hydroshare/tree/6016-dedicated-landing-page) standalone first. Schema-driven metadata forms and displays, specialized plugin visualizations and optional authorized backend processing.
- Cloud Run first, containerized and portable; Terraform and CI/CD. Per-deployment scaling including minimum instances zero or warm. Shared PostgreSQL, Atlas, Redis and storage optional with tenant boundaries; dedicated infrastructure available.

```mermaid
flowchart TD
  C[Version-controlled configuration] --> Core[Generic HydroShare core]
  C --> P[Domain packages]
  P --> W[Celery extraction]
  Core --> DB[Pilot state only]
  Core --> H[HydroShare API]
  Core --> Proxy[Pilot S3 validation] --> U[Production S3 proxy] --> S[Object storage]
  Proxy -->|Confirmed upstream inputs| W
  W --> M[Merge and validate metadata]
  Proxy -->|Authorized inputs| M
  M --> J[Canonical resource JSON in object storage]
  J --> A[Atlas derived index]
  J --> V[Vue landing page and exports]
  J --> R[Optional Redis document cache]
  J --> B[Immutable publication snapshot]
  R --> V
  A --> D[Discovery]
  Core --> V
  Core --> D
```

The [pilot proxy](thin-slice.md#pilot-proxy-boundary) sits in front of HydroShare’s existing production S3 proxy. It validates locally and emits pilot events only after confirmed upstream success. Direct production writes bypass these checks and events. The current demonstration uses open-time and periodic reconciliation for registered resources; production-wide reconciliation remains a separate rollout concern.

## Demonstration profiles and acceptance

General repository: generic metadata, files, sharing, publication and basic Discovery without hydrology packages. Hydrology profile: GeoTIFF raster maps, shapefile vector maps and multifile recognition, CSV timestamped observations and plots, NetCDF variable/dimension selection and basic previews. Reuse existing extractors where practical. Test spatial/temporal coverage, variables, units, configurable filters, and adding a package without modifying core. Browser reads through authorized S3 access or plugin processing for tiling, slicing and subsetting.

Demonstrate resource creation with schema selection, uploads, configurable extraction, manual/automatic overlapping groups, provenance-aware merge, schema-driven editing and visualization, search and publication. Private resources restrict metadata and files; discoverable resources expose metadata but restrict files; public resources expose both; publication adds immutable snapshot and existing publication guarantees. Publication is not a prerequisite for Discovery. Test visibility transitions and revocation across index, cache, landing page, files and derived previews. Deploy both profiles through Terraform/CI/CD and evaluate the two agreed cost scenarios; other benefit metrics remain candidates pending review.

## Existing work and reuse

[Issue #6016](https://github.com/hydroshare/hydroshare/issues/6016) records S3 landing page view/edit, schema forms, authentication/access management, uploads, file browser and previews, with some items incomplete. Candidate branches: [dedicated landing page](https://github.com/hydroshare/hydroshare/tree/6016-dedicated-landing-page), [metadata extraction](https://github.com/hydroshare/hydroshare/tree/6016/landing-page-metadata-extraction), [squash rebase](https://github.com/hydroshare/hydroshare/tree/6016/landing-page-squash-rebase). The architect confirmed Mauriel's dedicated landing-page branch. See the source investigation and December 28 pilot evidence below; production suitability remains unverified.

## December 24 source investigation and decisions

Mauriel Ramirez confirmed by the architect as the author of the [6016-dedicated-landing-page implementation](https://github.com/hydroshare/hydroshare/tree/6016-dedicated-landing-page). Adopt it as the frontend starting point, subject to build/integration validation. Vue 3, Vuetify, JSON Forms, S3/Uppy and Leaflet are present; large landing/edit components embed HydroShare/schema.org assumptions and need configurable boundaries. The local cznet-vue-core dependency must be resolved for reproducible builds.

**Decision: no legacy Django aggregations in the fresh demonstration.** File-based content types replace grouping, scientific metadata, extraction and presentation. Do not modularize the old aggregation system for this demo. Generic-only images must omit scientific dependencies, not merely disable them.

Historical source evidence (December 24 branch inspection):
- [Django settings](https://github.com/hydroshare/hydroshare/blob/6016-dedicated-landing-page/hydroshare/settings.py#L399) installs hs_file_types, hs_composite_resource and hs_odm2; [core models](https://github.com/hydroshare/hydroshare/blob/6016-dedicated-landing-page/hs_core/models.py#L3852) include logical-file relationships. [Composite model](https://github.com/hydroshare/hydroshare/blob/6016-dedicated-landing-page/hs_composite_resource/models.py) imports scientific models directly.
- [HS Extract registry](https://github.com/hydroshare/hydroshare/blob/6016-dedicated-landing-page/hs_extract/hsextract/content_types/__init__.py) has a common interface but eagerly imports scientific classes even with an empty enabled list. Replace with configured package registration; reuse raster, feature, NetCDF and time-series code/tests where practical. CSV format assumptions need validation. [Merge code](https://github.com/hydroshare/hydroshare/blob/6016-dedicated-landing-page/hs_extract/hsextract/main.py) uses shallow merges and schema.org-specific relationships; extend for schema neutrality and field provenance.
- [Resource lifecycle](https://github.com/hydroshare/hydroshare/blob/6016-dedicated-landing-page/hs_core/hydroshare/resource.py) creates database metadata, handles aggregations during uploads/deletion and hardcodes CUAHSI publisher during publication. [Celery tasks](https://github.com/hydroshare/hydroshare/blob/6016-dedicated-landing-page/hs_core/tasks.py#L871) copy/delete/version using legacy metadata and collection relationships; archive generation also references aggregations.
- [ResourceAccess](https://github.com/hydroshare/hydroshare/blob/6016-dedicated-landing-page/hs_access_control/models/resource.py) and [privileges](https://github.com/hydroshare/hydroshare/blob/6016-dedicated-landing-page/hs_access_control/models/privilege.py) reference BaseResource, not scientific models. Use existing resources through the HydroShare API. [S3 authorization SQL](https://github.com/hydroshare/hydroshare/blob/6016-dedicated-landing-page/hs_s3_auth/api/database.py) directly joins legacy resource/page and privilege tables; use API-mediated decisions in the pilot, including quota, sharing, immutable state and revocation. PostgreSQL first; Keycloak and alternative operational databases later.

Implementation direction: resolve HydroShare identity and permissions and schema-selected JSON; upload through authorized storage and trigger extraction; moves/deletes reconcile file groups without deleting unrelated files; copy authorized data and applicable authored metadata, regenerate derived/system metadata and record lineage; publish using configurable publisher and validation, immutable snapshot and existing publication guarantees. Retain Celery but use idempotent file-based tasks for pilot processing after authorized HydroShare operations. Full resource versioning and legacy migration remain separate.

Validation gates: build Mauriel's frontend; boot generic-only application and worker images without scientific packages or aggregation apps; prove permission parity and S3 access/revocation for private/discoverable/public/published resources; test copy/delete/move/publication and failure recovery; then enable hydrology package without core changes. Verify complete dependency graph, image sizes, cold starts and actual costs. Initial runtime evidence now exists (see below); the remaining estimate is a provisional planning range, not measured delivery velocity.

## December 28 checkpoint evidence

The [brief checkpoint response](checkpoint-response.md) summarizes the on-track judgment and the principal unfinished objective: domain isolation. Publication and generic spatial/temporal coverage are repository capabilities, not hydrology-specific functionality.

- **Infrastructure and costs.** HydroShare 4.0 migrated Django, the S3 authorization proxy and Celery to Cloud Run, retiring MinIO/Redpanda and application GKE clusters for production, beta and development. Historical evidence records GCP spend decreasing from about $11,000 to $8,000/month by December 2025 and iRODS retirement eliminating approximately $36,000/year; do not add these estimates or use them as a current development/production cost ratio. The [cloud migration timeline](https://docs.google.com/document/d/1I4USI6nDZ1cRMKieCYKL8_nAKokVhxY2dq_JTruCQC4/edit) is supporting historical evidence, not a current bill.
- **Storage.** The direct GCS architecture permits bucket-level retention and lifecycle policies; Autoclass reaches Coldline and Archive. Storage temperature is not redundancy. Protection classes, recovery guarantees and costs remain separate validation work.
- **Live thin slice.** An independently deployed Vue application and pilot proxy have demonstrated beta sign-in, owned-resource listing and registration, schema-driven metadata view/edit, file browsing, and GeoTIFF extraction. A real authorized beta raster has produced canonical JSON-LD including spatial coverage and CRS. The current beta flow is OAuth 2.0 authorization-code with PKCE; OIDC is the intended architecture and still needs validation as an identity boundary. The pilot uses its own configurable metadata storage, not a metadata folder in the upstream resource. Registration is read-only against the source; ordinary uploads follow the source's authorization. Local Atlas Discovery is implemented and fixture-tested, but a complete live beta raster-to-search proof, revocation, recovery and isolation still need validation.
- **Deployment model.** Two independent profiles share reusable core code and can enrich/index authorized source resources using different plugin schemas and services. Demonstrate that generic-only deployments omit scientific dependencies. Shared managed infrastructure is optional, with tenant-scoped storage, identities and indexes; no production migration prerequisite.

## Preliminary engineering effort

Remaining engineer-weeks for the two-profile demonstration, revised bottom-up from the working thin slice and reuse of Vue, HS Extract and Atlas. The range is provisional and requires another engineering review of scope and acceptance criteria. It replaces the earlier greenfield 30–51 engineer-week estimate for this demonstration; do not add overlapping roadmap packages. AI-assisted development supports reuse and the observed implementation pace, not a blanket productivity discount.

| Remaining workstream | Engineer-weeks |
|---|---:|
| Core/configuration and authorization integration | 2–3 |
| Durable file metadata, validation and merge | 2–3 |
| Plugin interface and generic profile isolation | 1–2 |
| Additional shapefile, CSV and NetCDF extraction/previews | 2–4 |
| Vue and configurable Discover refinements | 1–2 |
| Metadata reconciliation, access/lifecycle checks | 2–3 |
| Reproducible deployment and cost measurement | 2–3 |
| Integration, acceptance testing and demonstration | 3–5 |
| **Total** | **15–25** |

Production migration, production-scale hardening and implementing new preservation tiers are outside this demonstration estimate and require separate assessment.

## Operating costs

Illustrative USD/month assumptions, not verified provider pricing or measured billing: PostgreSQL $100, Atlas $100, Redis $50 shared pool; per tenant compute $25, storage $10, transfer $10. Formula: shared pool / tenant count + individual costs. One tenant $295; five tenants $95 each. Assumes equal allocation and sufficient capacity; excludes support, monitoring, backups, taxes and other services. Model lightweight shared, scientific shared/dedicated and fully dedicated profiles using actual workload and protection requirements. Compare current production and development billing on comparable terms; quantify storage, transfer, extraction, minimum service costs and redundancy separately.

## Phased roadmap

| Phase | Remaining engineer-weeks | Deliverable |
|---|---:|---|
| Core and plugin foundation | 3–5 | Independent configuration, authorization, generic-only profile |
| Metadata and reconciliation | 4–6 | Durable metadata, validation, access/lifecycle and reconciliation |
| Frontend and scientific packages | 3–6 | Vue/Discover refinements and additional extractors/previews |
| Deployment and cost | 2–3 | Repeatable deployments, workload and operating-cost evaluation |
| Integration and demonstration | 3–5 | Functional, isolation, recovery and acceptance tests |
| **Total** | **15–25** | Two-profile demonstration |

Phases redistribute the remaining workstream estimate and may overlap; no production migration prerequisite.

## Separate tracks

Legacy resource migration and compatibility; Keycloak; full resource versioning; MongoDB operational persistence; remote extraction; alternative search/deployment backends; custom scientific API/workflows; admin configuration UI; production availability, disaster recovery and operational tooling; tiered redundancy/archive policy. Preserve security and metadata integrity in the demo.

## Risks and evaluation

High: legacy Django coupling, authorization consistency across storage/search/cache/processing, concurrent metadata synchronization. Medium: scientific visualization complexity, shared infrastructure isolation and cost uncertainty. Validate benefits by adding packages without core changes, measuring deployment time and costs, metadata database workload, interoperability exports, provenance and revision correctness.

## Recommendation and remaining evidence

Advance the remaining two-profile architectural demonstration, with production adoption separately gated. Review the working thin slice, Pabitra's assessment and remaining acceptance criteria, incorporate archive-only findings, establish actual cost baselines, refine the bottom-up estimate with engineering review and reconcile existing specs. Architect review first, then Callie review required by #6650. This is not a measured delivery forecast or an approved staffing or cost-recovery plan.

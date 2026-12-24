# HydroShare architecture checkpoint and implementation assessment

December 24, 2026 — draft for technical and leadership review. Related: [#6650](https://github.com/hydroshare/hydroshare/issues/6650), [existing roadmap](roadmap.md), [architecture](architecture.md). This document records the latest architect discussion and supersedes earlier open POC scope questions where explicitly resolved; detailed designs still require reconciliation.

## Executive assessment

Proceed with a fresh architectural demonstration of a configurable scientific repository, not a production-ready pilot. One independently configured deployment per tenant, optionally sharing managed infrastructure with separate data, credentials and access boundaries. Demonstrate a lightweight general research repository and a hydrology repository using the same core and different packages. Direction is technically credible; costs, effort and feasibility remain provisional.

| Checkpoint objective | Assessment |
|---|---|
| Isolate hydrology code | Strong direction; demonstrate generic-only deployment without scientific dependencies |
| Reduce development-mode cost penalty | Configurable scaling and shared infrastructure promising; compare actual production/development bills |
| Tiered redundancy | Separate workstream; incorporate completed archive-only POC findings and define protection/recovery objectives |

## Architecture decisions

- Generic core owns identity, authorization, resource lifecycle, file access, publication and orchestration. PostgreSQL first behind an application-operation persistence boundary; MongoDB operational persistence later. Retain Django authorization; Keycloak separate.
- JSON in object storage is authoritative descriptive metadata. JSON Schema validation; schema.org JSON-LD default but canonical vocabulary configurable. Multiple resource schemas per deployment, default and per-resource selection, pinned schema identifiers and versions.
- Version-controlled domain packages register resource and content schemas, extension/MIME/content recognition, grouping rules, extractors, presentation, lifecycle/editability policies, adapters, Discovery fields/facets, visualization components and necessary processing services. Core security and publication guarantees cannot be overridden.
- Automatic and manual content grouping, overlapping membership, persistent manual corrections; removing groups never deletes files. Extraction triggers configurable. Celery first; define extension interface for remote extractors but defer implementation.
- User descriptive values override extracted values; protect system fields. Preserve value-level provenance, metadata revisions and immutable publication metadata/schema snapshots. Conditional writes, deterministic merges, coherent generations and recovery should follow existing detailed designs.
- Atlas is derived search index; queries and facets execute there. Landing pages and exports use merged object-storage documents. Optional shared resource-document cache in Redis; Redis remains for Celery. Enforce current authorization even with stale indexes/cache.
- Lightweight Vue frontend; evaluate existing S3 POC before rebuilding. Schema-driven metadata forms and displays, specialized plugin visualizations and optional authorized backend processing.
- Cloud Run first, containerized and portable; Terraform and CI/CD. Per-deployment scaling including minimum instances zero or warm. Shared PostgreSQL, Atlas, Redis and storage optional with tenant boundaries; dedicated infrastructure available.

```mermaid
flowchart TD
  C[Version-controlled configuration] --> Core[Generic HydroShare core]
  C --> P[Domain packages]
  P --> W[Celery extraction]
  Core --> DB[PostgreSQL operational records]
  Core --> S[Object storage]
  W --> M[Merge and validate metadata]
  S --> M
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

## Demonstration profiles and acceptance

General repository: generic metadata, files, sharing, publication and basic Discovery without hydrology packages. Hydrology profile: GeoTIFF raster maps, shapefile vector maps and multifile recognition, CSV timestamped observations and plots, NetCDF variable/dimension selection and basic previews. Reuse existing extractors where practical. Test spatial/temporal coverage, variables, units, configurable filters, and adding a package without modifying core. Browser reads through authorized S3 access or plugin processing for tiling, slicing and subsetting.

Demonstrate resource creation with schema selection, uploads, configurable extraction, manual/automatic overlapping groups, provenance-aware merge, schema-driven editing and visualization, search and publication. Private resources restrict metadata and files; discoverable resources expose metadata but restrict files; public resources expose both; publication adds immutable snapshot and existing publication guarantees. Publication is not a prerequisite for Discovery. Test visibility transitions and revocation across index, cache, landing page, files and derived previews. Deploy both profiles through Terraform/CI/CD and measure costs, deployment time, cold starts and extraction performance.

## Existing work and reuse

[Issue #6016](https://github.com/hydroshare/hydroshare/issues/6016) records S3 landing page view/edit, schema forms, authentication/access management, uploads, file browser and previews, with some items incomplete. Candidate branches: [dedicated landing page](https://github.com/hydroshare/hydroshare/tree/6016-dedicated-landing-page), [metadata extraction](https://github.com/hydroshare/hydroshare/tree/6016/landing-page-metadata-extraction), [squash rebase](https://github.com/hydroshare/hydroshare/tree/6016/landing-page-squash-rebase). Mario Ramirez's exact implementation and reuse suitability remain unconfirmed. Review hs_extract, S3 proxy, existing deployment and Discovery code before sizing.

## Preliminary engineering effort

Engineer-weeks, planning assumptions only; not validated by code review. These estimates cover the new demonstration and overlap earlier supporting-package estimates in roadmap.md; do not add the two totals.

| Workstream | Range |
|---|---:|
| Core and persistence | 3–5 |
| Metadata storage and merge | 4–6 |
| Domain plugin framework | 3–5 |
| Frontend adaptation | 3–5 |
| Scientific extraction | 3–5 |
| Scientific visualization | 4–7 |
| Configurable Discovery | 3–5 |
| Access and publication integration | 3–5 |
| Terraform and CI/CD | 2–4 |
| Integration and demonstration | 2–4 |
| Total | 30–51 |

At two engineers allocated 75%, roughly 4.6–7.8 months assuming efficient parallelization; dependencies and coordination may extend this. Reuse could reduce effort; legacy coupling could increase it.

## Operating costs

Illustrative USD/month assumptions, not verified provider pricing or measured billing: PostgreSQL $100, Atlas $100, Redis $50 shared pool; per tenant compute $25, storage $10, transfer $10. Formula: shared pool / tenant count + individual costs. One tenant $295; five tenants $95 each. Assumes equal allocation and sufficient capacity; excludes support, monitoring, backups, taxes and other services. Model lightweight shared, scientific shared/dedicated and fully dedicated profiles using actual workload and protection requirements. Compare current production and development billing on comparable terms; quantify storage, transfer, extraction, minimum service costs and redundancy separately.

## Phased roadmap

| Phase | Engineer-weeks | Deliverable |
|---|---:|---|
| Foundation | 5–8 | Review existing work, persistence and plugin contracts, fresh deployment |
| Metadata and extraction | 8–13 | JSON, provenance, grouping, Celery |
| Frontend and packages | 7–12 | Vue and four scientific content types/visualizations |
| Discovery and lifecycle | 6–10 | Configurable search, access transitions, snapshots, cache |
| Deployment and evaluation | 4–8 | Automation, both profiles, benchmarks |

Phases redistribute workstream estimates and can overlap. No production migration prerequisite.

## Separate tracks

Legacy resource migration and compatibility; Keycloak; full resource versioning; MongoDB operational persistence; remote extraction; alternative search/deployment backends; custom scientific API/workflows; admin configuration UI; production availability, disaster recovery and operational tooling; tiered redundancy/archive policy. Preserve security and metadata integrity in the demo.

## Risks and evaluation

High: legacy Django coupling, authorization consistency across storage/search/cache/processing, concurrent metadata synchronization. Medium: scientific visualization complexity, shared infrastructure isolation and cost uncertainty. Validate benefits by adding packages without core changes, measuring deployment time and costs, metadata database workload, interoperability exports, provenance and revision correctness.

## Recommendation and remaining evidence

Advance architectural demonstration, with production adoption separately gated. Review existing code and Pabitra's assessment, confirm frontend reuse, incorporate archive-only findings, establish actual cost baselines, refine estimates and reconcile existing specs. Architect review first, then Callie review required by #6650. This is not a measured delivery forecast or an approved staffing or cost-recovery plan.

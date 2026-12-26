# HydroShare architecture roadmap

Both [thin-slice demos](thin-slice.md#reference-dataset-demo) use a pilot-only MongoDB Atlas collection and search index. Index only pilot-processed resources from the same canonical merged JSON-LD served to Vue. HydroShare governs current access. The second demo registers existing S3 objects by reference through a read-only connection, without bucket-zone integration or source mutation.

Status: draft checkpoint assessment and proposed sequence for the architect's review, not an approved assessment, release schedule or committed staffing plan. Callie reviews after the architect approves and shares it. Related: [target architecture](architecture.md), [diagrams](architecture-diagrams.md), [implementation plan and estimates](file-based-metadata.md), [checkpoint #6650](https://github.com/hydroshare/hydroshare/issues/6650).

## Current demonstration sequence (December 24)

The [checkpoint assessment](architecture-checkpoint-assessment.md) and its [source investigation](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions) supersede the earlier pilot sequence below for the fresh architectural demo. The [pilot proxy](thin-slice.md#pilot-proxy-boundary) sits in front of HydroShare’s existing production S3 proxy. It validates locally and emits pilot events only after confirmed upstream success. Direct production writes bypass these checks and events. Production-wide reconciliation is optional future work. Validate upstream delegation and revocation, reserved namespaces, service-only output protection, durable post-success delivery and cross-UI publication consistency early. Start with a reproducible standalone build of [Mauriel’s Vue frontend](https://github.com/hydroshare/hydroshare/tree/6016-dedicated-landing-page), OIDC mapping, existing resource access through the HydroShare API and [proxy validation with Vue and CLI](thin-slice.md#client-acceptance-checks), then demonstrate file metadata and hydrology plugins, Discovery and publication, and deploy/measure both profiles. The [pilot](thin-slice.md) deploys independently alongside HydroShare. Map OIDC identities to existing users. Use HydroShare’s APIs for resource IDs, current permissions, sharing and lifecycle, and its scoped S3 access for files. Reuse modules without sharing Django models or databases. Do not create parallel resource or grant records or a Django landing page. No legacy aggregation dependencies, migration or Keycloak gate for the demo. Earlier migration/rollout sequence is retained for future production adoption. The 30–51 engineer-week demo estimate is provisional and overlaps the supporting subtotal; do not add them.

Demo acceptance is functional configurable Discovery in exactly two profiles, not a performance benchmark or a third domain. Permit asynchronous metadata refresh. Evaluate both equivalent-deployment costs and the small-repository cost floor; document storage-class/lifecycle and redundancy trade-offs without implementing protection tiers. Broader benefit measurement remains open; historical benchmark and production gates below are not demo prerequisites. See [resolved evaluation scope](architecture-checkpoint-assessment.md#resolved-evaluation-scope-december-24).

## Start here

This roadmap is the entry point for the formal #6650 assessment, supported by a larger architecture roadmap and detailed designs. It expands beyond file-based metadata into deployment profiles, authorization, operating cost and data protection. It is **not yet a completed assessment**: pilot scope, costs, complete effort and the checkpoint recommendation still need evidence and review.

- **For a quick architectural orientation:** read the [architecture overview](architecture.md), then its [diagram views](architecture-diagrams.md).
- **Optional future design.** [Federation and shared tenancy](federation-and-tenancy.md) explores independent publishing and authorized remote references outside the current pilot.
- **For sequencing and estimates:** use the diagram and work packages below. The **62–108 engineer-day subtotal is not the full project estimate**.
- **For review and discussion:** start with the [review findings and questions](review.md); the [document guide](architecture.md#8-guide-to-the-specifications) links to every detailed proposal.

## Goal

Build on the current S3, proxy, Celery and Atlas architecture to make HydroShare more maintainable, reduce domain coupling and support lighter tenant configurations. Retain existing functionality during incremental adoption. Use archive-only proof-of-concept findings if available rather than assume the work needs repeating.

## Draft architecture checkpoint assessment

**Preliminary conclusion:** The architect's current judgment is that the project is broadly on track and feasible, with AI-assisted coding making implementation easier. The proposed approach is phased development alongside the current system until individual features are ready. This is a provisional assessment, not yet a measured delivery forecast: the reasoning and supporting evidence remain to be reviewed, the pilot is undefined, representative tier costs are not established, and the most resistant objective has not been identified. Phased coexistence must still preserve a single authoritative write path for each migrated resource.

| Checkpoint objective | What the package contributes | Assessment still needed |
| --- | --- | --- |
| Isolate hydrology-specific functionality | Proposes a generic repository core, schema-driven metadata and optional scientific extraction. | Inventory actual domain dependencies, define a representative generic profile and demonstrate that it runs required workflows without disabled packages, workers or services. Until then, feasibility and remaining LOE are uncertain. |
| Reduce the development-mode cost penalty | Builds on existing storage, proxy and worker foundations instead of assuming they must be replaced. | Measure current production and development baselines on comparable terms, including fixed/shared allocations. Model representative lighter configurations and usage; existing designs do not quantify a current penalty or projected savings. |
| Right-size redundancy to data value | Identifies published snapshots and protected dependencies that a protection design must preserve. | Use archive-only findings if available and define protection classes, durability and recovery objectives, restore tests and operating costs. Metadata retention and storage temperature are not evidence of differentiated redundancy. |

**Resistance and risk:** The highest-uncertainty areas identified for investigation include separating domain dependencies, making authorization/publication safe across services and storage, migrating without losing accepted edits or citations, and delivering correct, authorized Discovery at scale. These are risk areas in the proposals, not a measured ranking of which checkpoint objective has proven most resistant. Compare the three objectives once implementation evidence is available.

**Cost and effort:** No representative operating-cost ranges or complete delivery estimate have been established. The [62–108 engineer-day subtotal](#work-package-effort-already-estimated) covers only eight supporting packages and excludes substantial work; it must not be presented as the cost or LOE of the pilot or whole refactor. The architect expects AI assistance to ease implementation, but no quantified productivity improvement has been validated or applied to these estimates.

**Historical context, not a current cost baseline:** The supplied internal draft, [*HydroShare: RENCI to cloud timeline*](https://docs.google.com/document/d/1I4USI6nDZ1cRMKieCYKL8_nAKokVhxY2dq_JTruCQC4/edit) (access may be restricted), provides historical context on infrastructure changes and cost reductions. It is not a current itemized production/development bill or a tenant cost model. Although #6650 describes its linked document as remaining metadata effort, the supplied PDF is a cloud-migration timeline and does not provide that detailed LOE or the archive-only protection findings; proceed with the assessment without assuming those inputs are available.

**Decision and review:** Review the preliminary on-track judgment and its reasoning, define the pilot, gather baseline and tier evidence, size remaining work and confirm a recommendation with assumptions and residual risks. The architect reviews this assessment first; after approval it can be shared with Callie for the review required by #6650. See the [review findings](review.md) for questions and the remaining evidence.

### Candidate cost scenarios for discussion

These are illustrative comparisons, not approved offerings, recovery promises, pilot requirements or measured prices. Set workload quantities and protection objectives with stakeholders before estimating.

| Scenario | Candidate configuration / workload | What it helps assess |
| --- | --- | --- |
| Current HydroShare production and development | Existing service footprint, data, traffic and protection, measured over the same representative period. Include linked services and shared costs with explicit allocation. | Actual present-day environment costs and the development-mode penalty; distinguish shared from dedicated services and historical from future savings. |
| Small generic repository | Core identity, sharing, storage, generic metadata and basic Discovery; low activity; scientific modules disabled where feasible. | Minimum practical service floor and savings available from generic-only packaging. |
| Active scientific repository | Core plus selected scientific extractors and presentation, with recurring uploads and search. | Incremental processing, storage, search and operational costs of enabled domain functionality. |
| Preservation-oriented repository | Core plus a material published-data inventory, protection and recovery targets to be agreed; activity and extraction specified separately. | Sensitivity to storage growth, replication, backup and restore, without assuming that logical retention or a storage class provides a redundancy guarantee. |

For each scenario document data volume and growth, users, upload/download/search rates, data transfer, enabled modules, availability and recovery requirements, storage and backup, worker/service floors, shared allocations and demand sensitivity. Show one-time migration and implementation effort separately from recurring operating costs. Compare like-for-like protection and service levels; do not assume the three candidate configurations correspond to any existing or approved customer tier.

## Suggested delivery sequence

```mermaid
flowchart TD
  A["0. Verify current capabilities and pilot scope"] --> B["1. Schema and authorization contracts"]
  B --> C["2. End-to-end file metadata slice"]
  C --> D["3. Landing page, generic inventory and basic Discover"]
  C --> E["4. Shadow migration and cohort validation"]
  D --> E
  E --> F{"Pilot acceptance and cost evidence"}
  F -->|"Approved"| G["Incremental rollout"]
  F -->|"Not met"| H["Refine scope or repair"]
  H --> E
  G --> I["Expand domain content and scientific discovery"]
  G --> J["Enhanced versioning, publication and retention"]
  G --> K["New OpenAPI clients"]
  A --> L["Parallel: Atlas benchmark, modularization and cost baseline"]
  A --> KC["Keycloak access-control investigation"]
  KC -->|"Provider decision before provider-specific work"| F
  L --> F
  click A href "review.md"
  click B href "architecture.md#8-guide-to-the-specifications"
  click C href "architecture-diagrams.md#3-metadata-composition-and-provenance"
  click D href "resource-landing-page.md"
  click E href "metadata-migration.md"
  click F href "review.md#1-checkpoint-and-pilot-scope"
  click G href "metadata-migration.md#rollout-and-rollback"
  click H href "review.md"
  click I href "discovery-content-metadata.md"
  click J href "resource-versioning.md"
  click K href "openapi-clients.md"
  click L href "review.md#2-cost-redundancy-and-effort"
  click KC href "keycloak-access-control-investigation.md"
```

Stage numbers express dependencies, not dates. Work after the pilot gate can proceed sooner if capacity and stakeholder priorities allow. The precise pilot essentials remain a team decision; minimum publication/access guarantees are never optional.

Diagram links may not be interactive in every Markdown renderer. The stage links below provide the same navigation, including links to the relevant diagrams:

| Diagram node | Architecture and design links |
| --- | --- |
| 0. Baseline and feasibility | [Review questions](review.md#1-checkpoint-and-pilot-scope), [existing-to-target view](architecture-diagrams.md#1-existing-foundation-and-target-delta) |
| 1. Schema and authorization | [Schema](schema-registry.md), [access policy](metadata-access-policy.md), [authorized edit diagram](architecture-diagrams.md#2-authorized-metadata-read-and-edit) |
| 2. File metadata slice | [Generations](metadata-generations.md), [processing](metadata-processing.md), [composition diagram](architecture-diagrams.md#3-metadata-composition-and-provenance), [recovery diagram](architecture-diagrams.md#4-batched-event-pipeline-and-recovery) |
| 3. Generic repository | [Landing page](resource-landing-page.md), [HS Extract](hs-extract.md), [module boundary diagram](architecture-diagrams.md#10-candidate-domain-module-boundary) |
| 4. Migration and pilot | [Migration](metadata-migration.md), [migration diagram](architecture-diagrams.md#8-migration-and-rollback), [pilot questions](review.md#1-checkpoint-and-pilot-scope) |
| Pilot gate and rollout | [Checkpoint questions](review.md#1-checkpoint-and-pilot-scope), [rollout and rollback](metadata-migration.md#rollout-and-rollback) |
| Expanded functionality | [Discovery](discovery-content-metadata.md) and [diagram](architecture-diagrams.md#6-discovery-projection-and-search); [versioning](resource-versioning.md) and [diagram](architecture-diagrams.md#7-resource-versions-file-snapshots-and-metadata-generations); [retention](metadata-retention.md) and [diagram](architecture-diagrams.md#9-retention-and-dependency-protection); [clients](openapi-clients.md) |
| Parallel investigations | [Cost, modularization and protection questions](review.md#2-cost-redundancy-and-effort), [Discovery benchmark](discovery-indexing-investigation.md), [Keycloak investigation](keycloak-access-control-investigation.md) |
| Optional cache | [Caching proposal](caching.md), [cache diagram](architecture-diagrams.md#11-shared-resource-json-ld-cache) |

| Stage | Deliverable | Exit evidence |
| --- | --- | --- |
| 0. Baseline and feasibility | Confirm deployed proxy support, ETags and immutable object revisions; inspect event and broker paths; sample legacy resources and Atlas candidates; start [Keycloak access-control investigation](keycloak-access-control-investigation.md); agree pilot scope. | Capability matrix, baseline performance/cost inputs, representative sample and stakeholder priorities. |
| 1. Foundation contracts | [Schema registry](schema-registry.md), [access policy](metadata-access-policy.md), generation format and ownership, generic module boundaries. | Immutable version/schema references, fail-closed validation, two-editor conflict and permission-revocation tests. |
| 2. Thin end-to-end slice | [Metadata generation and provenance](metadata-generations.md) + [processing and recovery](metadata-processing.md) for one resource and one optional extractor. | S3 conditional edit, deterministic merge, last-good generation, coherent promotion, idempotent search sync and recovery. |
| 3. Generic repository | [Landing page](resource-landing-page.md), standard file access, generic inventory, schema-based editing and basic Discovery; verify generic-only packaging. | Generic tenant renders and edits without disabled domain dependencies; access parity and existing client behavior validated. |
| 4. Migration and pilot | [Migration](metadata-migration.md), deploy behind flags, shadow reads then writes, rollback and cohort metrics. | No unexplained parity mismatches; citeable resources and saved edits preserved; checkpoint objectives reviewed. |
| 5. Expanded functionality | Rich content-type and associated file search, [scientific Discovery](discovery-content-metadata.md), [versioning/publication](resource-versioning.md), [retention](metadata-retention.md), [OpenAPI clients](openapi-clients.md). | Search benchmark and query semantics; publication snapshot/dependency correctness; compatibility contract and generated-client tests. |

A minimum retention and publication safety mechanism is required whenever immutable generations or published resources are used, even if advanced lifecycle features are staged later. No automatic destructive cleanup for entire working versions or new DOI policy is implied by the roadmap.

The Keycloak investigation can run in parallel with provider-neutral schema and access-contract work. Complete its recommendation before committing to a provider-specific implementation or migration; keep Django authority as baseline meanwhile.

## Work package effort (already estimated)

| Work package | Engineer-days |
| --- | ---: |
| Schema registry | 5–9 |
| Access policy | 7–12 |
| Generation and provenance | 9–14 |
| Processing | 6–10 |
| Versioning and publication | 12–21 |
| Migration | 7–13 |
| OpenAPI and clients | 12–22 |
| Metadata retention | 4–7 |
| **Supporting subtotal** | **62–108** |

The subtotal is inherited from the [implementation plan](file-based-metadata.md). It is not a duration or a full modernization estimate. It includes focused tests/documentation, assumes existing foundations, and is not a measured velocity. Do not add overlapping lifecycle-only estimates. Split each package into pilot-required and later tasks after pilot scope is agreed.

### Separately sized architectural investigation

[Mapping hs_access_control to Keycloak](keycloak-access-control-investigation.md): **7–12 engineer-days** to map current semantics, prototype native resource/scope policies, test parity/revocation/scale, compare alternatives and recommend an authority. Outside the subtotal; review overlap with the access-policy package. Production implementation and migration are unestimated.

### Unestimated work and evidence to collect before a full LOE

| Work not covered end to end by the subtotal | Sizing input |
| --- | --- |
| Landing page UI replacement and content-type interactions | Existing component inventory; prototype form rendering; list/detail parity cases. |
| HS Extract content-type expansion and generic/domain module separation | Dependency/import graph, image size, extraction throughput and representative formats. |
| Actual Discovery implementation and Atlas benchmarks | BSON size distributions, index scale/latency/cost, same-child filters and unique-resource pagination. |
| Authorization provider implementation and grant migration (if approved) | Keycloak mapping results, semantic parity and scale benchmarks, rollout and rollback strategy. |
| Bulk migration execution and rollout operations | Resource count and complexity distribution, shadow comparison rate, exception review effort. |
| Deployment profiles and development-mode cost overhead | Representative current usage, minimum service footprint, shared allocations and measurable configuration deltas. |
| Tiered protection/redundancy | Data classification, recovery requirements, restore tests, cost model, archive-only findings. |
| Storage deduplication, permanent purge and governance | Separate approvals, capabilities, safety analysis and estimates if undertaken. |

No aggregate LOE until the unestimated scope and overlaps are reviewed. The eight supporting packages can be revised after the proxy integration test, representative migration sample and generated-client pilot.

## Architecture checkpoint and decision gates

- Authorization authority: approve a provider-neutral action contract and select a provider only after [Keycloak investigation](keycloak-access-control-investigation.md) proves parity, scalability, revocation safety and cost tradeoffs.
- Domain isolation: demonstrate generic metadata processing without optional scientific packages/workers; prove enabled modules still work.
- Development-mode penalty: compare production and development in a recent representative billing window; separate fixed shared services from usage, and historical savings from future projections.
- Redundancy: compare protection levels for published, private and scratch/dormant data by explicit durability/recovery objectives. Autoclass/storage temperature and logical retention alone do not establish redundancy.
- Pilot go/no-go: record functional acceptance, security and recovery evidence, operating cost ranges, risk, staffing assumptions and scope. Do not expand rollout if access, data or citation parity is not established.
- Governance: confirm permitted edits/DOI profile, permanent deletion policy and any opt-out behavior for automatically detected content types. Keep unresolved decisions open rather than embed them in implementation defaults.

## Suggested next work

1. Confirm what must be present in the lighter-tenant pilot, including whether advanced publication/versioning and new clients are prerequisites.
2. Establish current cost and operational baseline; incorporate archive-only findings if available.
3. Run the [Keycloak access-control investigation](keycloak-access-control-investigation.md), proxy capability tests and [Discovery indexing investigation](discovery-indexing-investigation.md); verify the benchmark command against representative data without modifying production.
4. Size unestimated work and assemble a dependency-aware checkpoint LOE with the team.

## Optional caching pilot

Run the [shared resource JSON-LD caching investigation and pilot](caching.md) alongside Discovery and landing-page read-path work. Atlas executes every search; both consumers share verified, authorized resource documents from the same optional Redis namespace. Benchmark full-document search versus ID-based search and S3-backed document hydration, including cross-consumer cache reuse. Verify broker isolation, generation and permission freshness, and measurable latency/load benefits before enabling. This is optional and not a pilot prerequisite; effort is outside the existing subtotal and remains unestimated.

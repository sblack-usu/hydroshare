# HydroShare architecture roadmap

Status: proposed sequence for review, not a release schedule or committed staffing plan. Related: [target architecture](architecture.md), [diagrams](architecture-diagrams.md), [implementation plan and estimates](file-based-metadata.md), [checkpoint #6650](https://github.com/hydroshare/hydroshare/issues/6650).

## Goal

Build on the current S3, proxy, Celery and Atlas architecture to make HydroShare more maintainable, reduce domain coupling and support lighter tenant configurations. Retain existing functionality during incremental adoption. The archive-only investigation is an input, not a repeated work package.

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
```

Stage numbers express dependencies, not dates. Work after the pilot gate can proceed sooner if capacity and stakeholder priorities allow. The precise pilot essentials remain a team decision; minimum publication/access guarantees are never optional.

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
2. Establish current cost and operational baseline; use archive-only assessment findings already prepared.
3. Run the [Keycloak access-control investigation](keycloak-access-control-investigation.md), proxy capability tests and [Discovery indexing investigation](discovery-indexing-investigation.md); verify the benchmark command against representative data without modifying production.
4. Size unestimated work and assemble a dependency-aware checkpoint LOE with the team.

## Optional caching pilot

Run the [shared resource JSON-LD caching investigation and pilot](caching.md) alongside Discovery and landing-page read-path work. Atlas executes every search; both consumers share verified, authorized resource documents from the same optional Redis namespace. Benchmark full-document search versus ID-based search and S3-backed document hydration, including cross-consumer cache reuse. Verify broker isolation, generation and permission freshness, and measurable latency/load benefits before enabling. This is optional and not a pilot prerequisite; effort is outside the existing subtotal and remains unestimated.

# HydroShare target architecture: file-based metadata

Both [thin-slice demos](thin-slice.md#reference-dataset-demo) use a pilot-only MongoDB Atlas collection and search index. Index only pilot-processed resources from the same canonical merged JSON-LD served to Vue. HydroShare governs current access. The second demo registers existing S3 objects by reference through a read-only connection, without bucket-zone integration or source mutation.

Status: proposed design for [architecture checkpoint #6650](https://github.com/hydroshare/hydroshare/issues/6650). This is a synthesis of the detailed specifications, not a deployment description or an approved pilot commitment.

**Companions:** [implementation roadmap](roadmap.md) · [architecture diagrams](architecture-diagrams.md) · [work-package estimates and existing foundations](file-based-metadata.md).

## Current demonstration decisions (December 24)

The [checkpoint assessment and source investigation](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions) supersede conflicting pilot assumptions below. Fresh deployment, no legacy aggregation models or scientific dependencies in generic core; file-based content types replace aggregations. The [pilot](thin-slice.md) deploys independently alongside HydroShare. Map OIDC identities to existing users. Use HydroShare’s APIs for resource IDs, current permissions, sharing and lifecycle, and its scoped S3 access for files. Reuse modules without sharing Django models or databases. Do not create parallel resource or grant records or a Django landing page. Build [Mauriel’s Vue frontend](https://github.com/hydroshare/hydroshare/tree/6016-dedicated-landing-page) first and verify [conditional S3 editing](thin-slice.md#client-acceptance-checks). PostgreSQL first; Keycloak, migration and full resource versioning are separate tracks. Existing migration sections describe future production adoption, not demo prerequisites.

The demo uses exactly two profiles (general research and hydrology). File changes may be reflected in descriptive metadata after a short asynchronous processing delay; authorization must remain current. Demonstrate configurable Discovery without formal performance targets. Compare equivalent HydroShare deployments and the small-repository cost floor; document storage protection options without implementing new redundancy tiers. See [resolved evaluation scope](architecture-checkpoint-assessment.md#resolved-evaluation-scope-december-24).

## 1. Architectural intent

Move resource and content-type descriptive metadata from database-managed structures to versioned, schema-governed JSON objects. Use the existing S3-compatible storage interface, authorization boundary, Celery event pipeline and Atlas Discovery. Separate generic repository functionality from scientific processing and presentation so a tenant need not deploy domain packages it does not use.

In practical terms, an authorized user edits metadata through the existing S3-facing boundary; background processing validates it and produces a coherent, versioned representation for the landing page and search. Publication snapshots and access controls remain protected. A generic deployment would retain core repository capabilities while enabling only the scientific extensions it needs. Whether this configuration meets pilot needs and actually costs less is still to be demonstrated.

The existing 4.x system provides S3-backed storage, direct authorized file access, metadata sidecars, event-driven extraction and a JSON-LD search synchronization path. The design extends these foundations rather than replacing them. See [existing foundation and implementation references](file-based-metadata.md#existing-foundation-and-incremental-delta).

## 2. Logical boundaries

```mermaid
flowchart LR
  C["Web UI and standard S3 clients"] --> A["Existing HydroShare lifecycle and permissions API"]
  K["Keycloak identity"] --> A
  P["Pilot S3 proxy"] -->|Current access| A
  C -->|"Scoped S3 reads and writes"| P
  P --> U["Production HydroShare S3 proxy"] --> O[("Object storage: data, user JSON, protected metadata")]
  P -->|Confirmed upstream mutations only| E["Pilot event routing"]
  E --> W["Celery: generic inventory, validation, merge"]
  W -->|Authorized reads| P
  S["Pilot schemas and policy"]
  S --> P
  S --> W
  W --> X["Optional scientific extractors"]
  X --> W
  W --> G["Verified metadata generations"]
  G -->|Protected writes| P
  C --> REG[Reference manifest] --> W
  W -->|Read-only scoped access| SRC[Existing S3 dataset]
  G --> I["Authorized Discovery synchronization"]
  I --> D[("Pilot Atlas collection and search index")]
  C --> Q["Discovery API"]
  A --> Q
  D --> Q
  Q -->|"Authorized resource IDs and revisions"| MR["Shared JSON-LD reader"]
  C --> LP["Resource landing page"]
  LP --> MR
  A --> MR
  MR <-->|"Resource documents"| R[("Optional Redis document cache")]
  MR -->|"Cache miss / bypass"| P
  Q --> C
```

The [pilot proxy](thin-slice.md#pilot-proxy-boundary) sits in front of HydroShare’s existing production S3 proxy. It validates locally and emits pilot events only after confirmed upstream success. Direct production writes bypass these checks and events. Production-wide reconciliation is optional future work.

Arrows are logical data/control paths. The shared JSON-LD reader on the Discovery path is a candidate subject to benchmarking, not a selected replacement for full-document Atlas responses. HydroShare exposes current authorization decisions through its API. Keycloak supplies existing identity integration; the [hs_access_control mapping investigation](keycloak-access-control-investigation.md) evaluates moving membership/sharing and authorization decisions to Keycloak or a hybrid provider, before choosing a target. Deploy the pilot and extractor independently. Read current permissions at the access boundary; the search index is derivative, not the source of permissions.

| Boundary | Authoritative responsibility |
| --- | --- |
| OIDC identity and HydroShare API authorization | Existing identity integration plus resource identity, resource series/version relationship, lifecycle state, sharing, group membership, policy assignment and DOI orchestration. A future authorization provider remains under investigation. |
| Pilot S3 proxy | Current rights, short-lived scoped access, schema and field-diff validation for authored JSON, optimistic concurrency and protected namespaces. |
| S3-compatible object storage | Data files, authored metadata, protected system and extracted input revisions, immutable manifests, canonical JSON-LD and retained publication dependencies. |
| Schema and policy registry | Immutable revisions, active tenant/type bindings, reader/transform versions and validated policy rules. |
| HS Extract / Celery | Generic inventory, optional extraction, validation, precedence, provenance, batching, generation promotion, recovery and status. |
| Discover / Atlas | Derived authorized searchable representation of the latest eligible resource version and successful generation; executes every query. |
| Shared JSON-LD reader / optional Redis | Non-authoritative cache of the same verified resource document used by Discovery and landing pages; authorized S3 read on miss. |

## 3. End-to-end data contract

Resource and content-type input documents reference their declared schema versions. Users edit only their authored JSON through S3; trusted workflows own system and extracted fields. An eligible user scalar wins until reset; protected fields remain system-authoritative. Collections and ordinary file inventory retain their own semantics. Files are identified by full resource-relative path; file replacement preserves identity, a move does not. Membership may overlap and removing a content type never removes files.

A generation pins exact input revisions and schema, policy and extractor versions. Validate outputs, write immutable generation data, and advance a stable current pointer conditionally. On error retain the previous successful result and show safe status. A search update is tied to successful generation and effective access-policy revision. Published resource snapshots remain immutable, while permitted corrections and derived regeneration append new generations. Public presentation/search excludes restricted provenance and uses current access. Historical retained data does not confer authorization.

Detailed specifications: [landing page](resource-landing-page.md), [HS Extract](hs-extract.md), [schemas](schema-registry.md), [access](metadata-access-policy.md), [generations](metadata-generations.md), [processing](metadata-processing.md), [Discovery](discovery-content-metadata.md), [versioning](resource-versioning.md), [retention](metadata-retention.md).

## 4. Tenant deployment profiles (candidate)

The [future federation and shared tenancy proposal](federation-and-tenancy.md) separates cross-site resource references from isolation within a deployment. Neither is required for the initial thin slice.

| Capability | Generic repository core | Domain-enabled repository |
| --- | --- | --- |
| Identity, resources, access, storage, file inventory | Required | Required |
| Schema-based resource metadata, JSON-LD and basic search | Required | Required |
| Scientific content-type extraction and presentation | Optional | Enable selected extensions |
| Domain schemas and extractor-specific dependencies | Do not load disabled modules | Install declared dependencies for enabled extensions |
| Advanced discovery and publication/API enhancements | Stage according to pilot acceptance | Stage according to pilot acceptance |

The archive-only proof of concept is separate work; incorporate its findings if available. A lighter tenant is a deployment configuration, not an assertion that shared databases or infrastructure can be safely partitioned without additional design. Tenant isolation, module registration interfaces, worker placement, packaging, supported profiles and default policy need explicit verification and team approval.

## 5. Compatibility and migration

Use per-resource feature flags and a verified conversion checkpoint. Keep legacy routes operational through adapters where supported; never make both legacy and file-based stores independently authoritative. Compare shadow reads for data, permissions, publication and discovery parity. Unknown historical provenance or ambiguous lineage remains explicit. Rollback preserves post-cutover user edits and existing citations. See [migration](metadata-migration.md) and [OpenAPI clients](openapi-clients.md).

## 6. Architecture decisions and unresolved evidence

| Decision | Current position |
| --- | --- |
| Storage protocol | Standard S3 operations via pilot proxy forwarding to the production proxy; no new metadata write API for ordinary file editing. |
| Concurrency | Conditional reads/writes with ETag and exact object revisions; verify backend behavior. ETags are not distributed locks. |
| Events | Pilot Celery and local post-success routing; recover duplicate, delayed and missing notifications. |
| Resource authorization provider | [Keycloak mapping investigation](keycloak-access-control-investigation.md) is an early gate. Compare native and hybrid approaches, retain Django baseline until measured parity and approval. |
| Search storage | Embedded vs separate/hybrid documents remains benchmark-dependent. See [investigation](discovery-indexing-investigation.md). |
| Publication | Frozen original snapshot, configurable policy for permitted edits and DOI issuance; preserve current baseline initially. |
| Retention and protection | Dependence-aware retention safeguards; destructive purge policy and redundancy tiers remain open. Storage-class lifecycle policy is not a redundancy guarantee. |
| API | Maintain existing consumers; introduce versioned OpenAPI and generated clients incrementally. |
| Pilot | Generic-first sequencing recommended, not yet approved. See [roadmap](roadmap.md). |

Quantify the remaining cost floor by configuration and measure current operating baselines before claiming savings. Assess domain isolation, reduced development-mode cost penalty and differentiated protection separately; all support [#6650](https://github.com/hydroshare/hydroshare/issues/6650).

## 7. Optional shared caching

See [caching specification](caching.md). One candidate has Atlas execute every Discovery query and return ordered IDs, generation/policy references and live query-specific details, with Discovery and the landing page sharing an optional Redis cache of the same authorized resource JSON-LD generation. Compare that whole read path, including S3 hydration, with full-document Atlas responses before selecting it. In the cache proposal, a reusable Python library provides Redis access; services own invalidation and check current authorization. Generation- and policy-aware keys prevent mixing revisions, and cache hits do not confer access. Reuse Celery Redis only after broker isolation is demonstrated. Cache failure bypasses to authoritative sources; no new required service. No query-result caching is proposed initially.

## 8. Guide to the specifications

These are proposals and investigation plans, not proof of deployed behavior. Some detailed sections describe working agreements; their scope and stakeholder approval still need confirmation at the checkpoint.

| If you want to understand... | Read | Diagram |
| --- | --- | --- |
| Sequence, effort and decision gates | [Roadmap](roadmap.md), [implementation plan and estimates](file-based-metadata.md), [review findings](review.md) | [Current and target](architecture-diagrams.md#1-existing-foundation-and-target-delta) |
| Optional external execution after the thin slice | [Resource workspaces and FIMBox connector proposal](workflow-connectors.md) | — |
| Forms and metadata editing | [Landing page](resource-landing-page.md), [schema registry](schema-registry.md), [access policy](metadata-access-policy.md) | [Authorized read and edit](architecture-diagrams.md#2-authorized-metadata-read-and-edit) |
| Scientific files and metadata generation | [HS Extract](hs-extract.md), [generations and provenance](metadata-generations.md), [processing and recovery](metadata-processing.md) | [Composition](architecture-diagrams.md#3-metadata-composition-and-provenance), [event pipeline](architecture-diagrams.md#4-batched-event-pipeline-and-recovery), [file relationships](architecture-diagrams.md#5-resource-and-scientific-content-relationships) |
| Search behavior and physical design | [Discovery requirements](discovery-content-metadata.md), [indexing investigation](discovery-indexing-investigation.md) | [Discovery](architecture-diagrams.md#6-discovery-projection-and-search) |
| Versions, migration and preservation | [Versioning and publication](resource-versioning.md), [migration](metadata-migration.md), [retention](metadata-retention.md) | [Versions](architecture-diagrams.md#7-resource-versions-file-snapshots-and-metadata-generations), [migration](architecture-diagrams.md#8-migration-and-rollback), [retention](architecture-diagrams.md#9-retention-and-dependency-protection) |
| Deployment and access alternatives | [Keycloak investigation](keycloak-access-control-investigation.md), [access policy](metadata-access-policy.md) | [Module boundary](architecture-diagrams.md#10-candidate-domain-module-boundary) |
| Client compatibility | [OpenAPI and clients](openapi-clients.md), [migration](metadata-migration.md) | [Migration](architecture-diagrams.md#8-migration-and-rollback) |
| Optional read-path caching | [Caching proposal](caching.md) | [Shared cache](architecture-diagrams.md#11-shared-resource-json-ld-cache) |

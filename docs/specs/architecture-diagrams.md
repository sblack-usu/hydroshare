# HydroShare architecture diagrams

Proposed logical views, not production topology. Authorization diagrams show the existing Django authorization baseline; [Keycloak authorization-provider candidates](keycloak-access-control-investigation.md#4-alternatives-and-proof-of-concept) are documented separately and are not yet selected. See [architecture overview](architecture.md) and [roadmap](roadmap.md). Mermaid diagrams are version-controlled as text so they can be reviewed and maintained with the specifications. Nodes named as functions do not require independently deployed services.

## Current demonstration scope (December 24, 2026)

The following diagrams include future production migration/versioning views. The [pilot](thin-slice.md) deploys independently alongside HydroShare. Map OIDC identities to existing users. Use HydroShare’s APIs for resource IDs, current permissions, sharing and lifecycle, and its scoped S3 access for files. Reuse modules without sharing Django models or databases. Do not create parallel resource or grant records or a Django landing page. See the [S3 validation contract](metadata-access-policy.md#write-path-and-audit).

```mermaid
flowchart LR
  V[Mauriel Vue frontend] --> A[Standalone pilot]
  A -->|Mapped OIDC user| H[Existing HydroShare API]
  V --> S[Pilot S3 proxy]
  C[Ordinary S3 clients] --> S
  S -->|Current rights and lifecycle| H
  S -->|Validated conditional PUT| U[Production HydroShare S3 proxy]
  U --> O[Object storage]
  B[Direct production client] -->|No pilot event guarantee| U
  S -->|Reject without replacement| R[S3 error]
  S -->|Confirmed upstream success| Q[Event routing and Celery]
  Q --> X[Independent extraction and merge]
  X -->|Protected output via pilot proxy| S
  V --> R[Register manifest or refresh] --> Q
  X -->|Scoped reads only| SRC[External S3 dataset]
  X -->|Promoted generation| J[Canonical pilot JSON-LD]
  J --> D[Pilot Atlas collection and index]
  J -->|Authorized landing view| A
  A -->|Query and facets with current HydroShare and source rights| D
```


See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

## 1. Existing foundation and target delta

```mermaid
flowchart TB
  subgraph NOW["4.x foundation (simplified)"]
    A["Django metadata and resource lifecycle"] --> B["S3 proxy / object storage"]
    B --> C["Celery / HS Extract"]
    C --> D["JSON-LD sidecars"]
    D --> E["Atlas Discover synchronization"]
  end
  subgraph TARGET["Proposed extensions"]
    F["HydroShare lifecycle and authorization API"]
    KC["Keycloak identity"] --> F --> G["Pilot proxy: scoped access, field policy, conditional writes"]
    G --> UP[Production S3 proxy] --> H["File-based authored metadata and content"]
    H --> I["Generic processing and optional extractors"]
    I --> J["Coherent generations, provenance and manifests"]
    J --> K["Schema-based landing page"]
    J --> L["Revision-aware Atlas Discovery"]
  end
  NOW -->|"Reuse infrastructure; migration is future production work"| TARGET
```

The earlier architecture already supports sidecars and event-based updates; the target makes authored JSON authoritative for migrated resources. See [implementation plan](file-based-metadata.md).

## 2. Authorized metadata read and edit

```mermaid
sequenceDiagram
  actor Editor
  participant UI as Vue frontend or S3 CLI
  participant Auth as HydroShare API
  participant Proxy as Pilot S3 proxy
  participant Store as Production HydroShare S3 proxy
  participant Q as Celery event path
  Editor->>UI: Open resource and edit
  UI->>Auth: Request short-lived scoped access
  Auth-->>UI: Grant for permitted paths / actions
  UI->>Proxy: GET current authored JSON and ETag
  Proxy->>Auth: Resolve current access and policy
  Proxy->>Store: Read authorized objects
  Store-->>Proxy: Authorized JSON and ETag
  Proxy-->>UI: JSON and ETag
  UI->>UI: Render schema, validate pending edits
  UI->>Proxy: PUT user JSON with If-Match
  Proxy->>Auth: Recheck rights and publication state
  Proxy->>Proxy: Verify field diff, schema and policy
  alt Denied or invalid locally
    Proxy-->>UI: S3 error, previous object unchanged
  else Locally valid
    Proxy->>Store: Scoped conditional PUT
    alt Upstream confirms commit
      Store-->>Proxy: New revision
      Proxy->>Q: Durably record pilot input event
      Proxy-->>UI: Success and ETag
    else Upstream rejects
      Store-->>Proxy: Denial or precondition failure
      Proxy-->>UI: S3 error, no event
      UI->>UI: Retain pending edits
    end
  end
```

The [pilot proxy](thin-slice.md#pilot-proxy-boundary) sits in front of HydroShare’s existing production S3 proxy. It validates locally and emits pilot events only after confirmed upstream success. Direct production writes bypass these checks and events. Production-wide reconciliation is optional future work. Verify crash recovery and uncertain outcomes at the linked checkpoints. First writes use If-None-Match: *. An ordinary S3 client uses the same proxy checks. Validate at processing time independently. See [access](metadata-access-policy.md) and [landing page](resource-landing-page.md).

## 3. Metadata composition and provenance

```mermaid
flowchart TD
  U["Authored JSON: user values and suppressions"] --> V["Validate declared schema versions"]
  S["Protected system metadata"] --> V
  E["Extracted metadata for exact data revisions"] --> V
  X["Other authorized sources, if enabled"] --> V
  R["Schema registry and pinned merge policy"] --> V
  V --> M["Merge resource and content-type metadata"]
  M --> P["Value-level protected provenance"]
  M --> J["Canonical JSON (schema.org JSON-LD default)"]
  M --> F["File inventory and content summaries"]
  P --> G["Immutable generation manifest"]
  J --> G
  F --> G
  G --> C["Verify and conditionally advance current pointer"]
  C --> A["Authorized audience projection"]
  C --> D["Authorized search projection"]
```

Editable scalars favor explicit user values until reset; protected fields are system-authoritative. Lists use field-specific identities/normalization and retain source derivations. No sensitive provenance in public projections. See [generations](metadata-generations.md) and [schema registry](schema-registry.md).

## 4. Batched event pipeline and recovery

```mermaid
flowchart TD
  S["Registration, refresh, confirmed pilot mutation or approved policy/schema change"] --> P["Persist pending revision and affected paths"]
  P --> B["Coalesce: 10 s quiet or 60 s max by default"]
  B --> C["Worker claims batch with recoverable lease"]
  C --> R["Resolve current objects, exact input revisions"]
  R --> E["Extract only required changes; reuse valid facts"]
  E --> V["Validate and merge"]
  V --> J["Write immutable outputs and manifest"]
  J --> K{"Complete and current?"}
  K -->|"Yes"| M["Conditional pointer promotion"]
  K -->|"No"| L["Prior generation remains current"]
  M --> I["Emit logical Discovery update"]
  I --> D["Index current authorized generation"]
  L --> T["Retry eligible stage or flag review"]
  T --> P
  H["Scheduled reconciliation"] --> P
  H --> I
  P -->|"New arrivals during claim"| N["Next pending batch"]
  N --> B
```

The maximum wait bounds initiation, not completion. Reconciliation finds interrupted work and missed events. Indexing failure does not invalidate the merged generation. See [processing](metadata-processing.md).

## 5. Resource and scientific content relationships

```mermaid
flowchart TB
  R["Resource version"] --> I["File inventory"]
  R --> C1["Content type A: automatic"]
  R --> C2["Content type B: manual"]
  I --> F1["data/a.nc"]
  I --> F2["data/b.csv"]
  I --> F3["data/readme.txt"]
  C1 -->|"Member"| F1
  C2 -->|"Member"| F1
  C2 -->|"Member"| F2
  C1 --> M1["Merged metadata and protected provenance"]
  C2 --> M2["Merged metadata and protected provenance"]
```

A file can belong to several content types; ordinary inventory includes nonmembers and unsupported formats. Removing a type does not remove data. A replacement at the same relative path retains logical file identity. S3 copy/delete may change identity; carry authored values only when trustworthy source information exists, never infer manual membership. See [HS Extract](hs-extract.md).

## 6. Discovery projection and search

```mermaid
flowchart TD
  A["Current generation manifest"] --> B["Validate generation and effective access-policy revision"]
  P["Access / discoverability change"] --> B
  B --> C{"Eligible for indexed projection?"}
  C -->|"No"| R["Remove or invalidate"]
  C -->|"Yes"| D["Latest eligible resource version per series"]
  D --> E["Resource fields, successful content metadata, ordinary file inventory"]
  E --> L["Atlas projection: layout to be benchmarked"]
  Q["Query: resource, scientific and file predicates"] --> L
  L --> M["Match same content type and same associated file"]
  M --> S["Enforce current authorization; deduplicate series"]
  S --> H["Resource results, matched details and safe facets"]
```

Candidate storage layouts include embedded, separate collections/documents and hybrid. This figure describes query semantics, not a selected physical schema. New scientific/file indexing is public-resource-only; preserve existing resource-level Discovery behavior. See [Discovery](discovery-content-metadata.md) and [benchmark investigation](discovery-indexing-investigation.md).

## 7. Resource versions, file snapshots and metadata generations

```mermaid
flowchart TD
  S["Stable resource series identity"] --> V1["Published version 1 / DOI 1"]
  S --> V2["Version 2 draft"]
  V2 -->|"Predecessor"| V1
  V1 --> F1["Frozen publication manifest: exact file revisions"]
  V1 --> G1["Original published metadata generation"]
  V1 --> G2["Later permitted correction / regeneration"]
  G2 -->|"Prior generation"| G1
  V2 --> F2["Creation manifest"]
  V2 --> G3["Current working generation"]
  V2 -->|"Formal publication"| V2P["Published version 2 / DOI 2 under baseline policy"]
  V2P --> F3["New frozen publication manifest"]
  V2P --> G4["Pinned original published generation"]
```

The draft and published version 2 nodes depict a state transition of the same version, not an additional resource. Publication creates a frozen snapshot under the baseline policy; edits or regenerations do not issue DOIs. Current accessible metadata may advance without overwriting the original. A private successor cannot hide the previous discoverable version. See [resource versioning](resource-versioning.md).

## 8. Migration and rollback

```mermaid
flowchart TD
  A["Legacy DB metadata, files and version relations"] --> B["Inventory and capture source revisions"]
  B --> C["Convert to authored / trusted system JSON"]
  C --> D["Generate and validate shadow metadata"]
  D --> E{"Parity and current source revision verified?"}
  E -->|"No"| R["Flag ambiguity or retry; legacy remains authoritative"]
  R --> B
  E -->|"Yes"| F["Enable file-based reads by cohort"]
  F --> G["Verify permissions, citations, values and Discovery"]
  G --> H{"Ready to switch writes?"}
  H -->|"No"| F
  H -->|"Yes"| I["Activate single authoritative file-based write path"]
  I --> J["Legacy clients through adapters; new clients through contract"]
  I --> K["Rollback: stop new writes, reconcile, use compatible reads"]
  K --> L["Preserve all new authored revisions and publications"]
```

Do not guess ambiguous historical lineage or provenance. Rollback cannot discard accepted edits or reverse a publication. See [migration](metadata-migration.md).

## 9. Retention and dependency protection

```mermaid
flowchart TD
  A["Expired intermediate or abandoned output candidate"] --> B["Plan exact object revision and reason"]
  B --> C{"Referenced by current, published or protected manifest?"}
  C -->|"Yes or unknown"| Z["Keep object; record blocking reason"]
  C -->|"No"| D{"Hold, active worker or pending publication?"}
  D -->|"Yes or uncertain"| Z
  D -->|"No"| E{"Allowed cleanup class and grace period?"}
  E -->|"No"| Z
  E -->|"Yes"| F["Reviewable plan / dry run"]
  F --> G["Recheck references, revision and policy at execution"]
  G --> H{"Still safe and exact-generation deletion supported?"}
  H -->|"No"| Z
  H -->|"Yes"| I["Delete eligible revision; audit outcome"]
```

Published snapshots and every successful published generation are retained with dependencies. Draft resources and authored inputs are not automatically expired. Permanent purge and restore policy remain open. See [retention](metadata-retention.md).

## 10. Candidate domain module boundary

```mermaid
flowchart LR
  T["Tenant configuration and enabled modules"] --> S["Schema / policy bindings"]
  T --> G["Generic repository core"]
  S --> G
  G --> A["Identity, sharing, file inventory, metadata and basic search"]
  G --> X["Optional extractor interface (proposed)"]
  T --> X
  X --> H["Hydrology / geospatial module"]
  X --> N["Other scientific module"]
  H --> M["Versioned extracted facts"]
  N --> M
  M --> G
```

This is a candidate separation for design and packaging verification. A generic tenant is intended to operate without loading disabled scientific dependencies. The interface and worker deployment remain to be specified.

## 11. Shared resource JSON-LD cache

```mermaid
flowchart TD
  Q["Discovery query"] --> A["Atlas: live search, ranking, facets and pagination"]
  A -->|"Ordered resource IDs, revisions and match details"| D["Discovery"]
  L["Resource landing page"] --> M["Resolve current S3 manifest"]
  M --> R["Shared metadata reader"]
  D --> R
  R --> V{"Authorized and revision verified?"}
  V -->|"No"| F["Fail closed for affected data"]
  V -->|"Yes"| C{"Redis document hit?"}
  C -->|"Hit"| J["Same verified public JSON-LD"]
  C -->|"Miss / disabled"| S["Authorized S3 generation read"]
  S -->|"Populate if enabled"| K["Redis resource document cache"]
  S --> J
  J --> D
  J --> L
```

Atlas runs every search. Only the resource JSON-LD document is cached, shared by both consumers for the same authorized generation. Query-specific details stay live, and Redis is not an authority for generation selection or access. See [shared caching](caching.md).

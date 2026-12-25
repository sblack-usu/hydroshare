# Optional shared resource JSON-LD caching

Status: proposed design; Discovery and the resource landing page share the initial document cache. Redis already supports Celery. No new mandatory service is introduced.

## Current demonstration scope (December 24, 2026)

The [pilot proxy](thin-slice.md#pilot-proxy-boundary) sits in front of HydroShare’s existing production S3 proxy. It validates locally and emits pilot events only after confirmed upstream success. Direct production writes bypass these checks and events. Production-wide reconciliation is optional future work. Check current access independently of cached revisions.

For the demo, Atlas executes queries and facets; cache individual canonical resource documents, not query results. Both landing page and Discovery use the same generation-aware document representation, with current authorization checked before disclosure. Redis document caching is optional; benchmark before claiming savings.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

## Contract

Provide a small reusable Python library for Redis connections, tenant/service/version namespacing, serialization, configurable TTLs, bounded timeouts, metrics and graceful cache bypass. Services own key semantics and invalidation. Discovery and the landing-page read path use the same resource JSON-LD cache namespace and representation for the same authorized metadata generation. S3 is authoritative for metadata, Atlas for search execution, and the current authorization provider for access. The cache is disposable and never authoritative. This contract does not imply Celery works without its broker.

## Shared document cache

- Cache the complete reader-facing resource JSON document (JSON-LD for the default schema.org vocabulary) (the public-safe projection of a verified generation in the first rollout), not query results or a separate Discovery-only resource card.
- Key by tenant, resource version ID, verified metadata generation ID, effective access-policy revision, and projection/serialization version. Include any other determinant of representation identity. Never use an unversioned resource ID alone. Only share identical audience-safe documents.
- Resolve current authorization and the eligible generation independently of Redis. Never treat a cached document or an Atlas hit as access authorization. Restricted provenance, authored edits, editor-only sidecars and permission-filtered documents are outside the shared public cache; private/editor reads use existing authorized paths.
- Use a common server-side metadata reader in existing components (e.g., Discovery and the pilot S3 proxy/landing-page read path for the slice). Browser clients do not connect to Redis. No new service or replacement metadata write API is required; standard S3 reads and conditional writes remain supported.

## Discovery request path

1. Execute every search in Atlas, including filters, spatial/temporal predicates, ranking, deduplication, facets and pagination. Return ordered resource version IDs, index generation and policy identities, and query-dependent match details, scores, counts, facets and pagination. Do not transfer complete resource documents as part of the search response solely to render cards.
2. Check current eligibility through the existing authorization boundary. Fetch authorized document keys from Redis in a batch. On misses, read the corresponding verified public JSON-LD generations from S3 through the authorized read path (an exact verified replica may be evaluated as an optimization). Populate Redis and preserve Atlas result order.
3. Assemble cards using the same JSON-LD documents available to the landing page and the live query-dependent information from Atlas. Never merge match details with a different metadata generation or serve stale privileges. If index and serving revisions cannot safely be reconciled, refresh or retry, or fail closed for affected results/aggregates using the existing Discovery contract.
4. Do not cache query-to-ID lists, facets, pagination, scores or query-dependent matches in the initial design. There is no query-cache invalidation requirement.

## Landing page request path

Resolve the requested resource version and current successful generation from its authoritative manifest (or the exact allowed historical generation if explicitly requested). Authorize the read; use the identical shared document cache key and reader. Render the resource from the JSON-LD document and fetch other required inventory, status, schema or editing inputs through their established paths. A Discovery result can warm the landing-page cache and vice versa. During asynchronous indexing, the landing page may advance to a newer generation before Discovery; use the appropriate verified generation for each and do not combine revisions. Never cache the current-generation pointer as an authority or make the landing page depend on Atlas.

```mermaid
flowchart TD
  Q["Discovery query"] --> A["Atlas: live search, ranking, facets and pagination"]
  A -->|"Ordered IDs, generation / policy IDs, match details"| D["Discovery API"]
  L["Resource landing page"] --> M["Resolve current S3 manifest"]
  M --> R["Shared authorized JSON-LD reader"]
  D --> R
  R --> V{"Current access and revision verified?"}
  V -->|"Allowed"| C{"Redis document hit?"}
  V -->|"Denied or unknown"| X["No cached data returned"]
  C -->|"Miss / unavailable"| S["Authorized S3 generation read"]
  S -->|"Fill when enabled"| K["Shared Redis document cache"]
  S --> J["Verified public JSON-LD"]
  C -->|"Hit"| J
  J --> D
  J --> L
```

## Freshness and invalidation

Use immutable generation-based keys with short configurable TTLs for memory reclamation and defense in depth. A newly promoted generation selects a new key; earlier entries need not be overwritten. Access or projection changes select a new policy/projection identity and trigger targeted removal of affected entries; deletion or revocation must stop serving cached data immediately according to the authoritative access contract, even if an eviction event is delayed or lost. Validate authorization and representation/revision identity at serving time, guard against in-flight fills during revocation, and fail closed if current access cannot be verified. Do not depend on TTL to enforce permissions. Atlas remains responsible for revision-aware indexing and live result membership, counts and facets; apply the existing serving-time access safety contract to those aggregates too. A cache failure bypasses to the normal authorized read path, not to stale data.

## Deployment

Each tenant/deployment can disable caching and configure TTLs by cache type. Reuse existing Redis only after demonstrating broker isolation under load: bounded cache admission and memory headroom, no eviction of broker keys, and acceptable broker latency. Separate logical databases or prefixes do not isolate memory or eviction. Use a dedicated Redis instance if safeguards cannot be demonstrated. Bound document sizes, cache cardinality, concurrent fills and fallback S3 requests. Use bounded timeouts/retries, batching where possible, and load protection; avoid an outage-induced stampede.

## Acceptance and measurement

- Each search runs in Atlas; cached and uncached requests preserve ordering, matching details, facets and pagination.
- A Discovery document read followed by a landing-page read (and the reverse) for the same authorized generation reuses the cache entry. Verify exact representation identity, including policy and tenant.
- A promoted generation selects a new key. Test index lag, concurrent fills, metadata changes, deletion, public-to-private transitions, tenant isolation, Redis outage and broker saturation.
- A private or revoked resource cannot be exposed through cache hits, misses, result details or aggregates. Existing authorized nonpublic reads remain functional without using the shared public cache.
- Benchmark the existing full-document Atlas response versus live ID-based search plus shared document hydration, using cold/warm and mixed Discovery/landing-page workloads. Measure document hit rates by caller, cross-caller reuse, p50/p95 latency, Atlas query volume and response bytes, S3 reads/bytes, Redis memory/evictions and Celery queue latency. Do not assume lower Atlas compute simply because fewer document bytes are returned. Establish targets and capacity evidence before enabling; start disabled or behind a feature flag.

Future candidates: schema registry and HS Extract. Permission-decision caching or caching nonpublic documents requires separate access and revocation design.

Related: [architecture](architecture.md), [roadmap](roadmap.md), [Discovery](discovery-content-metadata.md), [landing page](resource-landing-page.md), [generations](metadata-generations.md), [access policy](metadata-access-policy.md). Implementation effort, default TTLs and exact component placement remain open pending baseline and isolation tests.

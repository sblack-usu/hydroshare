# Optional shared caching

Status: proposed design; Discovery is the initial implementation. Redis already supports Celery. No new mandatory service is introduced.

## Contract

Provide a small reusable Python library for Redis connections, tenant/service/version namespacing, serialization, configurable TTLs, bounded timeouts, metrics and graceful cache bypass. Services own key semantics and invalidation. Cache failures must not change authorization or correctness; S3 and Atlas remain authoritative for their respective data, and the current authorization provider remains authoritative for access. This contract does not imply Celery works without its broker.

## Discovery pilot

Cache only anonymous public-search query results: ordered resource IDs, pagination metadata and facets, not full resource documents. Normalize all result-affecting query parameters, including spatial filters, sort, page, tenant and index revision. Batch hydrate current public projections from Atlas, preserving order. Recheck current eligibility at the authorization boundary; if any ID is missing or no longer eligible, discard the cached result and rerun the query. Counts and facets must not expose newly restricted resources: bypass cached results unless current visibility revision is verified. If authorization cannot be established, fail closed. Do not cache permission-filtered or personalized results initially.

```mermaid
flowchart LR
 Q[Public Discovery query] --> R{Valid cached IDs and facets?}
 R -->|Miss| A[Atlas search]
 A --> C[Cache IDs and facets]
 R -->|Hit| H[Batch hydrate current Atlas documents]
 C --> H
 H --> V{Current visibility verified?}
 V -->|Yes| O[Ordered public response]
 V -->|Stale| A
 V -->|Unknown| F[Fail closed]
```

## Freshness

Use short configurable TTLs plus revisioned keys or explicit invalidation after successful index updates. Membership, ranking and facet changes can invalidate query results even when documents are hydrated live. Visibility changes require an authoritative revision or equivalent safe invalidation barrier, not TTL alone; if that cannot be implemented, bypass query caching. Guard against races between cache fills and revision changes. Bound cache size, key cardinality and concurrent fills. Document caching is deferred until measurements justify it.

## Deployment

Each tenant/deployment can disable caching and configure TTLs by cache type. Reuse existing Redis only after demonstrating broker isolation under load: bounded cache admission and memory headroom, no eviction of broker keys, and acceptable broker latency. Separate logical databases or prefixes do not isolate memory or eviction. Use a separate Redis instance if safeguards cannot be demonstrated. Cache outages bypass to source with bounded retries and load protection.

## Acceptance and measurement

Compare cached and uncached results, ordering, facets and pagination; test index updates, public-to-private transitions, tenant isolation, concurrent fills, Redis outage and broker saturation. Measure hit rate, p50/p95 latency, Atlas query volume, Redis memory, evictions and Celery queue latency. Establish baseline and target thresholds before rollout. Start disabled or behind a feature flag; expand only on measured benefit.

Future candidates: immutable metadata generations keyed by generation ID, schema registry and HS Extract. Permission decision caching requires a separate revocation design. No additional microservice is proposed.

Related: [architecture](architecture.md), [roadmap](roadmap.md), [Discovery](discovery-content-metadata.md), [access policy](metadata-access-policy.md). Implementation effort and TTL defaults remain unestimated pending baseline and isolation tests.

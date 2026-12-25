# Discovery: scientific content-type and file metadata

Both [thin-slice demos](thin-slice.md#reference-dataset-demo) use a pilot-only MongoDB Atlas collection and search index. Index only pilot-processed resources from the same canonical merged JSON-LD served to Vue. HydroShare governs current access. The second demo registers existing S3 objects by reference through a read-only connection, without bucket-zone integration or source mutation.
Status: Proposed design, 2026-12-13
Companion: [HS Extract](hs-extract.md), [Landing page](resource-landing-page.md).

## Current demonstration scope (December 24, 2026)

Pilot Discovery uses its own index and merged generations, independent of production descriptive metadata. The [pilot proxy](thin-slice.md#pilot-proxy-boundary) sits in front of HydroShare’s existing production S3 proxy. It validates locally and emits pilot events only after confirmed upstream success. Direct production writes bypass these checks and events. Production-wide reconciliation is optional future work. Always recheck current HydroShare visibility even when the index is stale.

For the demo, generic fields and domain-specific fields, labels, filters and facets are registered through version-controlled schema/package configuration. Atlas remains required; scientific fields are enabled only with the relevant package. Queries/facets execute in Atlas; individual resource documents may be cached. No legacy aggregation queries.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

Demonstrate basic configurable search in the general profile and package-defined spatial, temporal and scientific fields/filters/facets in the hydrology profile without core changes. No third package or formal indexing/search performance targets are required for demo acceptance; production-scale benchmarking and backend sizing remain follow-up. Correct query semantics and access control remain required.

## 1. Objective
Extend HydroShare Discovery using its MongoDB Atlas search infrastructure so researchers can find resources by scientific content and ordinary file metadata, without changing the primary result entity from resource to file or content type.

## 2. Scientific metadata requirements
D1. Search successfully published content-type metadata alongside existing resource metadata in keyword search. Include supported scientific fields such as variable names, descriptions, units, spatial and temporal coverage where available.
D2. Provide explicit filters for content type, variables, spatial and temporal coverage. All content-type filters in one query must match the same content-type instance. For example, precipitation, Utah and 2020 must match one content type, not three unrelated datasets. Resource-level filters continue to apply to the parent resource.
D3. Return resource cards, deduplicated by resource identifier, with a concise explanation of matching content types and relevant matched values. Allow expansion for more detail and link directly to the content type on the resource landing page. Do not present unrelated content types as matches. Keep resource counts distinct from matched content-type counts if both are shown.

## 3. File metadata requirements
D4. Independently index ordinary file inventory metadata even for unsupported scientific formats. Support file name, extension, size and media type/format when known. Provide keyword matching for names and explicit filters for all four fields, including size ranges. Distinguish extension from scientific content type (a .nc file need not have a successfully extracted NetCDF type). Unknown media type must not be invented.
D5. Required query semantics: multiple file-level filters match one file; when file and scientific filters are combined, require a matching member file of the matching content type, unless a separate resource-wide file search is explicitly offered. The combined predicates must match an associated file and content type, not unrelated members of the same resource. Show matching file names and relevant attributes in results. Use full relative paths to distinguish identical basenames.

## 4. Synchronization and access
D6. Index content-type metadata only after HS Extract successfully publishes a coherent revision. Newly processing content types do not appear and need no processing indicator. Existing successful revisions may remain until superseded; do not index failed or partial output. File inventory is independent of scientific extraction success.
D7. Update Discovery on successful publication events; remove deleted content types/files and replace stale metadata. Use revision-aware idempotent indexing, retry failures and reconcile missed events. Do not let delayed events resurrect deleted content. Resource access changes must invalidate search visibility independently of extraction success.
D8. New scientific/file indexing is public-resource only, as agreed. Preserve existing resource-level Discovery behavior and do not expose private content via hits, snippets, counts, facets, maps or caches. Enforce current public status at serving time or equivalent fail-closed mechanism; do not rely solely on asynchronous removal. Never index editor-only provenance or error details.

## 5. Proposed technical approach
Evaluate Atlas embedded documents for content types and files, using same-element matching for nested predicates; verify support for spatial operators, facets and scoring in the actual Atlas index configuration. Alternatively use separate child documents/collections and aggregate by resource, preserving same-child matching, correct pagination and resource counts. Large file inventories may exceed MongoDB document or Atlas index limits; benchmark before choosing. Store stable resource/content identifiers, paths, normalized searchable values, geometries/time intervals and published revision. Preserve existing resource search ranking and filters; tune weighting of scientific keyword matches. Normalize extensions case-insensitively and retain original filenames; represent size in bytes. Use authoritative file format metadata when available. Exact normalization of compound extensions and MIME fallback is open.
Use an event consumer to read and validate the publication manifest and update index state. Reconcile current revisions periodically or on demand. Do not require full data-file downloads for file inventory indexing.

## 6. Acceptance criteria
- A CSV temperature file and unrelated NetCDF precipitation file do not satisfy a combined CSV/precipitation query.
- Resource with separate precipitation, Utah and 2020 content types does not match the combined scientific query; one content type satisfying all three does.
- Keyword search finds a resource through extracted variable metadata and explains the match.
- Results are resource cards with expandable matching content details and working deep links.
- Name, extension, size and format filters find ordinary files even when scientific extraction is unsupported.
- A .nc extension match is distinct from a NetCDF content-type match.
- Pending new content types do not appear; successful revisions become searchable and deletions disappear.
- Duplicate or delayed publication events cannot permanently regress the index.
- Nonpublic content is absent from results, counts, facets, snippets and caches.
- Existing resource search behavior, pagination and resource counts remain correct.

## 7. Open decisions and verification
Confirm exact scientific filter fields and units, spatial intersection behavior, temporal interval boundaries, ranking and facet UX. Verify Atlas capabilities and scalability on representative resources; choose index layout after tests. Track the separate Discovery indexing investigation before selecting an architecture. Define event contract and latency targets, migration/backfill strategy, and access-revocation tests. No implementation or deployment is implied by this draft.

## 8. Batching and schema evolution (agreed)
Consume one logical update per successful resource-level HS Extract publication, not per incoming file event. Delivery may be duplicated; use idempotent revision-aware indexing and reconciliation to recover interrupted or missed updates. Preserve independent file inventory and access-revocation behavior.
Normalize supported schema versions into a common searchable representation, including mixed-version content types within a single resource. Use explicit version-specific mappings; do not invent values for absent or incompatible fields. Retain last valid searchable output until a successful replacement is available. Background migrations are administrator-initiated and rate-limited; index successful replacements incrementally.
For published resources, index only the latest successful generation even though historical generations remain accessible via S3. Do not index historical duplicates or restricted provenance. Test mixed-version matching, migration updates, duplicate events and published-generation replacement without duplicate resource hits.


## 9. Index lifecycle and recovery (agreed)
Use the last successful current generation for each eligible resource version. Apply the [series visibility rule](resource-versioning.md) before matching queries. The index update identity combines resource/version, metadata generation ID, and effective access-policy revision (including sharing/publication changes). Recheck both current generation and effective permissions before committing an index replacement. Duplicate tasks converge; late tasks cannot restore superseded or revoked results. Access changes schedule an independent reindex or removal, even without any metadata edit.

Maintain a minimal protected indexing status record per resource/version with desired generation and access-policy revision, last successfully indexed identity, last success/attempt times, status and safe error details. Use it for bounded retries and reconciliation against authoritative manifests and access state; it is not a source of resource access decisions. Keep the last successful result available only while still authorized and eligible. Check current access at serving time, including facets, counts, maps, snippets and caches; if the design cannot establish freshness for an aggregate, fail closed for that aggregate rather than leak content. Remove or rebuild affected entries when privileges change.

Acceptance: duplicate indexing of the same generation/policy identity has one logical effect; reindex after policy-only changes; a delayed public event cannot revive a now-private resource; failed indexing preserves the last eligible result; reconciliation repairs missed generation and permission updates; operator retry can target indexing independently of extraction. See [processing and recovery](metadata-processing.md).

## 10. Shared resource document cache (candidate read path)

The shared-cache proposal keeps queries, ranking, facets, pagination and match computation in Atlas, but returns ordered resource version IDs, indexed generation and policy references, and query-specific match details rather than complete resource JSON-LD solely to render cards. It hydrates authorized results via the same optional Redis resource JSON-LD cache used by the landing page, preserving order, with exact verified S3 generation reads on misses. The initial shared cache is public-safe only. Do not cache query-to-ID lists, facets, pagination or personalized results. Preserve serving-time access checks, aggregate safety and coherent revisions even during index lag or cache failure. Benchmark this whole path against full-document Atlas responses before choosing a read path, including whether ID-based hydration is worthwhile without Redis. See [shared caching](caching.md).

## Pilot query and removal checks

Provision pilot-specific Atlas credentials scoped to the separate collection. Upsert projections from promoted JSON-LD only. Keep the generation and registration revision with the HydroShare ID. Do not crawl production Discovery or import legacy metadata. Resolve current access and active generation before returning any candidate. Restrict Atlas query and facet computation to eligible ID/revision pairs and recheck before delivery. Suppress or recompute aggregates when access changes. Never return raw stale totals, snippets or protected source references.

Tombstone a removed registration before asynchronous cleanup. Reject delayed jobs for retired registrations, purge their pilot documents and links, and verify both text and spatial queries yield no match. Test independent source denial and HydroShare revocation during index lag.

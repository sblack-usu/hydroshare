# Discovery indexing investigation
Status: Open technical task; architecture not selected.

## Current demonstration scope (December 24, 2026)

Benchmark the fresh file-based document model, including overlapping groups and configured fields. Legacy sampling is useful evidence but not a prerequisite for the demo. Atlas remains the search engine; physical index layout remains open.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

## Sampling
Build a read-only Django management command to sample representative resources and the largest file/content inventories. Generate actual candidate BSON documents; report file/content counts, median/p95/p99/max sizes and counts above 8 and 16 MiB. Do not modify production data or indexes.

## Candidates
- Embedded resource documents with searchable content and file arrays.
- Separate resource/content/file documents in one collection, including denormalized parent fields where needed.
- Separate collections with $lookup/$search and $unionWith where appropriate.
- Hybrid overflow if needed.

## Benchmark
Build experimental Atlas indexes; test representative sizes and growth scenarios (e.g. 1M/10M/50M searchable objects if feasible). Record actual cluster tier, index size/object counts, memory, cost, indexing/update throughput, p50/p95/p99 latency and concurrency. Verify current Atlas limits and operator support, including embedded spatial queries and search inside joins. Compare selective and broad keywords, resource + scientific predicates, spatial/temporal filters, ordinary files and combined file/content predicates requiring associated membership. Ensure scientific predicates match the same content type and file predicates the same file.

## Correctness and risks
Explicitly test grouping and ranking by resource, accurate unique-resource pagination, counts and facets, matched-child summaries and deep links, and public-only visibility. Compare query plans and broad-query fanout; do not silently truncate. Evaluate update amplification, join costs and index growth.

## Deliverable
Document measured results, limitations and recommended architecture; agree latency/cost targets before selecting a design. Production statistics and performance are not yet measured. See [Discovery requirements](discovery-content-metadata.md).

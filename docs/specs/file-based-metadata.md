# HydroShare file-based metadata implementation plan

Proposed design · 2026-12-20 · [Architecture checkpoint #6650](https://github.com/hydroshare/hydroshare/issues/6650)

## Scope and sequence

Read with the existing [resource landing page](resource-landing-page.md), [HS Extract](hs-extract.md) and [Discovery](discovery-content-metadata.md) designs. These proposals define implementation and acceptance criteria. They do not change production behavior.

| Work item | Benefit | First-pass engineer-days |
| --- | --- | ---: |
| [Schema registry](schema-registry.md) | Evolve forms and audience views independently | 5–9 |
| [Access policy](metadata-access-policy.md) | Enforce the same rules across write paths | 7–12 |
| [Generation and provenance](metadata-generations.md) | Explain and reproduce merged values | 9–14 |
| [Processing](metadata-processing.md) | Recover missed updates and prevent stale results | 6–10 |
| [Versioning and publication](resource-versioning.md) | Keep citations and discoverability stable during edits | 12–21 |
| [Migration](metadata-migration.md) | Verify legacy chains and switch incrementally | 7–13 |
| [OpenAPI and clients](openapi-clients.md) | Reduce client maintenance and preserve existing workflows | 12–22 |
| **Total** | **Seven proposed work items** | **58–101** |

These are planning ranges, including focused tests and documentation, not measured delivery rates. They assume existing Django authorization, S3 proxy, Celery, extraction and search foundations. They expand the earlier lifecycle-only estimate and overlap it. Do not add the two. Excludes bulk migration execution, storage deduplication, new domain extractors, landing-page redesign, Atlas benchmarking, permanent purge and external governance review. Re-estimate after proxy capability tests, a representative migration sample and a generated-client pilot.

## Shared terminology and dependencies

A series groups resource versions. Each version can have many metadata generations. A generation pins input revisions and schema and policy versions. A file manifest freezes a version's inventory. A generation manifest describes one metadata result. The stable current pointer selects the last verified result. Publishing a resource freezes its original snapshot. Promoting a metadata generation does not publish a resource or mint a DOI.

Start with the schema and policy contracts. Deliver one complete path from a conditional metadata edit through provenance, processing and an authorized Discovery update. Verify proxy conditional writes, exact object generation reads, retention protection and browser ETag access early. Implement version creation and publication against these contracts. Run shadow migration before switching writes. Design the public API in parallel and use the same acceptance fixtures for both client languages.

## Retention boundary awaiting team policy

Track dependencies from each published snapshot and successful published generation to exact retained inputs, referenced schemas, policy revisions and outputs. Refuse cleanup that would break an unresolved dependency. Retention does not grant read access. Record deletion requests, actor, policy revision, decision and outcome. If restoration is permitted, append a restoration event. Test that removing a source cannot silently break an existing publication.

Keep the full deletion specification open for group review. No purge schedule, hard-delete authority, privacy exception or restoration window is approved here. The initial release keeps the current physical copy behavior. Stable file IDs, shared object storage and a historical generation browser are deferred.

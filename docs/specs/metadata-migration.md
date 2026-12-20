# Migration and coexistence

## Objective

Introduce [series IDs and manifests](resource-versioning.md) alongside existing HydroShare resources. Preserve resource IDs, URLs, citations, access assignments and supported client contracts. No destructive rewrite or storage deduplication in phase one.

## Backfill procedure

1. Inventory resource IDs, legacy isVersionOf and isReplacedBy citations, publication flags, permissions, discoverability, DOI targets and file inventories. Capture source revisions. Start with a read-only report.
2. Resolve only recognized, unambiguous HydroShare identifiers. Verify resource existence and reciprocal links. Detect cycles, forks, missing neighbors, conflicting citations and multiple draft candidates. Quarantine the affected component for review and leave it on legacy reads. Do not use title similarity or dates to guess lineage.
3. Assign a durable mapping from verified legacy IDs to series and version records. Write supplemental manifests for verifiable file generations. Mark historical gaps explicitly. Present-day inventory cannot establish publication-time bytes. Never fabricate historical provenance.
4. Checkpoint by cohort and source revision. Re-running a completed batch reuses IDs and manifests. If source state changed, reload and revalidate before advancing. Restrict review reports to authorized operators.

## Rollout and rollback

Sample singletons, long chains, published resources, private successors, collections, shared resources and malformed chains. Shadow-read both models. Compare order, effective permissions, visibility and citation targets for anonymous, viewer, editor and owner access. Record expected changes such as preserving a discoverable predecessor separately. Any unexplained mismatch blocks that cohort.

Enable reads and then writes by feature flag. Keep [legacy adapters](openapi-clients.md) usable for resources created after cutover. Before enabling writes demonstrate that the fallback can still resolve those resources. On rollback disable new writes, drain or reconcile pending operations, preserve supplemental records and use compatible reads. Never reverse a publication or delete backfilled objects to roll back.

## Evidence required before expansion

- A second run produces no duplicate IDs or links. An interrupted batch resumes from its checkpoint.
- Every sampled version has a parity report or a review reason. A malformed chain cannot silently become a singleton.
- Revoke access during migration and verify both paths deny subsequent unauthorized reads. Private successor details remain hidden.
- Demonstrate rollback after a new draft and after a publication. Verify old client reads, DOI targets and version-specific access in both cases.

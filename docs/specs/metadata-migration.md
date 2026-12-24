# Migration and coexistence

## Current demonstration scope (December 24, 2026)

This entire specification is a future production adoption track, not a prerequisite for the fresh demonstration. New demo resources use file-based metadata exclusively; no legacy aggregation models or dual-write path. Preserve migration requirements for subsequent adoption.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

## Objective

Introduce [series IDs and manifests](resource-versioning.md) alongside existing HydroShare resources. Preserve resource IDs, URLs, citations, access assignments and supported client contracts. Migrate DB-managed resource and content-type metadata to the authored and system JSON representation in the same incremental rollout. No destructive rewrite or storage deduplication in phase one.

## Backfill procedure

1. Inventory resource IDs, legacy isVersionOf and isReplacedBy citations, publication flags, permissions, discoverability, DOI targets and file inventories. Capture source revisions. Start with a read-only report.
2. Resolve only recognized, unambiguous HydroShare identifiers. Verify resource existence and reciprocal links. Detect cycles, forks, missing neighbors, conflicting citations and multiple draft candidates. Quarantine the affected component for review and leave it on legacy reads. Do not use title similarity or dates to guess lineage.
3. Assign a durable mapping from verified legacy IDs to series and version records. Write supplemental manifests for verifiable file generations. Mark historical gaps explicitly. Present-day inventory cannot establish publication-time bytes. Never fabricate historical provenance.
4. Checkpoint by cohort and source revision. Re-running a completed batch reuses IDs and manifests. If source state changed, reload and revalidate before advancing. Restrict review reports to authorized operators.

## File-based metadata conversion

For each resource, export existing user-entered values and manual content-type definitions into schema-versioned user JSON, and write trusted system data through the system workflow. Preserve known provenance; mark unknown legacy origins as unknown. Do not assume every existing effective value was user-authored when its origin is uncertain. Preserve ambiguous values and relationships for review so the new representation does not silently lose them. Reconcile file inventory against storage, preserving full relative paths and existing memberships. Use [schema registry](schema-registry.md) mappings and [generation processing](metadata-processing.md) to validate and produce the first coherent result. Keep the original database records available during rollout.

Prepare side-by-side comparisons of effective values, content types, permissions, publication and discovery output. For legacy publications, retain what is actually known about the original snapshot; a new generation cannot recreate missing historical bytes or provenance. Apply conditional writes and a resource migration checkpoint tied to the captured source revision. Any concurrent legacy edit or file-based edit must invalidate a stale conversion rather than be overwritten. Switch the resource's authoritative write path only after matching source revision, validation and parity checks. After cutover, legacy adapters read and write through the applicable new contract, preserving their stricter permissions and existing request/response semantics. Rollback must not revert authored edits made after cutover.

## Rollout and rollback

Sample singletons, long chains, published resources, private successors, collections, shared resources and malformed chains. Shadow-read both models. Compare order, effective permissions, visibility and citation targets for anonymous, viewer, editor and owner access. Record expected changes such as preserving a discoverable predecessor separately. Any unexplained mismatch blocks that cohort.

Enable reads and then writes by feature flag. Keep [legacy adapters](openapi-clients.md) usable for resources created after cutover. Before enabling writes demonstrate that the fallback can still resolve those resources. On rollback disable new writes, drain or reconcile pending operations, preserve supplemental records and use compatible reads. Never reverse a publication or delete backfilled objects to roll back.

## Evidence required before expansion

- A second run produces no duplicate IDs or links, does not regenerate unchanged metadata unnecessarily, and does not overwrite newer authored inputs. An interrupted batch resumes from its checkpoint.
- Every sampled version has a parity report or a review reason. A malformed chain cannot silently become a singleton.
- Revoke access during migration and verify both paths deny subsequent unauthorized reads. Private successor details remain hidden.
- Demonstrate rollback after a new draft and after a publication. Verify old client reads, DOI targets and version-specific access in both cases.

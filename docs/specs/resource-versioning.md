# Resource series, file manifests and publication

## Current demonstration scope (December 24, 2026)

Demo requires publication validation against configured schema, configurable publisher identity and immutable metadata snapshot with protected dependencies. Full resource series/versioning and legacy migration are later tracks; do not require legacy scientific metadata models. Preserve current access semantics.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.


## Current demonstration scope (December 24, 2026)

Full resource series, draft chains and merge/version workflows are future scope. Demo retains stable identity, metadata revisions, configurable publication validation/publisher, immutable publication snapshot and existing publication guarantees. Copy creates independent resource with lineage and regenerates derived/system metadata.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

## Model and boundaries

Django owns series membership, immediate predecessor, resource identifiers, publication state, permissions and policy references. Enforce at most one mutable draft per series, including concurrent creation. Each published version has its own stable landing page and citation. Metadata generations can advance independently. Store immutable manifests and snapshots in S3.

Copy and merge create independent series and histories with structured links to each contributing resource version and, when known, input path and revision. A new version stays in its series and names its predecessor. Preserve citation text for display. Resolve identity using IDs. Never infer source access from permission to read a derivative.

## Version creation and publication

1. Check source access and operation rights, reserve the draft atomically and capture the exact source inventory. Use the existing copy flow initially. Write a creation manifest for the resulting draft, preserving the source references. Retry against the same reservation. Hide partial copies and release failed reservations safely.
2. Each entry records logical path, storage location, immutable object generation, byte size, checksum algorithm and digest. Path is the initial file identity. A rename changes the path. Stable file IDs and physical reuse of unchanged objects are later work. Ordinary draft edits need no new full inventory.
3. At publication, fence writes to the selected draft revision, verify the current inventory and successful metadata generation, and pin exact data, authored inputs, schema, extractor, policy and generation references. Reject any concurrent change. Protect dependencies and verify retrieval before exposing the publication. Confirm proxy support for generation-specific reads and retention in a storage integration test. Block publication if protection cannot be established.
4. Record publication intent durably and reuse its identity for retries, including DOI registration. Reconcile uncertain registration outcomes before retrying. Expose a published version only after all required steps succeed. Recovery must complete or flag partial operations without duplicate DOIs or broken citations.

## Visibility and citation

[Discover](discovery-content-metadata.md) returns one result per series, using the latest discoverable version. Select the eligible version before matching search fields. A private draft cannot hide its predecessor or leak through search, facets or series history. Recompute on visibility changes. Direct links retain version identity and enforce that version's permissions.

Separate DOI issuance from saves, extraction and version creation. Start with HydroShare's existing formal publication behavior: request a new DOI for each formally published resource version under the baseline policy. A metadata save or derived regeneration is not a publication. Record the tenant policy version and DOI target at publication. Support later policy changes without redirecting previous citations. The series page lists permitted versions. It is distinct from an individual version citation.

The original snapshot stays frozen. [Permitted corrections](metadata-access-policy.md) append revisions and update the current view. Reprocessing never edits the original authored input. Preserve every successful published generation and its dependencies under the [retention specification](metadata-retention.md).

## Acceptance

- Two simultaneous version requests yield one draft. Editing it leaves the creation manifest unchanged. Publishing freezes the updated inventory.
- A private successor leaves the prior discoverable result visible. Making the successor discoverable replaces that result once. Historical URLs still resolve.
- Copy and multi-source merge create independent histories. A version preserves its series. A metadata-only update never triggers automatic DOI issuance.
- Simulate interrupted copy, generation mismatch, missing retention protection and a DOI response timeout. No partial version becomes public. Recovery creates at most one registration.

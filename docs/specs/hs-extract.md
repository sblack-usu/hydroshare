# HS Extract and content-type metadata
Status: Proposed design, 2026-12-13
Companion: [Landing page](resource-landing-page.md), [Discovery](discovery-content-metadata.md).

## 1. Scope
Generate validated file-based metadata for resources and scientific content types from S3 data and authored JSON. Support standard S3 clients, parallel extraction, recovery and consistent publication. No distributed lock service is required.

## 2. Ownership and schemas
Retain .hsmetadata/user_metadata.json for resource user input, .hsmetadata/system_metadata.json for protected state, and .hsjsonld/ for generated output. Store separate user, extracted, system and merged metadata at content-type level as well. Manual definitions are user-owned; generated inventory, provenance, status and collection membership are protected. Exact new sidecar names and encoding are to be finalized against existing conventions.
Version each metadata document's schema; use shared generated schemas for validation and editing. Support older versions where possible or flag them for migration; automatic schema upgrades are not required in v1.
For editable fields, user values override extracted/system defaults; protected identifiers, access state, inventories and relationships remain authoritative system values. Define merge behavior for nested fields and arrays in schemas; distinguish absent values from explicit values. Record field-level provenance (user, extracted, system); restrict provenance access to editors. Reversion removes the user override rather than copying an extracted value into user JSON.

## 3. Content-type lifecycle
Detect supported scientific formats and allow manual JSON definitions of content types with explicit membership. Permit overlapping membership. Use full resource-relative paths as file identity; replacing bytes at the same path preserves identity. ETags identify source revisions, not logical identity. Content-type identifiers must be unambiguous and stable for unchanged definitions. Define collision-safe encoding and automatic/manual identity rules before implementation.
On missing required members, mark manual definitions incomplete rather than deleting them or silently substituting files. Removing a content type must never delete data. Persist manual intent and user metadata independently of generated output; define suppression of auto-detected types so deliberate removal is not immediately undone.
Generate separate hasPart listings and file manifests; include type discriminator, stable identifier, detail reference and member paths in content summaries. Collections use protected structured member summaries, not citation parsing, and omit file inventory. Deduplicate by identifier, not file membership. Refresh collections when member metadata or access changes; do not leak restricted member information.

## 4. Standard S3 events
Respond to creates, replacements, copies, deletes and authored metadata changes, regardless of client. Do not rely on Django rename signals or custom endpoints. S3 moves generally consist of copy plus delete. When trustworthy copy-source information is available, copy associated user metadata to the destination without overwriting independently authored destination values; regenerate derived output. A new path is a new file identity. Never infer manual content-type membership changes from copy/delete sequences. Preserve orphaned authored metadata for recovery; clean generated orphaned output. Handle folder operations as sets of object events. Verify copy-source availability for multipart copies and external clients; do not guess intent when unavailable.
Ignore extractor-generated events that would cause processing loops. Treat duplicate, delayed and out-of-order events as normal; reconcile against current S3 state. Validate direct S3 user JSON asynchronously; on invalid input retain last valid published output and report safe errors.

## 5. Concurrency and extraction reuse
Process independent files in parallel. Capture source ETags and extraction configuration/version before extraction; reuse cached extraction when unchanged, including user-only metadata edits. Recheck inputs before publishing. Use conditional writes on destination objects: If-Match for updates and If-None-Match: * for creation. On precondition failure, reread and recompute against current state; never retry stale payload blindly. Protect shared resource manifests and user-edit conflicts similarly. ETags are optimistic concurrency tokens, not locks or guaranteed content hashes. Source checks and destination writes are not a multi-object transaction; reconciliation must repair races and prevent stale results from remaining authoritative.

For the GCS-backed S3 proxy, translate If-None-Match: * into x-goog-if-generation-match: 0. For If-Match, HEAD the object, compare its ETag, then condition the write on the returned generation; reject mismatches or concurrent replacement with HTTP 412. Verify actual backend behavior for all supported conditional operations; emit mutation events only after success. Test conditional creation, stale ETags and concurrent writers. No Redis or distributed lock is required.

## 6. Publication and status
Processing status acts as publication manifest. Record processing state, source revision/ETags, schema and extractor versions, successful generation identifier, output keys and ETags, and safe error summaries. Publish success only after all related outputs are validated and written. Preserve the last successful manifest while processing/failure occurs. Required implementation: unique immutable generation-specific output directories under .hsjsonld and a conditionally updated stable manifest pointer, so old valid output remains readable even during new writes. Exact key layout is open. Retain superseded generations for a configurable service-level period (default 24 hours), measured from supersession, not creation. Never delete the current published generation or authored metadata. Clean abandoned generations only after confirming they cannot be published by an active worker; coordinate cleanup with publication and allow readers to retry from the current manifest. Readers verify the manifest and referenced ETags, never mix revisions. Concurrent publishers must recheck source state and conditionally advance the manifest; schedule reconciliation if inputs change during publication. Emit a discovery update only after successful publication. Keep internal diagnostics out of researcher-facing status; restrict sensitive status/provenance to editors.

## 7. Recovery and copying
Provide idempotent resource-level rebuild from current S3 contents without modifying user-authored metadata. Reuse .hsrefresh if suitable; verify full scan and orphan cleanup. Reconciliation covers missed events, incomplete publication, deletes and stale state. Copying an entire resource preserves authored metadata and manual definitions, rewrites resource-relative references as needed, and regenerates protected metadata and provenance for the destination identity. Reuse extracted facts only when safe. Incremental migration preserves existing authored values and known provenance; do not fabricate unknown provenance or overwrite newer edits.

## 8. Authorization
Enforce resource permissions and publication immutability in the S3 authorization layer. Editors can write user JSON and manual definitions through standard S3; cannot write generated output, protected system fields, status or provenance. Enforce editor-only reads of provenance even for public resources. Validate protected fields independently of client behavior.

## 9. Acceptance tests
- Duplicate and reordered events converge; simultaneous replacement cannot leave stale metadata authoritative.
- Parallel workers on different files do not lose shared listing entries.
- User-only edits reuse unchanged extraction; changed data/configuration triggers extraction.
- Standard S3 copy/delete works without custom endpoint; manual references remain unchanged and missing members are flagged.
- Removing a definition never deletes files; overlapping memberships survive.
- Invalid JSON and interrupted publication retain a readable last successful generation.
- Rebuild repairs missed events and orphaned generated files without touching authored JSON.
- Copy and migration preserve authored values and destination identity.
- Direct S3 authorization and conditional-write tests cover all supported backends.

## 10. Open implementation verification
Earlier review suggested proxy header forwarding, Celery retries and .hsrefresh exist; verify on target branch and deployed GCS-backed S3 proxy. Test actual conditional create/update semantics, multipart ETags, browser headers, copy-source propagation, event delivery and recovery. Finalize schema paths, merge granularity, auto-type suppression, reconciliation scheduling. These are implementation questions, not confirmed deployed capabilities.

# File-based resource landing page

Both [thin-slice demos](thin-slice.md#reference-dataset-demo) use a pilot-only MongoDB Atlas collection and search index. Index only pilot-processed resources from the same canonical merged JSON-LD served to Vue. HydroShare governs current access. The second demo registers existing S3 objects by reference through a read-only connection, without bucket-zone integration or source mutation.

Status: Proposed design, 2026-12-13
Companion: [HS Extract](hs-extract.md), [Discovery](discovery-content-metadata.md).

## Current demonstration scope (December 24, 2026)

Use [Mauriel’s Vue frontend](https://github.com/hydroshare/hydroshare/tree/6016-dedicated-landing-page) as the required starting point for both profiles on the same core. Reproduce its standalone build early, including the local cznet-vue-core dependency. Reuse S3 I/O, JSON Forms and previews where applicable. Save through the [pilot S3 proxy](metadata-access-policy.md#write-path-and-audit) and retain pending edits on validation or concurrency errors. Verify interoperability with an ordinary S3 CLI using the [client checks](thin-slice.md#client-acceptance-checks). No replacement UI or Django landing page. Separate HydroShare/schema.org assumptions into configured schemas and domain components. The thin slice includes GeoTIFF only. The broader hydrology package supplies GeoTIFF/shapefile maps, CSV plots and NetCDF previews. No legacy aggregation endpoints.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

The [pilot proxy](thin-slice.md#pilot-proxy-boundary) sits in front of HydroShare’s existing production S3 proxy. It validates locally and emits pilot events only after confirmed upstream success. Direct production writes bypass these checks and events. Production-wide reconciliation is optional future work. Validate delegated credentials, CORS and ETag behavior across both hops. Compare the pilot and production UIs when publishing or changing access. Flag stale views and recheck current lifecycle state before saving.

File changes may precede refreshed extracted metadata by a short asynchronous processing interval. Render the last eligible coherent generation until a replacement is ready, without implying stale extracted values describe current files; current authorization applies independently. No fixed extraction latency target is established.

## 1. Goals
Render and edit resource and content-type metadata from S3-backed JSON using shared versioned schemas. Preserve existing resource URLs, access rules, publication immutability and functionality. Do not require Django file-management endpoints for ordinary S3 file operations.

## 2. Reading and presentation
Use .hsjsonld/dataset_metadata.json as the logical root, resolving the published revision through the processing manifest defined by HS Extract. Select a resource view through the configured schema/package registry; additionalType is the default schema.org adapter convention, not a core requirement. Resolve recognized hasPart and associatedMedia sidecars into validated view models. Accept legacy inline arrays and legacy manifest names during migration. Never send credentials to external URLs; restrict authenticated reads to the configured origin, resource prefix and recognized metadata objects. External relations are links, not crawled metadata.
Render title, description, creators, dates, citation, coverage, keywords, funding, relations, status, README, file inventory and size as applicable. Use schema annotations for labels and help; Vue owns layout. Handle missing or malformed optional metadata without losing usable sections. Cache requests per page load and cancel obsolete requests on navigation.

## 3. Editing
Authorized editors use schema-driven forms at resource and content-type levels. Save only user-authored fields to user JSON, not merged output. Display protected fields read-only. Show effective values and field-level user/extracted/system provenance to editors only. Reverting an override removes the user value and reveals the current underlying value. Validate before saving. The storage proxy enforces current authorization, [field-level policy and schema validation](metadata-access-policy.md) before accepting user JSON; HS Extract independently validates inputs when processing.
Both proxies together must enforce conditional writes on every supported backend, including GCS generation preconditions as specified in HS Extract. Read user JSON and its ETag together. Update with If-Match; create with If-None-Match: *. On conflict preserve unsaved changes, reload current values and let the editor resolve differences; never silently overwrite. Do not report a save as successful until storage accepts it.

## 4. Content types
Provide both a content-type list and file-browser entry points. Show type, name, relevant scientific metadata, constituent files, and links to details; support stable deep links based on the content-type identifier. A file may belong to multiple content types. Editors can create manual definitions, edit metadata and membership, and remove definitions without deleting any data files. Automatically detected types and manual definitions are distinguishable. Show incomplete definitions and missing members; do not silently change manual membership after file copies/deletions. File identity is the full resource-relative path, not basename or ETag. Replacement at the same path retains identity.
Provide ordinary S3 file access for authorized users; metadata editing must not require custom file move endpoints.

## 5. Collections
CollectionResource displays a member list rather than a normal file browser. Resolve hasPart into self-contained member summaries (identifier, title, type, permitted creator/owner and status, landing-page URL). No per-member fetch on initial render. Nested collections link out. Handle empty drafts, unavailable members and updating manifests. Preserve existing protected collection membership workflow and rules, including self-reference, shareability, publication and minimum membership requirements. Generic user JSON cannot mutate protected membership. Never expose unauthorized member details. Member ordering, owner visibility and published tombstone policy require confirmation.

## 6. Processing and consistency
Show pending, successful and failed processing states and researcher-safe validation messages to authorized editors. Retain the last valid published revision while new metadata is processing or invalid; label stale results. Resolve the current generation through the stable publication manifest under .hsjsonld; never select a generation by directory age. Verify manifest revision and ETags before presenting related outputs as consistent. Retry transient mismatches; do not combine revisions. Do not expose internal logs or restricted provenance. Authorization is enforced by the storage service, not merely hidden UI.

## 7. Future production migration (not a demo prerequisite)
Migrate incrementally per resource; preserve existing authored metadata and provenance where known. Keep legacy page available until conversion, extraction and validation succeed. Migration is repeatable and must not overwrite newer user edits. Preserve collection and dataset behavior and published resource integrity.

## 8. Acceptance criteria
- Resource and content-type metadata can be viewed and edited with shared schemas; unauthorized writes fail through UI and direct S3.
- Overlapping content types are visible from both entry points; removing a type never removes files.
- Concurrent edits reject stale ETags and preserve unsaved input.
- Invalid user JSON leaves last valid metadata available with actionable errors.
- Collection initial load uses bounded metadata requests and no per-member fetch; protected membership cannot be bypassed.
- Mixed publication revisions are never presented as consistent; legacy resources continue working until migrated.

## 9. Implementation notes and verification
Use a discriminated schema registry and metadata resolver in the landing-page Vue application. Existing schema vocabulary and paths should be reused where compatible. Verify proxy conditional writes, credential scoping, browser CORS/ETag exposure, existing schema compatibility and migration parity. Exact component names and deep-link syntax are implementation choices.
Prior design reference: HydroShare Collection and Dataset Resource Landing Page Design (July 2026); related issues #6016, #6021, #6265, #6381, #6392.

## 10. Schema evolution and published metadata history (agreed)
Support mixed schema versions within a resource. Resolve each document's declared version using a retained schema registry for viewing, validation and editing; do not assume all content types use the latest schema. Preserve original authored values and last valid metadata when migration requires review; surface safe review status to authorized editors. The original published snapshot, data, DOI and citation remain immutable even when derived metadata is regenerated. Explicit corrections to permitted fields follow the [publication policy](metadata-access-policy.md), append a new authored revision and retain the original snapshot.
Show the latest successful generation by default. Historical successful generations of published resources are available through stable S3 paths and a machine-readable history manifest under the resource's access rules. A landing-page history interface is out of scope for the initial implementation.
Acceptance: mixed-version resources render correctly; migration review does not hide valid metadata; published metadata regeneration does not grant authored edit rights; policy-authorized corrections append retained revisions without changing the original snapshot.

## Shared JSON-LD read cache (agreed)

The landing page and Discovery render from the same reader-facing resource JSON-LD generation. After resolving the authoritative manifest and verifying current access, the existing server-side read path may reuse the shared Redis document cache keyed by tenant, resource version, generation and access/projection identity. On miss or Redis outage, read the exact authorized generation from S3. The initial shared cache is for public-safe documents; private/editor data, conditional edits, inventory and processing status retain their existing authorized paths. No Atlas search is needed to render a landing page. Discovery can warm the landing-page document cache and the reverse is also possible. See [shared caching](caching.md).

## Reference workflow

Offer prefix or explicit key selection for an authorized connection. Show registration progress, source revision, manual refresh and read-only previews. Author edits target pilot storage. Disable source mutations and unsupported publication. Removing a link removes pilot state only. Exercise both paths in the [demo](thin-slice.md#reference-dataset-demo).

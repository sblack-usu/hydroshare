# Thin-slice implementation specification

Status: scope approved for initial implementation, December 24, 2026. Companion to [architecture checkpoint](architecture-checkpoint-assessment.md), [target architecture](architecture.md) and [roadmap](roadmap.md). This is a standalone first implementation increment, not a replacement for the broader proof of concept or existing specifications.

## Objective

Prove the riskiest architectural boundaries with a small working vertical slice: create a resource, upload a file, process metadata, render a landing page, discover the resource and enforce permissions, using a generic core without legacy Django aggregations, deployed alongside production HydroShare as a separate project.

## Scope

Use two configurations of the same core: generic research and hydrology. For this increment, implement only one scientific content type (GeoTIFF, reusing HS Extract and a simple map preview). The other three scientific types remain in the broader demonstration. Start from [Mauriel’s Vue frontend](https://github.com/hydroshare/hydroshare/tree/6016-dedicated-landing-page) on upstream `hydroshare/hydroshare` branch `6016-dedicated-landing-page`. First reproduce a standalone build including cznet-vue-core. Record the revision and any blockers. Adapt its S3 I/O, JSON Forms and previews where applicable. Do not substitute a new frontend or Django landing page.

## Deployment and authorization boundary

The pilot is a standalone application, not a refactor or deployment inside HydroShare. Reuse existing code and modules where practical, but independently build and deploy the application and extraction services. Point the pilot at existing HydroShare users, resources and files through supported interfaces; do not require a resource migration or direct access to HydroShare's Django database.

Authenticate existing HydroShare users using OpenID Connect (OIDC). HydroShare remains authoritative for resource identity, ownership, sharing, visibility and access decisions through its existing API. OIDC establishes identity, not resource permissions. Use appropriately scoped credentials for API and S3 access; validate the identity mapping and available permission and lifecycle endpoints during implementation. Do not create parallel Django resource records or duplicate the authorization database. Enforce current HydroShare permissions server-side for metadata reads/writes, file access, previews, Discovery and publication; fail closed when authorization cannot be established. Document missing API capabilities as findings rather than bypassing them.

Keep pilot file-based metadata and indexes separate from legacy production metadata. Use designated test resources for mutations and publication; do not change unrelated production resources. Extraction services run independently of both applications, receive asynchronous file-change jobs, read files through authorized S3 access and produce revision-aware extraction results for merging. Reuse existing extraction modules and event infrastructure where supported, without requiring shared Django models or database access. Validate event delivery and service credentials during implementation.

## Pilot proxy boundary

Point Vue and ordinary S3 clients at a standalone S3-compatible pilot proxy. It checks access, validates authored writes locally and forwards authorized operations to the existing production HydroShare S3 proxy, preserving upstream denials and conditional semantics. Production integration is limited to OIDC, existing HydroShare APIs and access control, and that S3 proxy. Keep production unchanged wherever possible. Do not add a pilot endpoint, rely on production descriptive metadata or require production event feeds. The pilot owns all file-based metadata, schemas and validation, merge, independent extraction and Discovery.

For ordinary S3 changes, only successful mutations through the pilot proxy are guaranteed pilot events. Registration and explicit refresh also enqueue pilot work. Writes sent directly to the production S3 proxy bypass pilot validation and event capture. They may leave pilot views stale. Full production coverage is outside this slice. Future reconciliation could compare authorized revisions and schedule missed work.

### Integration checkpoints

- Demonstrate how OIDC identities map to scoped upstream S3 credentials and signed requests. Test delegated reads and writes, permission revocation during a session, expired credentials and upstream denials. Fail closed when current authority is uncertain.
- Verify reserved keys are available without collisions or legacy side effects. Prove service-only write protection for computed metadata, manifests and snapshots even against direct upstream clients. If unavailable, isolate pilot objects in protected pilot storage or record the blocker before enabling writes.
- Prove durable delivery across a crash between upstream commit and local enqueue. Test recoverable intent, revision verification after ambiguous responses and idempotent replay. Never emit for rejected or unconfirmed writes.
- Compare Vue with the production UI before and after sharing changes and publication through either path. Test a concurrent edit during publication. Recheck lifecycle and input revisions before snapshotting, expose divergence and stop on uncertain state. Record any inability to coordinate a freeze or recover partial completion.

## Authored metadata round trip

Vue and ordinary S3 clients write author-controlled JSON through the pilot S3 proxy to designated keys such as `.hsmetadata/user_metadata.json` in isolated pilot storage. No user metadata API is required. Enforce the [synchronous write contract](metadata-access-policy.md#write-path-and-audit) before commit, including on alternate paths. Reject invalid requests with S3 errors and preserve the previous authored object. Return the committed ETag without waiting for extraction or indexing.

Committed input changes trigger asynchronous work. Deduplicate by resource, key and input revision, reconcile against current inputs and ignore generated outputs. Keep serving the previous valid merged generation under current permissions until conditional promotion succeeds, then reindex Atlas idempotently.

## Implementation

1. Establish the lightweight resource representation using existing HydroShare resource identifiers and API-based authorization. Use local persistence only for pilot-specific state if needed, not as an independent authority for HydroShare resources or permissions. Remove legacy aggregation dependencies from the generic application and worker build. Adapt S3 authorization behind a provider-neutral contract.
2. Register a generic resource JSON Schema and a hydrology GeoTIFF content schema through version-controlled configuration. Pin schema versions. The generic image must not import or install scientific extractors.
3. Select existing HydroShare resources or create designated test resources through its API; store authored/system JSON in isolated pilot object storage, referencing HydroShare identity, owner and visibility. Upload through the authorized S3 layer. Use pilot-local event routing and Celery to schedule asynchronous processing.
4. Adapt one existing GeoTIFF extractor to the configured registry. Record file identity and input revision, spatial extent and available raster metadata. Merge user, system and extracted values using explicit precedence; protect system fields, record field provenance, retain revisions and conditionally promote a coherent generation. Repeated events must be idempotent.
5. Adapt the Vue landing page to render the merged JSON and schema-driven editing. Save authored fields with conditional writes. Add a minimal authorized GeoTIFF map preview through the hydrology plugin only. Generic profile supports ordinary file upload/download without the plugin.
6. Provision a dedicated pilot MongoDB Atlas collection and search index, isolated from production Discovery. Upsert only pilot-processed resources by HydroShare ID after conditional promotion of canonical merged JSON-LD. Vue reads that same canonical generation. Use Atlas for title and keyword queries, facets and the configured hydrology spatial filter. Return resource-level results. Check current HydroShare and applicable source authorization before exposing results, counts, facets, links or previews. Exclude stale generations and fail closed on uncertainty.
7. Implement private-to-public and public-to-private transitions, file deletion reconciliation and a minimal publication metadata snapshot with pinned schema/input references. Preserve existing publication access and immutability semantics; DOI registration and external DOI-provider integration are out of scope.
8. Deploy both profiles and independently deployable extraction services from shared Terraform/CI configuration with isolated pilot data and credentials. Use disposable pilot infrastructure alongside HydroShare, with controlled access to existing production resources. Record deployment steps and observed costs; no formal performance targets.

## Managed upload demo

- In the generic profile, create a private resource, upload a text file, edit its title, make it public and find it in Discovery.
- In the hydrology profile, upload a small GeoTIFF, observe asynchronous extraction, inspect its spatial metadata and map, override an editable extracted value, and find it through a spatial filter.
- Reprocess the file and verify the override survives. Revoke public access and verify search, direct file access and preview cannot expose the resource even with stale index entries.
- Publish a separate test resource and verify its metadata snapshot remains immutable. Delete a file from a draft and verify derived metadata is reconciled.

## Reference dataset demo

This second full path uses the same core, Vue frontend and isolated Atlas index. Associate an existing HydroShare resource ID with a pilot-owned manifest after checking edit rights and source registration authority. Record an opaque connection ID and either an allowed bucket and prefix or explicit object keys with optional versions. Never store credentials or signed URLs in manifests, logs, canonical JSON-LD or search. No bucket-zone integration is needed.

1. Seed a local S3 fixture with a small GeoTIFF and an out-of-scope object using a separate setup identity. Record keys, versions and hashes. Give the runtime only scoped List/Get/Head access. Enforce source entitlement as well as HydroShare permission for retrieval and derived views. A shared reader alone cannot authorize a viewer.
2. Register from Vue. Successful registration automatically queues scoped enumeration, revision-aware extraction, merge, promotion and indexing. Stream source bytes for processing without copying them into HydroShare. Keep authored JSON, outputs and manifests in separate pilot storage. Never write, copy, move or delete source objects.
3. Open the reference resource in Vue, inspect extracted bounds and authorized preview, then find the same revision via Atlas query, facet and spatial filter. Repeat with explicit references. Deny an out-of-scope key and revoke each authority independently while the index is stale. Verify no result, count, facet, preview or link leaks.
4. Use the fixture owner to change an object out of band. Show that automatic detection is deferred. Explicit refresh re-enumerates and reconciles changes and removals idempotently. Block publication for mutable references until an immutable version and retention/access policy support reproducibility.
5. Remove the registration or handle resource removal. Invalidate links and pending work first, then remove only pilot metadata and index entries. Verify no resurrection on replay. Compare the source inventory and hashes against the setup baseline, accounting only for the fixture owner's intentional edit. Audit requests for zero pilot mutations, including copy and delete. Demonstrate the final empty search and unchanged source.

## Client acceptance checks

On a designated draft, use an ordinary S3 CLI (for example AWS CLI s3api against the pilot proxy) to GET authored JSON and its ETag, then PUT a valid edit with If-Match. Open the same resource in the built Vue frontend, confirm the edit, save another change through JSON Forms and verify the new JSON and ETag from the CLI. Inspect Vue network traffic for conditional S3 writes without a metadata save endpoint. Verify a stale CLI edit fails and Vue preserves pending edits on a competing write.

Test malformed JSON, schema violations, protected fields, revoked access and alternate upload routes. Confirm S3 errors, unchanged authored bytes and ETag, and no accepted event for rejected requests. Delay and replay accepted events, verify the previous authorized generation remains readable, and confirm convergence on one current generation and matching Discovery result without a processing loop. Exercise both profiles from the same core.

Trace the authorized request across both proxies on an approved test fixture. Simulate a direct upstream write and verify the pilot makes no freshness guarantee for it. Exercise the integration checkpoints above before claiming end-to-end support.

## Acceptance gates

- Both managed upload and reference registration complete through the actual Vue UI and dedicated Atlas index. Local doubles establish pipeline behavior only.

- A HydroShare user signs in through OIDC and accesses an existing resource without migration or a shared authorization database. Permission changes in HydroShare are enforced by the pilot, including denied access and stale-index cases.
- Application and extraction services can be deployed and updated independently of HydroShare; extraction completes asynchronously against authorized existing files without changing legacy metadata.
- Both profiles boot from the same core revision; generic image has no legacy aggregation apps or scientific dependencies.
- Hydrology functionality is registered without modifying generic core code.
- Metadata is authoritative in object storage; Atlas is derivative.
- Duplicate events, failed extraction and concurrent edits do not corrupt the current generation; stale authorization fails closed.
- Both profiles are reproducibly deployable. Record build/runtime blockers and actual engineering effort.

## Deferred

Shapefile, CSV and NetCDF plugins; advanced grouping, full copy/version lifecycle, production migration, alternative identity providers, alternative persistence, generalized workflow APIs, Redis document caching, production-scale search benchmarking, new redundancy tiers and production hardening. These remain in the broader specifications.

## Planning and decisions

Suggested order: standalone build, OIDC and HydroShare API authorization seam; storage/metadata round trip; plugin and frontend; Discovery and deployment; acceptance tests. Timebox the initial dependency/build investigation before sizing implementation. GeoTIFF is confirmed as the single scientific content type. Publication is required; DOI registration is excluded. Implementation details may be resolved during development. No validated effort estimate yet; the slice is part of, not additional to, the broader demonstration estimate.

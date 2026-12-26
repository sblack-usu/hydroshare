# Public API and generated clients

## Current demonstration scope (December 24, 2026)

The [pilot](thin-slice.md) deploys independently alongside HydroShare. Map OIDC identities to existing users. Use HydroShare’s APIs for resource IDs, current permissions, sharing and lifecycle, and its scoped S3 access for files. Reuse modules without sharing Django models or databases. Do not create parallel resource or grant records or a Django landing page.

The [pilot proxy](thin-slice.md#pilot-proxy-boundary) sits in front of HydroShare’s existing production S3 proxy. It validates locally and emits pilot events only after confirmed upstream success. Direct production writes bypass these checks and events. Production-wide reconciliation is optional future work. No pilot-specific production endpoint or production descriptive metadata dependency is permitted.

Vue and ordinary S3 clients use GetObject and conditional PutObject for authorized authored JSON under the [proxy contract](metadata-access-policy.md#write-path-and-audit). No metadata save API or generated client is required. Return S3 errors before accepting invalid edits. Pilot post-success events drive asynchronous regeneration and indexing. Test both clients against the [same resource](thin-slice.md#client-acceptance-checks).

Comprehensive OpenAPI rollout, generated clients, series and merge APIs, general plugin endpoints and scientific workflows remain future work.

The optional [workflow connector proposal](workflow-connectors.md) uses selected operations from a reviewed external service contract. It is separate from HydroShare’s generated clients and the required thin slice.

## Future production scope

Publish a new, smaller versioned OpenAPI contract alongside hsapi and hsapi2. Generate reference documentation and low-level clients from the same reviewed contract. Keep current integrations working through [compatibility adapters](metadata-migration.md). Preserve high-level Python workflows in hsclient.

## Proposed production API operation groups

| Group | Operations | Contract requirements |
| --- | --- | --- |
| Identity and storage access | Resolve current user, request scoped access | Authentication schemes, expiry, resource scope, endpoint and permitted operations |
| Resources and series | Create, retrieve, list versions, create draft, copy, merge | Stable IDs, predecessor and source references, draft conflicts, asynchronous task status |
| Sharing | List and update permitted grants | Role, subject, scope, permission errors and revocation |
| Discovery | Search, page and filter | Consistent pagination, one latest discoverable result per series, authorized facets |
| Publication | Validate, submit, inspect status | Policy decision, version landing URL, optional DOI, retry identity and failure details |

Use the S3 proxy for file transfer and metadata reads and writes. Return authorized pointers to canonical JSON-LD, authored input, schema and permitted history. Provide workflow examples using standard S3 clients. Avoid a separate REST operation for each metadata element or scientific format. Never embed long-lived storage credentials in examples or logs.

## Contract and release requirements

- Maintain a versioned machine-readable contract with stable unique operation IDs, tags, summaries, parameters, security requirements, typed request and response bodies, pagination, asynchronous job states and successful and failed examples. Use an error envelope containing code, message, request ID and safe field diagnostics.
- Specify authentication failure, denied access, missing or hidden resource, conflict, failed precondition, invalid input, throttling and transient failure. Document when retries are safe. Carry request identity across async jobs. S3 conditional write errors retain their protocol semantics.
- Validate the contract and examples, detect breaking changes and verify actual server responses in CI. Generate Python and TypeScript clients with pinned tooling in clean directories. Build and run the same supported workflow tests in both languages. Reject hand edits to generated code.
- Keep hsclient as a Python convenience layer over the generated client and S3 tooling. Preserve resource-oriented methods and scientific helpers for NetCDF, spatial and time-series workflows. Keep domain dependencies optional for low-level users.
- Continue serving legacy endpoints. Preserve response shapes, status codes, authentication behavior and stricter published-resource write restrictions. Report unrepresentable operations explicitly. Never silently discard unknown metadata or bypass the shared policy. Deprecation requires separate review and migration guidance.

## Acceptance and rollout

First demonstrate search, resource lookup, scoped metadata read, conditional authored update and status polling from both generated clients. Test expired grants, stale ETags, restricted resources and duplicate publish retries. Confirm existing hsclient workflows pass against the adapters without caller changes. Ship an operation mapping and migration examples before inviting opt-in adoption. Keep legacy routes available during rollback.

Implementation references include hs_rest_api/urls.py, hs_rest_api2/urls.py, hs_rest_api2/views/metadata.py and [hsclient](https://github.com/hydroshare/hsclient). The exact URL prefix, generator versions and package names are implementation choices.

## Deferred idea: Jupyter notebook forms

Outside the initial thin slice, Jupyter widgets could render editable forms from the same [versioned JSON Schemas](schema-registry.md) as the [Vue landing page](resource-landing-page.md). Notebooks would read and write authored JSON through the existing S3-compatible proxy, using its [authorization, synchronous validation and conditional writes](metadata-access-policy.md#write-path-and-audit). Widgets could also generate input forms from the OpenAPI schemas of selected operations in [registered workflow connectors](workflow-connectors.md). No notebook-specific API is needed. Research, implementation, dependencies and prototyping are deferred.

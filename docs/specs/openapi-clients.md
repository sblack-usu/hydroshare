# Public API and generated clients

## Current demonstration scope (December 24, 2026)

Existing interfaces needed by Mauriel's frontend, S3 access and the lightweight resource lifecycle remain in scope. New comprehensive OpenAPI/generated-client rollout and general-purpose plugin endpoints or scientific workflows are later work.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.


## Current demonstration scope (December 24, 2026)

Production compatibility and generated clients are separate from the demo. Demo needs generic lifecycle, authorization and scoped storage contracts; ordinary editing uses S3. Full series/merge APIs deferred.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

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

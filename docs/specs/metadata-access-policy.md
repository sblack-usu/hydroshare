# Metadata access and publication policy

Both [thin-slice demos](thin-slice.md#reference-dataset-demo) use a pilot-only MongoDB Atlas collection and search index. Index only pilot-processed resources from the same canonical merged JSON-LD served to Vue. HydroShare governs current access. The second demo registers existing S3 objects by reference through a read-only connection, without bucket-zone integration or source mutation.

## Current demonstration scope (December 24, 2026)

The [pilot](thin-slice.md) deploys independently alongside HydroShare. Map OIDC identities to existing users. Use HydroShare’s APIs for resource IDs, current permissions, sharing and lifecycle, and its scoped S3 access for files. Reuse modules without sharing Django models or databases. Do not create parallel resource or grant records or a Django landing page. Preserve user/group grants, quota, immutability and visibility semantics. Test current authorization across files, search, cache and derived previews; Keycloak migration is deferred.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

## Authority

HydroShare resolves through its API the current tenant, resource access, group membership, role and publication state. Keycloak already provides identity integration; the [hs_access_control mapping investigation](keycloak-access-control-investigation.md) evaluates whether resource-sharing decisions can move to Keycloak or a hybrid provider. This is not a commitment to retain Django as the final authorization authority. Keep the logical action and field-policy contract independent of the selected access-decision provider. Repository lifecycle and protected namespace enforcement remain mandatory. Centrally managed, immutable JSON policy revisions narrow that authority. Resources reference policy IDs. Tenant defaults bound resource overrides. Deny by default, with any applicable explicit deny taking precedence. Only authorized administrators can activate a validated revision. Retain prior policy revisions for audit.

## Proposed policy contract

Each document has a stable ID, revision and statements. Each statement requires principal, effect, action and resource, plus optional typed conditions. This example grants one narrow permission within the full policy.

```json
{
  "id": "published-description",
  "revision": 1,
  "statements": [{
    "principal": ["owner", "editor"],
    "effect": "allow",
    "action": "metadata.write",
    "resource": ".hsmetadata/user_metadata.json",
    "conditions": {"published": true, "changedFieldsSubsetOf": ["abstract", "keywords"]}
  }]
}
```

Validate against a closed schema. Reject unknown actions, fields, operators, paths, roles and unsupported schema versions. Validate field names against the active registry. Invalid proposals leave the active revision intact. If authorization cannot resolve a valid policy, deny the request. Require every changed field to be authorized, including removals and nested replacements.

## Initial HydroShare policy

| Target | Authorized behavior |
| --- | --- |
| Draft authored resource or content metadata | Owners and editors may change schema-permitted user fields |
| Published authored metadata | Permit abstract, keywords with at least one remaining, geographic, spatial and temporal coverage, additional metadata, references, related resources, credits and contributors |
| Published title, authorship and content files | Block ordinary edits and direct users to a new version |
| System metadata, extraction, provenance, manifests, merged JSON-LD and collection membership | Only the responsible trusted workflow may write each target |

Start from [HydroShare's documented editing rules](https://help.hydroshare.org/publishing-in-hydroshare/limited-editing-on-published-resources/). Preserve stricter legacy endpoint contracts during migration. Changing publication rules never mutates an existing snapshot.

## Write path and audit

The [pilot proxy](thin-slice.md#pilot-proxy-boundary) sits in front of HydroShare’s existing production S3 proxy. It validates locally and emits pilot events only after confirmed upstream success. Direct production writes bypass these checks and events. Production-wide reconciliation is optional future work.

The primary edit interface for Vue and ordinary S3 clients is PutObject through the pilot S3 proxy. Allow only designated authored keys such as `.hsmetadata/user_metadata.json` under the authorized pilot prefix. Normalize paths before policy checks. Require If-None-Match: * on creation and If-Match with the current ETag on replacement. Before accepting a write, synchronously parse the complete JSON, validate the pinned schema and enforce the checks below. A successful response identifies the committed object, not completion of regeneration.

Return standard S3 XML errors such as InvalidArgument (400) for malformed or schema-invalid JSON, AccessDenied (403) for unauthorized actions or protected field changes and PreconditionFailed (412) for stale conditions. Reject missing required conditions. Leave the previous valid authored object and ETag intact and emit no committed change on rejection.

Deny multipart completion, copy destinations, deletes, presigned writes and other alternate mutations of reserved keys unless equivalent checks cover the final operation and resulting document before visibility. Verify reserved-key availability and protection across upstream paths before relying on it. Restrict pilot credentials to the proxy path and deny direct bucket bypass for pilot-owned storage. Never assume the pilot can intercept independent production clients. Revalidate externally observed inputs and quarantine invalid changes. Keep ordinary data uploads separate. Only trusted services may write protected outputs.

Validate OIDC delegation, revocation and service scopes across both proxies. Issue short-lived grants scoped to resource, action and authorized paths. At commit, the proxy checks current rights and publication state, validates the actual server-computed diff against the active policy, validates the resulting document, and conditionally writes against the observed ETag. Coordinate state transitions with publication so an in-flight draft grant cannot bypass a freeze. Require create-only preconditions for first writes. Treat copy, delete and alternate upload paths as writes to the affected targets.

Report stale ETags as conflicts. Return the new revision after a successful write. Preserve the user's pending edits for comparison and require a fresh conditional retry. Apply identical authorization checks to the UI, proxy and API adapters.

Record allowed and denied decisions with actor, tenant, resource, action, field names, decision, reason code, policy ID and revision, timestamp and request ID. Distinguish authorization from write outcome. Exclude values, credentials and raw request bodies. Restrict log access.

## Acceptance

- Revoke permission or publish between grant issuance and write. A stale grant cannot change protected fields.
- Combine an allowed abstract edit with a forbidden author deletion. Reject the entire request. Reject deletion of the last keyword.
- Race two editors. Only one conditional write succeeds. A direct S3 copy cannot replace a protected manifest.
- Verify explicit deny precedence, invalid-policy failure and audit redaction for both outcomes.

## Reference access

Require both current HydroShare access and independently verified source entitlement. Keep connection secrets outside manifests and indexes. Restrict runtime to scoped reads, deny arbitrary destinations and withhold derived data when permission cannot be verified. Registration and removal change pilot state only.

# Proposed staged creation of pilot drafts

Optional follow-on outside the thin slice. No draft service or transfer is enabled.

## Two explicit creation choices

* **Create on HydroShare** keeps today's direct creation flow. Identify the deployment and privacy settings before confirmation.
* **Create pilot draft** allocates a globally qualified pilot ID in a registered, pilot-owned storage zone. No HydroShare resource, source write or upstream metadata file is created. Authenticate through HydroShare and bind the verified issuer and stable subject to an owner-only draft ACL. Check this ACL on every read, write, file request, search result and facet. Ownership of an unrelated HydroShare resource grants no draft access.

Initially use one private durable pilot bucket with separate zone/tenant/draft prefixes for data and metadata. Derive paths from trusted zone configuration and validated IDs. Scope credentials to role and prefix. Keep immutable revisions, inventory and transfer journal separate from payloads. Reuse the Vue schema editor, conditional saves, extraction, canonical JSON-LD and rebuildable permission-filtered Discovery. The pilot is authoritative for the draft. A submitted target has its own home deployment and independent HydroShare permissions.

## Submit to HydroShare

1. The owner explicitly selects the destination and reviews a frozen revision, file inventory, rights, field mapping and unsupported fields. Default to a private target. Preserve the owner's intended visibility separately. Submission never publishes the resource. Require a separate explicit action for publication. Use fixtures or beta for testing. Production requires an explicit owner action naming production.
2. Persist a submission ID bound to draft, revision and destination, and acquire a durable lease. Recheck draft ownership and destination authorization on each attempt. Create through the destination's existing API and persist the returned target ID before copying. Use a destination-enforced idempotency key if available. If creation may have succeeded but the ID was lost, pause for authoritative reconciliation. Never blindly create again. Resume the same target on retry.
3. Map supported authored fields to target metadata. Copy only approved immutable source versions into the new target using scoped credentials. Never alter source objects or copy pilot control files. Resume verified files, stop on conflicts and reconcile ambiguous uploads. Verify exact paths, counts, sizes, content hashes and mapped metadata by readback. An ETag alone is insufficient for integrity. Block mutable external references until a reproducible snapshot and transfer rights exist.
4. Mark complete only after verification. Record both qualified IDs, versions, mapping and software revisions, hashes, actor, timestamps and status without secrets. Keep the draft intact on failure or revocation and show the private partial target and resumable stage to authorized owners. New draft edits cannot change an in-flight snapshot.

## Checks and open decisions

Test isolation across users and zones, zero upstream calls for draft creation beyond identity, explicit private submission, interrupted creation and transfer without duplicate targets, checksum mismatch, revoked access and retry from a fresh worker. Verify no accidental publication or source changes.

Decide how to delegate draft access or transfer ownership, how quotas, retention and partial-target cleanup work, which unsupported metadata blocks submission, and whether each deployment supports reliable creation reconciliation and large multipart integrity checks.

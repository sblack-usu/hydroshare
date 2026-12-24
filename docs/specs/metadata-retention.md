# Metadata retention and dependency-safe cleanup

## Current demonstration scope (December 24, 2026)

Demo retains metadata revisions and protects publication snapshots and their dependencies; no destructive cleanup or full resource-versioning prerequisite. Advanced retention, archive-only findings and differentiated redundancy are separate production work.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.


Status: Proposed design. Retention safeguards agreed; destructive deletion policy requires team review.

## Current demonstration scope (December 24, 2026)

Protect immutable publication snapshots and referenced inputs and retain metadata history; full series retention, destructive purge and tiered redundancy remain separate.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

For the checkpoint, document storage classes, lifecycle policies and differentiated protection/redundancy options and trade-offs only. Implementation belongs to the separate archive/protection workstream. Preserve the demo's metadata revision and publication snapshot safeguards.

## Scope and benefit

Preserve reproducibility of published datasets while preventing unbounded accumulation of temporary processing output. This specification complements [generations and provenance](metadata-generations.md), [resource versioning](resource-versioning.md) and [processing](metadata-processing.md). It concerns logical retention, not storage redundancy, archival tiers, legal deletion or physical deduplication.

## Retention classes

| Class | Initial behavior |
| --- | --- |
| Published resource version and publication snapshot | Preserve indefinitely, including pinned data, authored inputs, schemas, policy revisions and output references |
| Every successful metadata generation of a published version, including later permitted corrections and derived regeneration | Preserve indefinitely with exact dependencies and provenance |
| Unpublished working resource version, current metadata and authored inputs | No automatic expiration by default. A future configurable expiration policy must first produce a reviewable deletion plan; this release does not automatically expire working resources |
| Superseded intermediate generations of unpublished resources | Configurable cleanup eligibility, initially 24 hours from supersession, as defined in HS Extract |
| Failed or abandoned processing output | Eligible for cleanup only after confirming no current or pending worker, reader or valid manifest depends on it; configure a separate grace period if needed |

Retention does not confer permission to read or edit. Apply current resource access and appropriate historical-object policy to retained history; editor-only provenance remains restricted. Published snapshot corrections create new retained generations and never overwrite the original. A resource that becomes published must be protected before exposure.

## Dependency protection

A cleanup candidate is an exact immutable object revision, not merely a key or an entire prefix. Build dependency information from publication and creation manifests, successful generation manifests and history, current pointers, input/provenance references, schema dependencies, citation targets, in-flight batch claims and applicable holds. Protect shared dependencies until their final protected reference is gone. Do not infer that an unlisted object is expendable when the dependency inventory is incomplete.

Before removal, prepare a durable plan recording resource/version, candidate object revisions, reason, supersession time, rule and policy revision, and each blocking reference or hold. Support dry-run with aggregate counts and bytes plus operator-authorized detail. Keep plans bounded and resumable. Recheck dependencies, state and revision immediately before deletion; coordinate reference creation, publication and cleanup so a newly pinned dependency cannot race with deletion. Use exact-generation conditional deletion or skip if unavailable. Failed checks leave the object intact and record the reason. Make retries idempotent. Storage lifecycle rules cannot bypass the dependency protection contract.

For ordinary intermediate cleanup, automate only the already permitted classes after deployment safety tests. Gate other destructive actions behind explicit policy review. Record request and actor/service, plan identity, policy revision, exact candidate, decision and reason, execution result and timestamp; omit metadata values from logs. Restrict plan and audit access. If a future restoration workflow is approved, append a restoration event rather than rewriting history.

## Acceptance

- Two generations refer to the same authored input revision; expiring one does not delete the input needed by the other.
- A published snapshot, original file generation, successful correction, referenced schema and provenance remain readable by authorized users after ordinary cleanup.
- A draft and its current generation survive by default; a superseded intermediate generation can become eligible 24 hours after supersession, not creation.
- A newly published or held generation, an active worker and an incomplete dependency scan block deletion. Retrying a partially completed cleanup is safe.
- A dry-run performs no deletion and identifies blocked candidates with reasons. Changing a rule or a reference between plan and execution forces reevaluation.
- A private or restricted historical object is never exposed merely because it is retained.

## Open for group review

Permanent purge, hard-delete authority, legal/privacy exceptions, restoration windows, approval roles and the actual expiration period for working resource versions remain undecided. Tiered data redundancy and physical storage cost policies are separate work under [issue #6650](https://github.com/hydroshare/hydroshare/issues/6650). No default purge schedule or new disposal authority is established here.

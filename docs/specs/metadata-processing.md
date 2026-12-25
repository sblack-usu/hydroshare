# Metadata event processing and reconciliation

Both [thin-slice demos](thin-slice.md#reference-dataset-demo) use a pilot-only MongoDB Atlas collection and search index. Index only pilot-processed resources from the same canonical merged JSON-LD served to Vue. HydroShare governs current access. The second demo registers existing S3 objects by reference through a read-only connection, without bucket-zone integration or source mutation.

## Current demonstration scope (December 24, 2026)

The [pilot proxy](thin-slice.md#pilot-proxy-boundary) sits in front of HydroShare’s existing production S3 proxy. It validates locally and emits pilot events only after confirmed upstream success. Direct production writes bypass these checks and events. Production-wide reconciliation is optional future work.

HydroShare owns lifecycle operations. Process committed inputs asynchronously through event routing and independent Celery workers. The [proxy](metadata-access-policy.md#write-path-and-audit) validates authored JSON synchronously. Deduplicate by resource, key and revision, reconcile missed or reordered events and exclude generated outputs to prevent recursion. Merge current inputs, conditionally promote a coherent generation and reindex Atlas idempotently. Preserve the prior valid generation under current permissions on failure. Upload, move and delete reconcile groups. For authorized copies, copy authored metadata and data then regenerate derived and system metadata.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

A short delay between a successful file operation and refreshed descriptive metadata is acceptable. Do not block uploads on extraction; promote only coherent generations. Existing scheduling defaults are configurable and do not guarantee completion latency. Authorization and revocation must not wait for extraction.

## Outcome

Turn a burst of file changes into a coherent [metadata generation](metadata-generations.md) and a recoverable [Discovery update](discovery-content-metadata.md). Follow the scheduling defaults in [HS Extract](hs-extract.md).

## Processing contract

1. Normalize each authorized change to resource version, path, operation, source revision or deletion marker, event ID and observation time. Include both paths for known moves. Ignore service-generated outputs to prevent loops. Authored edits schedule a merge and only the extraction work affected by the edit.
2. Use conditional writes to protected S3 state to persist first and last pending times, pending revision and affected paths before acknowledging delivery. Coalesce per resource. Start after 10 seconds of quiet or 60 seconds from the first pending event, whichever comes first. Both are configurable. The limit controls scheduling time.
3. A Celery worker conditionally claims a batch with a recoverable lease. Snapshot its pending revision. Resolve current objects from storage so late notifications cannot restore old data. New arrivals remain pending. Detect changes to all members of multi-file content types.
4. Reuse extraction results keyed by scope, exact input revisions, extractor build, configuration and schema. Include all authored and system revisions and merge policy version in generation identity. Identical retries converge on one logical result. A policy-only change can reuse valid extraction.
5. Validate complete outputs, then conditionally advance the stable manifest against its prior revision and batch ownership. A superseded worker cannot advance it. Persist enough delivery state to recover a crash after promotion. Emit one logical event with resource ID, version ID, generation ID and manifest reference. Consumers verify current generation and permissions before indexing. Never include restricted metadata in queue messages.

## Compatibility with existing event routing

Reuse event formats or modules locally. Production routing below is reference material. Test the gap between upstream success and durable local recording by interrupting delivery and reconciling pending operations against confirmed revisions.

At the reviewed upstream revision, [HS Extract tasks](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_extract/tasks.py) already handle resource user/system sidecars, content user metadata, refresh markers and data events, with transient task retries. The [S3 event router](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_s3_auth/api/routers/events.py) and [Discovery sync worker](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_event_s3/tasks.py) already dispatch synchronization on .hsjsonld/dataset_metadata.json; the sync worker also accounts for copies across storage zones. Extend these paths, not a parallel event system. For future production coexistence, retain existing behavior for unmigrated resources; the fresh demo has no legacy path. In migrated resources trigger exactly one logical sync on coherent promotion, not on intermediate generation outputs or duplicate legacy notifications. Test transition and rollback of both paths, including cross-zone copies and removal of the old location.

The extraction task already accepts copy_source in task kwargs and distinguishes same-relative-path copies from renames. The reviewed S3 event router does not declare or forward copy_source. Inspect other event producers, test end-to-end propagation for ordinary and multipart copy operations, and fall back to ordinary extraction when reliable source identity is absent. Do not infer a move based solely on a copy/delete event pair. Existing broker defaults and retries do not establish the new durable pending-state or reconciliation contract; verify the deployed broker and worker configuration.

## Recovery and operator visibility

On failure retain the last successful output and mark it stale. Show editors pending, failed or complete status with safe diagnostics. Retry transient failures with bounded backoff. Park invalid input for correction. Retry indexing independently of extraction. Reconcile pending batches, expired claims and unacknowledged updates every five minutes by default. For broader coverage, optionally run bounded inventory scans separately to catch missing notifications. Avoid a new distributed lock service.

Maintain per-resource stage status for extraction, validation, merge/promotion and indexing separately. Record input or generation ID, state, last attempt, last success, attempt count and safe error code. Indexing failure does not invalidate successful extraction or merged output. Retain detailed diagnostics for authorized operators; editors see only safe resource-specific status.

Provide permission-checked administrative inspection and stage-specific retries targeting a recorded input revision or generation. Reuse valid preceding outputs, and revalidate whether the target is still current before any promotion or index update. Retrying a superseded generation must not regress the current pointer or search state. Audit actor, resource, stage, target revision, reason and outcome. Bound automatic attempts with configurable exponential backoff; park persistent failures for operator action.

Track oldest pending age, per-stage failures and retries, stuck claims, reconciliation repairs and Discovery lag. Provide dashboards and configurable alerts for exceeded processing age, repeated failures and indexing lag; link alerts to resource, stage, batch and generation diagnostics. Verify Celery scheduler and broker recovery in the deployment environment. Follow [dependency-safe cleanup](metadata-retention.md) for failed outputs and expired claims.

## Acceptance

- Deliver duplicates and out-of-order create, update and delete events. The resulting inventory matches storage. Continuous uploads trigger bounded scheduling.
- Crash before promotion and after promotion but before notification. Recovery keeps one current result and one logical index update.
- Change a file during extraction. A follow-up batch processes it. An expired worker cannot overwrite a newer result.
- Drop an event entirely and confirm inventory reconciliation repairs it. A failed merge never replaces a valid generation.

- Fail indexing after a successful merge; retry indexing alone with the same generation. The other stages do not rerun and search does not regress.
- An authorized operator can inspect and retry a recorded stage; an unauthorized user cannot. Stuck stages and repeated failures trigger alerts linked to the relevant resource and stage.

## Reference jobs

A committed registration or manual refresh enqueues bounded enumeration, extraction, merge and pilot indexing. Deduplicate by registration revision and source version. Check active registration and current access before reading and promoting. Removal invalidates outstanding jobs and retires derived state only. Automatic detection of external changes is deferred.

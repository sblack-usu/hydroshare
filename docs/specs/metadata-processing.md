# Metadata event processing and reconciliation

## Outcome

Turn a burst of file changes into a coherent [metadata generation](metadata-generations.md) and a recoverable [Discovery update](discovery-content-metadata.md). Follow the scheduling defaults in [HS Extract](hs-extract.md).

## Processing contract

1. Normalize each authorized change to resource version, path, operation, source revision or deletion marker, event ID and observation time. Include both paths for known moves. Ignore service-generated outputs to prevent loops. Authored edits schedule a merge and only the extraction work affected by the edit.
2. Use conditional writes to protected S3 state to persist first and last pending times, pending revision and affected paths before acknowledging delivery. Coalesce per resource. Start after 10 seconds of quiet or 60 seconds from the first pending event, whichever comes first. Both are configurable. The limit controls scheduling time.
3. A Celery worker conditionally claims a batch with a recoverable lease. Snapshot its pending revision. Resolve current objects from storage so late notifications cannot restore old data. New arrivals remain pending. Detect changes to all members of multi-file content types.
4. Reuse extraction results keyed by scope, exact input revisions, extractor build, configuration and schema. Include all authored and system revisions and merge policy version in generation identity. Identical retries converge on one logical result. A policy-only change can reuse valid extraction.
5. Validate complete outputs, then conditionally advance the stable manifest against its prior revision and batch ownership. A superseded worker cannot advance it. Persist enough delivery state to recover a crash after promotion. Emit one logical event with resource ID, version ID, generation ID and manifest reference. Consumers verify current generation and permissions before indexing. Never include restricted metadata in queue messages.

## Recovery and operator visibility

On failure retain the last successful output and mark it stale. Show editors pending, failed or complete status with safe diagnostics. Retry transient failures with bounded backoff. Park invalid input for correction. Retry indexing independently of extraction. Reconcile pending batches, expired claims and unacknowledged updates every five minutes by default. Run bounded inventory scans separately to catch missing notifications. Avoid a new distributed lock service.

Track oldest pending age, retries, failed batches, reconciliation repairs and Discovery lag. Link diagnostics by resource, batch and generation IDs. Verify Celery scheduler and broker recovery in the deployment environment.

## Acceptance

- Deliver duplicates and out-of-order create, update and delete events. The resulting inventory matches storage. Continuous uploads trigger bounded scheduling.
- Crash before promotion and after promotion but before notification. Recovery keeps one current result and one logical index update.
- Change a file during extraction. A follow-up batch processes it. An expired worker cannot overwrite a newer result.
- Drop an event entirely and confirm inventory reconciliation repairs it. A failed merge never replaces a valid generation.

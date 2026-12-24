# Schema registry and evolution

## Current demonstration scope (December 24, 2026)

Use version-controlled deployment/package registration of resource and content-type JSON Schemas, default and per-resource schema selection, immutable schema versions and configurable canonical vocabulary (schema.org JSON-LD default). Generic profile must not install scientific dependencies. Administrative schema editor and legacy migration are later work.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.


## Registry contract

Store immutable JSON Schema documents and their dependencies in S3. A centrally managed catalog records schema ID, version, dialect, content type, audience where applicable, object reference, digest and supported reader or transformation versions. An active binding selects a version for each tenant, resource schema or content type, and purpose. The deployment defines a default resource schema; creation may select another enabled schema and pins its identifier and version. Resolve the full reference set before activation. Retain historical definitions and readers while referenced.

Pin declared schema versions per document in the [generation manifest](metadata-generations.md). Support mixed versions within one resource. The form renderer, API adapters, extraction pipeline and validators resolve the same declared versions. Changing an active binding affects future eligible processing. It cannot reinterpret a previous generation.

## Canonical records and audience views

Keep canonical merge policy separate from presentation. A versioned mapping reads a specific canonical generation, produces an audience document, validates it against its output schema and records both references. A presentation change alone regenerates that view. It cannot trigger extraction, overwrite user values or change suppression keys. An absent scientific value remains absent. Filter restricted properties before exposing a view.

## Activation and migration

1. Register a candidate with immutable dependencies. Check references, validator support, mapping compatibility and [access-policy fields](metadata-access-policy.md). Reject ambiguous field renames until an explicit mapping exists.
2. Validate representative draft, published and mixed-version samples. Preview forms, canonical diffs, audience output and Discovery mappings. Record errors and review cases by schema version.
3. Activate the binding conditionally for a selected tenant and type. Schedule affected active drafts through [normal processing](metadata-processing.md). Rate-limit bulk work. Deployment itself never starts a repository-wide migration.
4. Preserve authored input. Only lossless, unambiguous draft transformations may advance it with a conditional write. Otherwise retain the previous output and flag review. Published reprocessing requires an explicit queued action and creates a derived generation with the original publication intact.
5. Roll back by restoring the prior binding for subsequent work. Keep all referenced versions. Operators can pause, resume and retry migrations without duplicating generations.

## Acceptance

- Two content types on different schema revisions render and validate together. Historical output resolves after activation and rollback.
- An unresolved reference, unsupported dialect or invalid sample blocks activation without disrupting active readers.
- A concurrent draft edit survives migration. An ambiguous conversion remains available for review.
- Changing only a view leaves the canonical generation and extraction count unchanged. Published regeneration preserves data, authorship, citation and DOI.

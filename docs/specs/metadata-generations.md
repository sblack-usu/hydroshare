# Metadata generations and value-level provenance

## Current demonstration scope (December 24, 2026)

Apply provenance and immutable generations to the existing HydroShare resource ID, without legacy aggregation or full resource-series implementation. User descriptive fields override extracted values; protected system fields remain authoritative. After confirmed upstream success through the [pilot proxy](thin-slice.md#pilot-proxy-boundary), retain the previous valid merged generation under current access rules until successful conditional promotion. Do not assume events cover direct production writes. Verify that only pilot services can promote computed outputs. Pin schema versions and preserve publication snapshot; canonical vocabulary configurable, schema.org default.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

## Outcome

A researcher can determine why a value appears, correct it once, and reproduce the result after re-extraction. Apply the same rules at resource and content-type scope. Build on [HS Extract](hs-extract.md) and the [landing page](resource-landing-page.md).

## Inputs and outputs

1. Resolve the resource version and scope. Read immutable revisions of user, system and extracted metadata, including any authorized external sources. Preserve the existing .hsmetadata/user_metadata.json and .hsmetadata/system_metadata.json entry points. Capture source revision, field location, input file generation where relevant, actor or producing service, and timestamp. An ETag checks concurrency. A retained object revision identifies the historical input.
2. Validate each input against its declared [schema](schema-registry.md). Pin the merge policy, normalization rules, extractor build and configuration. Only services may assign protected identifiers, membership, provenance and lifecycle state.
3. Write canonical JSON using the configured vocabulary (schema.org JSON-LD by default), with a compact source summary per value. Link to protected detail for all contributing revisions, transformation steps and superseded candidates. Use PROV-O derivation and activity links where applicable. Never expose private paths or actors through public output. Audience projections are replaceable outputs.
4. Write an immutable generation manifest listing input references, schema and policy versions, output keys and checksums, predecessor, generation ID and processing time. Verify references before [advancing the current manifest](metadata-processing.md). Retain successful published generations and their inputs under the original access constraints.

## Merge semantics

A versioned field policy selects scalar precedence, list handling, comparison and override scope. On editable scalars an explicit user value wins until reset, even if the extractor later changes. Distinguish absent, explicit clear and reset. Reject clears that violate required-field rules. Keep earlier choices in history.

For keywords use a stable key composed of scope, canonical field and normalized value. Trim whitespace and compare case-insensitively, retaining display text. Never use array position or extractor run ID as identity. A duplicate contributed by two sources has one display value and two source links. Suppressing an extracted keyword records its key in authored metadata. It stays suppressed across reordering and repeated extraction until reset. A genuinely new value can appear. An explicit authored addition remains visible independently of extraction.

Example proposed protected trace for one selected value, with illustrative identifiers:

```json
{
  "@context": {"prov": "http://www.w3.org/ns/prov#", "hs": "https://example.org/hs/"},
  "@id": "urn:hs:g17:keyword:streamflow",
  "@type": "prov:Entity",
  "hs:field": "keywords",
  "hs:normalizedValue": "streamflow",
  "prov:wasDerivedFrom": [
    {"@id": "urn:hs:input:user:42:keyword:1"},
    {"@id": "urn:hs:input:extract:8:keyword:3"}
  ],
  "prov:wasGeneratedBy": {"@id": "urn:hs:merge:17"}
}
```

## Acceptance

- Merge mixed keywords, suppress Streamflow, then extract streamflow and groundwater. Only groundwater returns from that pair until reset. Both original source revisions remain traceable.
- Change an extracted title under a user title. Reset selects the latest eligible extraction. Reject a forged system identifier.
- Render a second audience view without changing canonical bytes or triggering extraction. Rebuild the same semantic result from pinned inputs after a schema update.
- A missing input or failed output verification leaves the previous generation current. Unauthorized readers cannot follow protected provenance links.

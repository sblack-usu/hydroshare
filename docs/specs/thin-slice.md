# Thin-slice implementation specification

Status: scope approved for initial implementation, December 24, 2026. Companion to [architecture checkpoint](architecture-checkpoint-assessment.md), [target architecture](architecture.md) and [roadmap](roadmap.md). This is a standalone first implementation increment, not a replacement for the broader proof of concept or existing specifications.

## Objective

Prove the riskiest architectural boundaries with a small working vertical slice: create a resource, upload a file, process metadata, render a landing page, discover the resource and enforce permissions, using a generic core without legacy Django aggregations.

## Scope

Use two configurations of the same core: generic research and hydrology. For this increment, implement only one scientific content type (GeoTIFF, reusing HS Extract and a simple map preview). The other three scientific types remain in the broader demonstration. Use Mauriel's Vue/S3 frontend as the starting point, subject to a reproducible build.

## Implementation

1. Establish a fresh PostgreSQL-backed lightweight resource identity and retain Django sharing/authorization semantics. Remove legacy aggregation dependencies from the generic application and worker build. Adapt the S3 authorization queries behind a provider-neutral contract.
2. Register a generic resource JSON Schema and a hydrology GeoTIFF content schema through version-controlled configuration. Pin schema versions. The generic image must not import or install scientific extractors.
3. Create resources with identity, owner, visibility and authored/system JSON in object storage. Upload through the authorized S3 layer. Use existing event routing and Celery to schedule asynchronous processing.
4. Adapt one existing GeoTIFF extractor to the configured registry. Record file identity and input revision, spatial extent and available raster metadata. Merge user, system and extracted values using explicit precedence; protect system fields, record field provenance, retain revisions and conditionally promote a coherent generation. Repeated events must be idempotent.
5. Adapt the Vue landing page to render the merged JSON and schema-driven editing. Save authored fields with conditional writes. Add a minimal authorized GeoTIFF map preview through the hydrology plugin only. Generic profile supports ordinary file upload/download without the plugin.
6. Synchronize coherent metadata to Atlas. Configure generic title/keyword search and one hydrology spatial filter from package configuration. Return resource-level results. Enforce current visibility independently of index lag.
7. Implement private-to-public and public-to-private transitions, file deletion reconciliation and a minimal publication metadata snapshot with pinned schema/input references. Preserve existing publication access and immutability semantics; DOI registration and external DOI-provider integration are out of scope.
8. Deploy both profiles from shared Terraform/CI configuration with isolated data and credentials. Use disposable nonproduction infrastructure. Record deployment steps and observed costs; no formal performance targets.

## End-to-end demonstration

- In the generic profile, create a private resource, upload a text file, edit its title, make it public and find it in Discovery.
- In the hydrology profile, upload a small GeoTIFF, observe asynchronous extraction, inspect its spatial metadata and map, override an editable extracted value, and find it through a spatial filter.
- Reprocess the file and verify the override survives. Revoke public access and verify search, direct file access and preview cannot expose the resource even with stale index entries.
- Publish a separate test resource and verify its metadata snapshot remains immutable. Delete a file from a draft and verify derived metadata is reconciled.

## Acceptance gates

- Both profiles boot from the same core revision; generic image has no legacy aggregation apps or scientific dependencies.
- Hydrology functionality is registered without modifying generic core code.
- Metadata is authoritative in object storage; Atlas is derivative.
- Duplicate events, failed extraction and concurrent edits do not corrupt the current generation; stale authorization fails closed.
- Both profiles are reproducibly deployable. Record build/runtime blockers and actual engineering effort.

## Deferred

Shapefile, CSV and NetCDF plugins; advanced grouping, full copy/version lifecycle, production migration, Keycloak, alternative persistence, generalized workflow APIs, Redis document caching, production-scale search benchmarking, new redundancy tiers and production hardening. These remain in the broader specifications.

## Planning and decisions

Suggested order: generic build and authorization seam; storage/metadata round trip; plugin and frontend; Discovery and deployment; acceptance tests. Timebox the initial dependency/build investigation before sizing implementation. GeoTIFF is confirmed as the single scientific content type. Publication is required; DOI registration is excluded. Implementation details may be resolved during development. No validated effort estimate yet; the slice is part of, not additional to, the broader demonstration estimate.

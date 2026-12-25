# Thin-slice implementation specification

Status: scope approved for initial implementation, December 24, 2026. Companion to [architecture checkpoint](architecture-checkpoint-assessment.md), [target architecture](architecture.md) and [roadmap](roadmap.md). This is a standalone first implementation increment, not a replacement for the broader proof of concept or existing specifications.

## Objective

Prove the riskiest architectural boundaries with a small working vertical slice: create a resource, upload a file, process metadata, render a landing page, discover the resource and enforce permissions, using a generic core without legacy Django aggregations, deployed alongside production HydroShare as a separate project.

## Scope

Use two configurations of the same core: generic research and hydrology. For this increment, implement only one scientific content type (GeoTIFF, reusing HS Extract and a simple map preview). The other three scientific types remain in the broader demonstration. Use Mauriel's Vue/S3 frontend as the starting point, subject to a reproducible build.

## Deployment and authorization boundary

The pilot is a standalone application, not a refactor or deployment inside HydroShare. Reuse existing code and modules where practical, but independently build and deploy the application and extraction services. Point the pilot at existing HydroShare users, resources and files through supported interfaces; do not require a resource migration or direct access to HydroShare's Django database.

Authenticate existing HydroShare users using OpenID Connect (OIDC). HydroShare remains authoritative for resource identity, ownership, sharing, visibility and access decisions through its existing API. OIDC establishes identity, not resource permissions. Use appropriately scoped credentials for API and S3 access; validate the identity mapping and available permission and lifecycle endpoints during implementation. Do not duplicate the authorization database. Enforce current HydroShare permissions server-side for metadata reads/writes, file access, previews, Discovery and publication; fail closed when authorization cannot be established. Document missing API capabilities as findings rather than bypassing them.

Keep pilot file-based metadata and indexes separate from legacy production metadata. Use designated test resources for mutations and publication; do not change unrelated production resources. Extraction services run independently of both applications, receive asynchronous file-change jobs, read files through authorized S3 access and produce revision-aware extraction results for merging. Reuse existing extraction modules and event infrastructure where supported, without requiring shared Django models or database access. Validate event delivery and service credentials during implementation.

## Implementation

1. Establish the lightweight resource representation using existing HydroShare resource identifiers and API-based authorization. Use local persistence only for pilot-specific state if needed, not as an independent authority for HydroShare resources or permissions. Remove legacy aggregation dependencies from the generic application and worker build. Adapt S3 authorization behind a provider-neutral contract.
2. Register a generic resource JSON Schema and a hydrology GeoTIFF content schema through version-controlled configuration. Pin schema versions. The generic image must not import or install scientific extractors.
3. Select existing HydroShare resources or create designated test resources through its API; store authored/system JSON in isolated pilot object storage, referencing HydroShare identity, owner and visibility. Upload through the authorized S3 layer. Use existing event routing and Celery to schedule asynchronous processing.
4. Adapt one existing GeoTIFF extractor to the configured registry. Record file identity and input revision, spatial extent and available raster metadata. Merge user, system and extracted values using explicit precedence; protect system fields, record field provenance, retain revisions and conditionally promote a coherent generation. Repeated events must be idempotent.
5. Adapt the Vue landing page to render the merged JSON and schema-driven editing. Save authored fields with conditional writes. Add a minimal authorized GeoTIFF map preview through the hydrology plugin only. Generic profile supports ordinary file upload/download without the plugin.
6. Synchronize coherent metadata to Atlas. Configure generic title/keyword search and one hydrology spatial filter from package configuration. Return resource-level results. Enforce current visibility independently of index lag.
7. Implement private-to-public and public-to-private transitions, file deletion reconciliation and a minimal publication metadata snapshot with pinned schema/input references. Preserve existing publication access and immutability semantics; DOI registration and external DOI-provider integration are out of scope.
8. Deploy both profiles and independently deployable extraction services from shared Terraform/CI configuration with isolated pilot data and credentials. Use disposable pilot infrastructure alongside HydroShare, with controlled access to existing production resources. Record deployment steps and observed costs; no formal performance targets.

## End-to-end demonstration

- In the generic profile, create a private resource, upload a text file, edit its title, make it public and find it in Discovery.
- In the hydrology profile, upload a small GeoTIFF, observe asynchronous extraction, inspect its spatial metadata and map, override an editable extracted value, and find it through a spatial filter.
- Reprocess the file and verify the override survives. Revoke public access and verify search, direct file access and preview cannot expose the resource even with stale index entries.
- Publish a separate test resource and verify its metadata snapshot remains immutable. Delete a file from a draft and verify derived metadata is reconciled.

## Acceptance gates

- A HydroShare user signs in through OIDC and accesses an existing resource without migration or a shared authorization database. Permission changes in HydroShare are enforced by the pilot, including denied access and stale-index cases.
- Application and extraction services can be deployed and updated independently of HydroShare; extraction completes asynchronously against authorized existing files without changing legacy metadata.
- Both profiles boot from the same core revision; generic image has no legacy aggregation apps or scientific dependencies.
- Hydrology functionality is registered without modifying generic core code.
- Metadata is authoritative in object storage; Atlas is derivative.
- Duplicate events, failed extraction and concurrent edits do not corrupt the current generation; stale authorization fails closed.
- Both profiles are reproducibly deployable. Record build/runtime blockers and actual engineering effort.

## Deferred

Shapefile, CSV and NetCDF plugins; advanced grouping, full copy/version lifecycle, production migration, alternative identity providers, alternative persistence, generalized workflow APIs, Redis document caching, production-scale search benchmarking, new redundancy tiers and production hardening. These remain in the broader specifications.

## Planning and decisions

Suggested order: standalone build, OIDC and HydroShare API authorization seam; storage/metadata round trip; plugin and frontend; Discovery and deployment; acceptance tests. Timebox the initial dependency/build investigation before sizing implementation. GeoTIFF is confirmed as the single scientific content type. Publication is required; DOI registration is excluded. Implementation details may be resolved during development. No validated effort estimate yet; the slice is part of, not additional to, the broader demonstration estimate.

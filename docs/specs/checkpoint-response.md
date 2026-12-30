# 3.1.3 Architecture checkpoint · independent repository

**Recommendation.** Proceed with a time-limited evaluation of a standalone repository.

The repository is an independent deployment built from existing HydroShare components. Keycloak handles sign-in. HydroShare’s S3 proxy checks resource permissions, and a thin API documented with OpenAPI serves the schema-driven Vue resource page and file browser. File changes trigger extraction and metadata updates for Atlas Discover.

**What changed.** From develop `4d2ac28c4` to pilot `5b39df8c3`, tracked Python files fell from **940 to 324**, with **140,115 fewer lines** including tests and the generated SDK. The default local Compose stack went from **13 to 7 long-running services**, plus a one-time initializer in the pilot. The historical development schema had **206 tables**. The SQLite pilot has **14**, including eight Django tables and six for resource IDs, publication and access control. GCS holds descriptive metadata, file and content-type inventories and provenance. The [comparison](architecture-checkpoint-assessment.md#code-and-service-counts) separates local services from the deployed pilot.

## Progress against refactor objectives

[The original checkpoint (#6650)](https://github.com/hydroshare/hydroshare/issues/6650) asks whether lighter configurations are viable. **The standalone proof is on track for a limited trial.** Both profiles support local access control, scoped S3 operations, metadata editing, sharing, search and mock publication. 

| Original objective | Progress and remaining evidence |
| --- | --- |
| (a) Isolate hydrology-specific code | **Partial.** Configuration switches GeoTIFF extraction, display and facets on or off. The generic worker still ships raster libraries. |
| (b) Reduce the development-mode architecture cost penalty | HydroShare 4.0 moved Django, the S3 authorization proxy and Celery to Cloud Run for usage-based scaling. Dedicated GKE application clusters, MinIO and Redpanda were retired. Historical savings are documented. The current development-to-production cost ratio remains unmeasured. |
| (c) Tiered data protection | GCS bucket lifecycle policies and Autoclass support storage tiering through Archive. Use the archive-only proof to inform retention, backup and redundancy by data value. Recovery policies may need reevaluation. |

**Independent trial costs.** The [list-price model](../../infra/checkpoint/COST.md) estimates **$60/month low** and **$251/month higher** for a fresh Iowa VM with GCS. The [deployed pilot](../../infra/checkpoint/VM-GCS.md) retains $4/month of additional disk capacity. Compare actual spend with the discussion targets of under $100 and around $300. These scenarios cannot establish savings in existing environments. [Evidence and gaps by objective](architecture-checkpoint-assessment.md#progress-against-refactor-objectives).

## Evaluating repository approaches

HydroShare has two distinguishing capabilities. It delegates access through standard S3 clients according to resource permissions, and it supports configurable scientific content types for metadata extraction, editing, display and discovery. Evaluate the value of each capability relative to a generic repository. If neither adds meaningful value, evaluate a community-supported alternative such as [Zenodo](https://about.zenodo.org/) or [InvenioRDM](https://inveniosoftware.org/products/rdm/).

## Basic HydroShare Migration

A parallel version of HydroShare using the updated codebase could be setup without affecting the current production deployment. The features that HydroShare currently has that has not been developed are:

- Collection Resources (low effort to implement, extends the existing resource model)
- Web App Connectors (low effort to implement, extends the existing resource model)
- The display of content types within a resource. The metadtata is available to the resource page and is currently only showing the raw content type metadata.

## Future architecture

An earlier pilot routed authorized requests to separate buckets using configurable S3 zones. This pattern could support multi-tenancy by routing each tenant’s requests to its own storage endpoint or a compatible S3 proxy under its own access policies. Shared metadata conventions, discovery and identity mapping could let instances federate selected datasets.

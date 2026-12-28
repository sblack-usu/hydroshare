# 3.1.3 Architecture Checkpoint – End of Year 1

**Assessment:** I believe we are on track to support lighter, independently deployed tenant configurations. The infrastructure and storage refactors have addressed the major architectural barriers to reducing operating costs and implementing differentiated storage policies. The principal remaining refactor is separating hydrology-specific functionality from the core repository.

## Progress against the refactor objectives

**(b) Reduce the development-mode architecture cost penalty.** HydroShare 4.0 moved the Django application, S3 authorization proxy and Celery workers from GKE to Cloud Run. The application clusters for production, beta and development were retired, along with MinIO and Redpanda. This removes the need for a dedicated always-on application cluster per environment and enables usage-based scaling. Earlier optimization reduced monthly GCP spend from approximately $11,000 to $8,000 by December 2025; iRODS retirement separately eliminated approximately $36,000 per year. These are historical savings, not a new measurement of the development-to-production cost ratio. The remaining financial work is verifying current environment costs and modeling the minimum cost of a tenant.

**(c) Tiered data protection.** Resource data now resides in GCS directly, allowing bucket-level lifecycle and storage-class policies. Autoclass moves infrequently accessed data to lower-cost classes, including Archive. Separating data by bucket makes it possible to apply different retention, backup and redundancy policies to published resources, private data and temporary workspaces. The archive-only proof of concept should inform those policies. Storage-class tiering is in place; the precise redundancy and recovery guarantees for each tier still need to be documented and validated.

**(a) Isolate hydrology-specific functionality.** This is the focus of the remaining architectural work. Rather than refactor the existing Django application into multiple tenant configurations in place, I propose continuing with an independently deployed, configurable application connected to HydroShare through its existing interfaces.

## Proposed architecture for Year 2

The thin-slice pilot demonstrates a pluggable view of HydroShare resources:

- **Access:** OIDC is the intended identity boundary; the current beta-connected pilot uses HydroShare OAuth 2.0 authorization-code flow with PKCE. HydroShare's existing resource-permission APIs and S3 proxy allow an independent application to access authorized resources without sharing the HydroShare database.
- **Metadata:** The application registers resources and reads their existing metadata and files. Domain-specific extractors produce additional metadata, combining it with user-authored metadata in a canonical JSON-LD document stored in tenant-controlled object storage. Existing resource files and legacy metadata do not need to be migrated or modified simply to register a resource.
- **Presentation:** Configurable JSON Schemas drive validation and the Vue resource landing page's forms and displays. Scientific visualization and extraction are supplied by optional domain packages rather than embedded in the generic repository.
- **Discovery:** MongoDB Atlas indexes the canonical metadata using configurable search fields and facets. Each deployment maintains its own index and view while respecting the source resource's permissions.

The beta-connected prototype already demonstrates sign-in, resource listing and metadata editing, file browsing, and GeoTIFF metadata extraction. A real beta raster has been processed into the pilot's canonical metadata. Complete live search, permission revocation, recovery, and deployment isolation still need validation.

For multi-tenancy, the same application could be deployed with a generic research profile or a hydrology profile, each with its own schemas, metadata storage, index, configuration, and access boundaries. Shared managed infrastructure is an option where isolation permits it; separate services remain possible. Additional tenants could enrich and discover authorized HydroShare resources without duplicating the original repository.

## Remaining work and level of effort

The next milestone is to demonstrate both generic and hydrology configurations from the same core, with no hydrology dependencies in the generic deployment; validate the metadata and indexing pipeline; automate deployment; and compare operating costs for representative workloads. Based on the existing thin slice, reusable components, and the demonstrated pace of AI-assisted development, I estimate **15–25 engineer-weeks of remaining effort** for the two-profile demonstration. This is a preliminary planning range, subject to a more thorough assessment of the implementation and acceptance criteria. It does not include production migration, production-scale hardening, or implementation of new preservation tiers.

An initial shared-infrastructure cost illustration is approximately $295/month for one tenant or $95/month per tenant for five equally allocated tenants, excluding unmodeled services and preservation costs. Actual billing and representative workloads are needed before committing to these figures.

Domain isolation remains the primary unfinished objective. Publication and general spatial and temporal metadata are repository-level capabilities, not hydrology-specific functionality. The thin slice establishes a practical path to separating the domain-specific schemas, extractors, and visualizations from the generic application.

**Recommendation:** Proceed with the two-profile architectural demonstration as the initial Year 2 pilot, and review the resulting cost and effort estimates with Callie before committing to production implementation or cost-recovery assumptions.

Supporting specifications: [Architecture checkpoint assessment](architecture-checkpoint-assessment.md) · [Thin-slice specification](thin-slice.md) · [Federation and tenancy](federation-and-tenancy.md).

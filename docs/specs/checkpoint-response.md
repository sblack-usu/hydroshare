# 3.1.3 Architecture checkpoint · independent repository

**Recommendation.** Proceed with a time-limited evaluation of a standalone repository. Use the running scientific trial to measure costs and compare workflows. Production savings, resilience and upgrade compatibility remain open.

## Progress against refactor objectives

[The original checkpoint (#6650)](https://github.com/hydroshare/hydroshare/issues/6650) asks whether lighter configurations are viable. **The standalone proof is on track for a limited trial.** Both profiles support local access control, scoped S3 operations, metadata editing, sharing, search and mock publication. 

| Original objective | Progress and remaining evidence |
| --- | --- |
| (a) Isolate hydrology-specific code | **Partial.** The simplified application at e1024688f has 92 Python files, down from 940 on develop. Configuration switches GeoTIFF extraction, display and facets on or off. The generic worker still ships raster libraries. |
| (b) Reduce the development-mode architecture cost penalty | HydroShare 4.0 moved Django, the S3 authorization proxy and Celery to Cloud Run for usage-based scaling. Dedicated GKE application clusters, MinIO and Redpanda were retired. Historical savings are documented. The current development-to-production cost ratio remains unmeasured. |
| (c) Tiered data protection | GCS bucket lifecycle policies and Autoclass support storage tiering through Archive. Use the archive-only proof to inform retention, backup and redundancy by data value. Recovery policies may need reevaluation. |

**Independent trial costs.** The [list-price model](../../infra/checkpoint/COST.md) estimates **$62/month low** and **$252/month higher** in Iowa. Compare actual spend with the discussion targets of under $100 and around $300. These scenarios cannot establish savings in existing environments. [Evidence and gaps by objective](architecture-checkpoint-assessment.md#progress-against-refactor-objectives).

**Remaining trial effort.** Allow an estimated **2–3 engineering days** for access checks, colleague exercises and cost analysis, plus seven observation days and billing lag. [Acceptance and breakdown](architecture-checkpoint-assessment.md#remaining-trial-work). Additional reviewers require approval. This excludes resolving rollout defects, production hardening, migration, multi-tenancy and real DOI registration.

## Evaluating repository approaches

HydroShare has two distinguishing capabilities. It delegates access through standard S3 clients according to resource permissions, and it supports configurable scientific content types for metadata extraction, editing, display and discovery. Evaluate the value of each capability relative to a generic repository. If neither adds meaningful value, evaluate a community-supported alternative such as [Zenodo](https://about.zenodo.org/) or [InvenioRDM](https://inveniosoftware.org/products/rdm/).

The proposed S3-compatible HTTPS endpoint would let standard remote clients use the standalone application’s own authorization. [Local tests](../../tests/integration/scoped_test.py) cover scoped access and revocation. Deployment and [remote testing](architecture-checkpoint-assessment.md#remote-s3-client-validation) with boto3, s3fs and the AWS CLI remain pending. No platform decision has been made.

## Migration approach

[Production migration](architecture-checkpoint-assessment.md#future-migration-plan--outside-the-trial) is outside the trial. [Local PostgreSQL tests](../standalone/COMPATIBILITY.md) read and wrote a representative synthetic legacy schema without views or row conversion. Production compatibility remains unverified.

1. Confirm that resource IDs, users, groups, access grants and S3 objects can stay in place. Preserve DOIs and landing page URLs.
2. Convert user-authored metadata and extract file and content-type metadata into versioned schema.org JSON-LD and manifests in resumable, idempotent batches. Preserve collection membership and Web App Connector relationships, currently prototyped locally.
3. Rebuild Discover’s Atlas index from the file-based metadata. Reconcile changes made during processing and verify permissions, checksums, metadata and publication status. Switch applications with a tested rollback plan. Retire unused tables only after validation.

# 3.1.3 Architecture checkpoint · independent repository

**Recommendation for Scott and Callie.** Use the running scientific trial to measure costs and test the two decision gates below. Production savings, resilience and upgrade compatibility remain open.

This revision supersedes the [earlier response](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/checkpoint-response.md) and [assessment](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/architecture-checkpoint-assessment.md) for this decision. The trial asks what an independent instance costs and which capabilities justify maintaining it. The earlier integration estimate and shared-cost allocation no longer apply. There is no existing system to adapt in this trial.

**Trial update.** The restricted scientific deployment passed restart checks. RiverLab has eight resources, 16 verified files including two GeoTIFFs, three synthetic collaborators and two groups. The reviewer sees seven examples through My Resources and Discover. IAP currently admits only the approved reviewer. [Native PostgreSQL](../standalone/COMPATIBILITY.md) and Keycloak passed local tests for preserved IDs, signup, group sharing and revocation. Cloud Keycloak rollout and an authenticated browser check are pending.

## Progress against refactor objectives

[The original checkpoint (#6650)](https://github.com/hydroshare/hydroshare/issues/6650) asks whether lighter configurations are viable. **The standalone proof is on track for a limited trial.** Both profiles support local access control, scoped S3 operations, metadata editing, sharing, search and mock publication. The largest unresolved design question is how much protection each data tier needs and what it costs.

| Original objective | Progress and remaining evidence |
| --- | --- |
| (a) Isolate hydrology-specific code | **Partial.** The simplified application at e1024688f has 92 Python files, down from 940 on develop. Configuration switches GeoTIFF extraction, display and facets on or off. The generic worker still ships raster libraries. |
| (b) Reduce or eliminate the development-mode architecture cost penalty | **Current penalty unmeasured.** HydroShare 4.0 retired dedicated application clusters in favor of Cloud Run. The original estimate was nearly 3× the cost of one production instance. Comparable current bills are needed to measure the remaining penalty. |
| (c) Match data redundancy to data value | **Policy and recovery tests outstanding.** Existing GCS storage classes help manage cost. Published records, dormant private data and scratch files still need explicit copy, retention and recovery policies. The trial has one zonal data disk. Use disposable data only. |

**Independent trial costs.** The [list-price model](../../infra/checkpoint/COST.md) estimates **$62/month low** and **$252/month higher** in Iowa. Compare actual spend with the discussion targets of under $100 and around $300. These scenarios cannot establish savings in existing environments. [Evidence and gaps by objective](architecture-checkpoint-assessment.md#progress-against-refactor-objectives).

**Remaining trial effort.** Allow an estimated **2–3 engineering days** for access checks, colleague exercises and cost analysis, plus seven observation days and billing lag. [Acceptance and breakdown](architecture-checkpoint-assessment.md#remaining-trial-work). Additional reviewers require approval. This excludes resolving rollout defects, production hardening, migration, multi-tenancy and real DOI registration.

## What would justify keeping HydroShare?

Evaluate **A, permission-aware access delegation through standard S3 clients**, and **B, configurable scientific extraction, metadata and display**, independently. For each, ask colleagues to test a real workflow, describe the benefit over their current approach and weigh it against operating and maintenance costs. The profiles demonstrate technical feasibility. Reviewer feedback will establish whether either capability is worth keeping.

| Value demonstrated | Direction |
| --- | --- |
| A only | Scoped S3 access alone can justify a lightweight generic HydroShare repository with scientific processing disabled. |
| B only | Compare HydroShare’s scientific workflows with community platforms and their extension ecosystems before choosing where to maintain them. |
| Both | Retain both profiles if the combined benefit justifies the full cost. |
| Neither | Prioritize evaluating and adopting an existing repository service such as [Zenodo](https://about.zenodo.org/) or a community-supported platform such as [InvenioRDM](https://inveniosoftware.org/products/rdm/) over maintaining custom software solely for standard repository functions. |

[Evidence to collect](architecture-checkpoint-assessment.md#independent-decision-gates) includes a local S3 client exercise because the minimum cloud trial keeps the proxy internal. An untested use case remains open. No platform decision has been made.

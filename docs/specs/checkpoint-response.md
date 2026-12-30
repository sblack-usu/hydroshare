# 3.1.3 Architecture checkpoint · independent repository

**Recommendation.** Proceed with a time-limited evaluation of a standalone repository. Use the running scientific trial to measure costs and compare workflows. Production savings, resilience and upgrade compatibility remain open.

This revision supersedes the [earlier response](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/checkpoint-response.md) and [assessment](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/architecture-checkpoint-assessment.md) for this decision. The trial asks what an independent instance costs and how its capabilities meet user needs. The earlier integration estimate and shared-cost allocation no longer apply. There is no existing system to adapt in this trial.

**Trial update.** The restricted scientific deployment passed restart checks. RiverLab has eight resources, 16 verified files including two GeoTIFFs, three synthetic collaborators and two groups. The reviewer sees seven examples through My Resources and Discover. IAP currently admits only the approved reviewer. [Native PostgreSQL](../standalone/COMPATIBILITY.md) and Keycloak passed local tests for preserved IDs, signup, group sharing and revocation. Cloud Keycloak passed signup without email verification, login and logout at the VM ingress. Repository records remain on SQLite. The authenticated browser path through Google IAP still needs confirmation.

## Progress against refactor objectives

[The original checkpoint (#6650)](https://github.com/hydroshare/hydroshare/issues/6650) asks whether lighter configurations are viable. **The standalone proof is on track for a limited trial.** Both profiles support local access control, scoped S3 operations, metadata editing, sharing, search and mock publication. The largest unresolved design question is how much protection each data tier needs and what it costs.

| Original objective | Progress and remaining evidence |
| --- | --- |
| (a) Isolate hydrology-specific code | **Partial.** The simplified application at e1024688f has 92 Python files, down from 940 on develop. Configuration switches GeoTIFF extraction, display and facets on or off. The generic worker still ships raster libraries. |
| (b) Reduce or eliminate the development-mode architecture cost penalty | **Current penalty unmeasured.** HydroShare 4.0 retired dedicated application clusters in favor of Cloud Run. The original estimate was nearly 3× the cost of one production instance. Comparable current bills are needed to measure the remaining penalty. |
| (c) Match data redundancy to data value | **Policy and recovery tests outstanding.** Existing GCS storage classes help manage cost. Published records, dormant private data and scratch files still need explicit copy, retention and recovery policies. The trial has one zonal data disk. Use disposable data only. |

**Independent trial costs.** The [list-price model](../../infra/checkpoint/COST.md) estimates **$62/month low** and **$252/month higher** in Iowa. Compare actual spend with the discussion targets of under $100 and around $300. These scenarios cannot establish savings in existing environments. [Evidence and gaps by objective](architecture-checkpoint-assessment.md#progress-against-refactor-objectives).

**Remaining trial effort.** Allow an estimated **2–3 engineering days** for access checks, colleague exercises and cost analysis, plus seven observation days and billing lag. [Acceptance and breakdown](architecture-checkpoint-assessment.md#remaining-trial-work). Additional reviewers require approval. This excludes resolving rollout defects, production hardening, migration, multi-tenancy and real DOI registration.

## Evaluating repository approaches

Evaluate **A, permission-aware access delegation through standard S3 clients**, and **B, configurable scientific extraction, metadata and display**, independently. For each, ask colleagues to test a real workflow, describe the benefit over their current approach and weigh it against operating and maintenance costs. The profiles demonstrate technical feasibility. Either capability or their combination may distinguish the repository for particular workflows.

| Workflow emphasis | Options to compare |
| --- | --- |
| Scoped S3 access | Evaluate lightweight generic HydroShare with scientific processing disabled against current file access workflows. |
| Scientific metadata | Compare HydroShare’s scientific workflows with community platforms and their extension ecosystems before choosing where to maintain them. |
| Both capabilities | Compare the benefits and support costs of offering both profiles from a single codebase. |
| Standard repository functions | Where generic features suffice, compare the standalone trial with a service such as [Zenodo](https://about.zenodo.org/) or a community-supported platform such as [InvenioRDM](https://inveniosoftware.org/products/rdm/) on workflow fit, cost and preservation. |

[Evidence to collect](architecture-checkpoint-assessment.md#evaluating-repository-approaches) includes a local S3 client exercise because the minimum cloud trial keeps the proxy internal. An untested use case remains open. No platform decision has been made.

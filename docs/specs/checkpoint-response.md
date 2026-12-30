# 3.1.3 Architecture checkpoint · independent repository

**Recommendation for Scott and Callie:** fund a time-limited, colleague-accessible cost trial of one fresh repository. The local proof supports that step. It does not establish affordable operation, production readiness or an upgrade path for existing deployments.

This revision supersedes the [earlier response](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/checkpoint-response.md) and [assessment](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/architecture-checkpoint-assessment.md) for this decision. The trial asks what an independent instance costs and which capabilities justify maintaining it. The earlier integration estimate and shared-cost allocation no longer apply. There is no existing system to adapt in this trial.

| Objective | Evidence and next decision |
| --- | --- |
| Separate scientific behavior | One codebase supports a generic archive by default and GeoTIFF extraction, display and facets by configuration. The generic image still contains raster libraries. Local identities, ACLs, scoped S3 access, metadata editing, sharing, search and mock publication work in the standalone proof. |
| Reduce idle cost | Test one Cloud Run entry point and a small always-on host for state and background work. [Illustrative estimates](../../infra/checkpoint/COST.md) are about **$62/month low** and **$252/month higher** in Iowa. Compare with the discussion targets of under $100 and around $300 using actual billing. No deployment or bill yet. |
| Differentiate protection | Independent metadata generations allow recovery tests. The minimum trial has one zonal data disk. Neither temperature tiers nor historical revisions provide a second copy. Use disposable data until backup and restore are proven. |

**Remaining effort:** provisionally **4–7 engineering days** after approval, plus a seven-day observation window and billing lag. [Acceptance and breakdown](architecture-checkpoint-assessment.md) separate the trial from hardening. Only approve a dedicated sandbox, region, named reviewers, spending envelope and shutdown date. No beta, federation, multi-tenancy, migration or real DOI registration.

## What would justify keeping HydroShare?

Evaluate **A, permission-aware access delegation through standard S3 clients**, and **B, configurable scientific extraction, metadata and display**, independently. For each, ask colleagues to test a real workflow, describe the benefit over their current approach and weigh it against operating and maintenance costs. The profiles demonstrate technical feasibility. Reviewer feedback will establish whether either capability is worth keeping.

| Value demonstrated | Direction |
| --- | --- |
| A only | Scoped S3 access alone can justify a lightweight generic HydroShare repository with scientific processing disabled. |
| B only | Compare HydroShare’s scientific workflows with community platforms and their extension ecosystems before choosing where to maintain them. |
| Both | Retain both profiles if the combined benefit justifies the full cost. |
| Neither | Prioritize evaluating and adopting an existing repository service such as [Zenodo](https://about.zenodo.org/) or a community-supported platform such as [InvenioRDM](https://inveniosoftware.org/products/rdm/) over maintaining custom software solely for standard repository functions. |

[Evidence to collect](architecture-checkpoint-assessment.md#independent-decision-gates) includes a local S3 client exercise because the minimum cloud trial keeps the proxy internal. An untested use case remains open. No platform decision has been made.

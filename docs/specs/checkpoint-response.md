# 3.1.3 Architecture checkpoint · independent repository

**Recommendation for Scott and Callie:** fund a time-limited, colleague-accessible cost trial of one fresh repository. The local proof supports that step. It does not establish affordable operation, production readiness or an upgrade path for existing deployments.

This revision supersedes the [earlier response](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/checkpoint-response.md) and [assessment](https://github.com/sblack-usu/hydroshare/blob/f37c18e9e/docs/specs/architecture-checkpoint-assessment.md) for this decision. After Scott and Callie’s discussion the question is how cheaply an independent instance can operate. The earlier integration estimate and shared-cost allocation no longer apply. There is no existing system to adapt in this trial.

| Objective | Evidence and next decision |
| --- | --- |
| Separate scientific behavior | One codebase supports a generic archive by default and GeoTIFF extraction, display and facets by configuration. The generic image still contains raster libraries. Local identities, ACLs, scoped S3 access, metadata editing, sharing, search and mock publication work in the standalone proof. |
| Reduce idle cost | Test one Cloud Run entry point and a small always-on host for state and background work. [Illustrative estimates](../../infra/checkpoint/COST.md) are about **$62/month low** and **$252/month higher** in Iowa. Compare with the discussion targets of under $100 and around $300 using actual billing. No deployment or bill yet. |
| Differentiate protection | Independent metadata generations allow recovery tests. The minimum trial has one zonal data disk. Neither temperature tiers nor historical revisions provide a second copy. Use disposable data until backup and restore are proven. |

**Remaining effort:** provisionally **4–7 engineering days** after approval, plus a seven-day observation window and billing lag. [Acceptance and breakdown](architecture-checkpoint-assessment.md) separate the trial from hardening. Only approve a dedicated sandbox, region, named reviewers, spending envelope and shutdown date. No beta, federation, multi-tenancy, migration or real DOI registration.

**Decision gate:** retain HydroShare if reviewers can demonstrate valuable resource-scoped S3 workflows and configurable scientific behavior at a sustainable operating and maintenance cost. Otherwise compare a community-supported repository such as [Zenodo](https://about.zenodo.org/) on those same workflows, preservation, service constraints and staffing. No replacement decision has been made.

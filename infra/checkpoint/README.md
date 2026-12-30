# Minimum independent cloud trial

[Checkpoint](../../docs/specs/checkpoint-response.md) · [Costs and measurement](COST.md) · [Terraform](main.tf) · [VM startup](startup.sh.tftpl)

**Scientific trial deployed.** VM checks passed for pilot registration without email verification, existing Keycloak sign-in, callbacks, logout, account and grant preservation, workspace, discovery, two GeoTIFFs and all 16 example file checksums. DOI mode remains mock. Named-user browser verification and measured billing remain open. This is a short-lived internal evaluation using synthetic data. No production database, bucket, identity provider, existing state or import is required.

## Why a hybrid deployment

Cloud Run provides managed HTTPS and [IAP](https://docs.cloud.google.com/run/docs/securing/identity-aware-proxy-cloud-run) for named colleagues. The nginx ingress uses 0–2 instances with [Direct VPC](https://cloud.google.com/run/docs/configuring/vpc-direct-vpc) access to port 8000 on one Docker VM. Only the web Run subnet can reach port 8000. A separate subnet can reach the S3 proxy on port 9000. The VM has outbound Internet via an ephemeral external IPv4 and no external allow rule. Check organization and inherited firewall and IAM policies independently.

The [scientific stack](../vm/compose.yaml) runs the Vue/API, SQLite ACL, Keycloak with PostgreSQL, proxy, auth, Redis, Celery/hs_extract and Atlas Local on the VM. GCS holds files, metadata and pending work. Clients use the [signed S3 gateway](S3.md) or the IAP-protected web application.

## Operations

Use the [rehearsal and release checklist](../vm/README.md) and [storage recovery plan](VM-GCS.md). The current release targets the existing scientific installation and requires its database, identity volumes, secrets and pinned release artifacts. The historical [initial provisioning notes](https://github.com/sblack-usu/hydroshare/blob/f22677a9f/infra/checkpoint/README.md) and legacy bootstrap are retained for rollback. Do not use the old object store for a new cloud trial.

Validate with `terraform fmt -check`, `terraform validate` and `terraform test` in this directory. Keep plans, state, release bundles and credentials private. Review gateway exposure, IAM, bucket version retention, backup recovery, billing and disk thresholds before expanding access.

### RiverLab training data

The scientific trial has eight synthetic resources with two files each. Search for RiverLab to see seven under the reviewer account. The eighth is a negative access test. The Field crew and Snow survey groups have separate owners’ and members’ permissions. Mock DOI mode remains enabled and the examples are unpublished.

Search for OpenShelf to see six public examples with mock publication. New accounts can see those records without grants. Private RiverLab resources should stay hidden unless the current account has access.

The original [RiverLab](../../scripts/riverlab_trial.py) and [OpenShelf](../../scripts/discovery_trial.py) seeders and their private ledgers belong to the historical bootstrap. The GCS transfer preserves the existing resources in place. Do not rerun initialization, publish credentials or erase ledgers.

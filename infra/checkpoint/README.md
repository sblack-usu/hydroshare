# Minimum independent cloud trial

[Checkpoint](../../docs/specs/checkpoint-response.md) · [Costs and measurement](COST.md) · [Terraform](main.tf) · [VM startup](startup.sh.tftpl)

**Scientific trial deployed.** VM checks passed for pilot registration without email verification, existing Keycloak sign-in, callbacks, logout, account and grant preservation, workspace, discovery, two GeoTIFFs and all 16 example file checksums. DOI mode remains mock. Named-user browser verification and measured billing remain open. This is a short-lived internal evaluation using synthetic data. No production database, bucket, identity provider, existing state or import is required.

## Why a hybrid deployment

Cloud Run provides managed HTTPS and [IAP](https://docs.cloud.google.com/run/docs/securing/identity-aware-proxy-cloud-run) for named colleagues. The nginx ingress uses 0–2 instances with [Direct VPC](https://cloud.google.com/run/docs/configuring/vpc-direct-vpc) access to port 8000 on one Docker VM. Only the web Run subnet can reach port 8000. A separate subnet can reach the S3 proxy on port 9000. The VM has outbound Internet via an ephemeral external IPv4 and no external allow rule. Check organization and inherited firewall and IAM policies independently.

The [Compose overlay](cloud.yaml) keeps the actual Vue/API, SQLite ACL, proxy, auth, MinIO, Redis append-only queue, Celery/hs_extract and Atlas Local together. This avoids putting SQLite on network storage, relying on ephemeral container disks or breaking proxy conditional operations. The scientific trial enables [direct signed S3 access](S3.md) through a separate Cloud Run service. The browser and API remain behind IAP. GCS stores only the private release. Production GCS interoperability, Atlas hosting, off-host backups and worker pools need separate tests.

Adapted the Cloud Run v2 template, per-service accounts, private ranges egress, bucket and secret IAM patterns from [CUAHSI/platform-recipes at a6ca120](https://github.com/CUAHSI/platform-recipes/tree/a6ca120/hydroshare/infrastructure/cloud-native/module). Reusing the entire module would provision a different topology including Cloud SQL, Redis, load balancing and worker pools.

A reviewer must pass the organization IAP gate **and** authenticate with the trial Keycloak realm. IAP does not supply repository permissions. No anonymous invoker or default sample accounts. Mock DOI only. Public content is still inside IAP. Private proxy-to-VM traffic uses HTTP on this isolated VPC. No end-to-end application TLS on that hop. Confirm this is acceptable for test data. Request sizes are bounded by the edge and existing proxy (10 MiB per file). Do not use sensitive records. This is a single point of failure, with no HA, automatic container recovery guarantee or guaranteed event replay.

## Local checks without Google credentials

From the repository root with Docker, Node 24, npm, Terraform 1.9+ and a full git checkout:

```sh
git clone https://github.com/CUAHSI/keycloak-user-migration.git .lab-tls/migration
git -C .lab-tls/migration checkout --detach 70fdeaa2f64ec4ff57fc219bf898e07cdfb735af
sh infra/checkpoint/package.sh
cd infra/checkpoint
terraform init -backend=false
terraform fmt -check
terraform validate
terraform test
```

The packager uses a git tree allowlist and a clean Vue build. It never reads the local Compose environment. Build once per candidate and keep the exact oidc.tgz through plan review. Preserve release.tgz on the original deployment as a separate rollback object. Terraform addresses the private object by SHA-256. Four mock plan tests cover both profiles, IAP, scaling, network access, sizing, public grants and unsafe targets. No real project is contacted by the mock provider.

[Local smoke testing](../../tests/README.md#packaged-cloud-trial-on-loopback) used the packaged release with a disposable Compose project, prebuilt local images, private loopback binding, generated credentials and nginx with a test certificate. Chromium checked sample login denial, named reviewer login, create, pinned summary URLs, file round trip and indexed results in both profiles. This did not exercise GCE boot, amd64 image pulls, actual IAP forwarding, Google networking, availability or billing.

## Approval and operator checklist

1. Obtain approval for the specific dedicated nonproduction project and region, profile, Workspace reviewers, synthetic data, exposure model, owner, cost envelope and teardown date. Prefer a new empty project with no broad inherited IAP grants. Never reuse HydroShare development, beta or production state. Use a separate secured backend or isolated encrypted local state per project and profile.
2. After approval confirm billing export and alerts, quota, organization IAP configuration and service agent. Enable Compute, Run, IAM, IAP, Resource Manager, Secret Manager and Storage APIs. Check the Ubuntu 24.04 image, Docker Compose ≥2.24.4, supported Atlas Local, MinIO, Redis and nginx amd64 images, licensing and outbound pulls. The tested local images do not prove those registries are reachable. Pin reviewed releases before wider use.
3. Create one project-local Secret Manager secret outside Terraform. Supply a numbered JSON version with SIGN_KEY and STORE_KEY as two different random 48-character lower-case hex strings, plus users as a nonempty map of local account names to distinct high-entropy passwords of at least 24 characters. Never place the payload in tfvars, git, shell history or the startup script. Distribute personal passwords separately through approved secure channels. The VM service account reads only this secret and the release bucket. Bootstrap writes credentials to root-only /run and Docker receives service keys. Restrict host and Docker administration accordingly. Preserve storage and signing keys on redeployment. Keep the persistent Keycloak database and root-only identity directory with the repository disk. For urgent revocation remove IAP access and disable the local account.
4. Supply project, region, zone_suffix, profile (generic or scientific), size (low or higher), colleagues (individual organizational email strings), secret_id, secret_version and edge_image (docker.io/library/nginx@sha256 followed by a colon and the reviewed digest). Example values are in checkpoint.tftest.hcl and deliberately unsuitable for deployment. Check the domain and IAP service identity. With authorized ADC review a project-specific `terraform plan -out=trial.tfplan`. No automatic apply. Protect plans and state. Review changes and receive explicit approval before provisioning.
5. On a separately approved launch allow bootstrap to finish before inviting reviewers. Terraform completion alone does not signal application readiness. Check serial startup diagnostics without exposing secrets. Verify the Run URL rejects an unlisted identity, no direct VM inbound works, IAP preserves the Keycloak redirect, callback and logout, /api/config reports mock and the requested profile, and manifest URLs use the Run origin. Run the [acceptance checks](../../docs/specs/architecture-checkpoint-assessment.md). Verify reboot persistence, worker drain and a manual replay before measurement. A missed event can leave stale search or metadata until reconciled.
6. Revoke reviewers and stop compute at the agreed end. Plan cleanup explicitly. The data disk has prevent_destroy. Keep the same profile and state during review. Never remove the guard to force an unreviewed replacement. A retained disk, secret and objects can still incur charges. Approve any final disposal separately.

### Identity upgrade and recovery

[Keycloak](../keycloak/README.md) and its own PostgreSQL database run on the same VM via [identity.yaml](identity.yaml). The repository continues to use its existing SQLite volume. The public origin routes the river realm and static assets through IAP. No Keycloak administration route or SMTP service is exposed. Pilot registration permits unverified email. An email address cannot claim an existing account. Use the existing username and password at first login. Subsequent authentication uses Keycloak.

On an existing deployment, back up state, the current startup script and release before updating the edge and adding the new package. Reject a plan that replaces the VM. Review the rendered startup script, confirm the release hash, install it as instance metadata and stop/start the same VM. Check for `Scientific identity services ready` and a clean subsequent plan. First boot backs up the original repository database under /srv/checkpoint/identity and tests a single synthetic signup. Keep this directory private.

To revert the trial, preserve later writes and both databases. Stop the front, keycloak and identity-db containers before the former API reclaims port 8000. Restore the saved pre-upgrade startup script (including the RiverLab account hook) and matching ingress configuration, retaining IAP. Restart and verify the original login, grants and checksums. New realm-only accounts will lose sign-in during rollback. Never restore an old database over newer files without reconciliation.

### RiverLab training data

The scientific trial has eight synthetic resources with two files each. Search for RiverLab to see seven under the reviewer account. The eighth is a negative access test. The Field crew and Snow survey groups have separate owners’ and members’ permissions. Mock DOI mode remains enabled and the examples are unpublished.

The [one-time loader](../../scripts/riverlab_trial.py) runs inside the initialize container after the API is ready. It expects an existing reviewer and three dedicated fictional accounts. The restricted account file on the persistent disk keeps only those three randomly generated demo credentials available across restarts. No IAP grant accompanies them. An ordinary boot never runs the loader. Do not delete its ID ledger in the database volume or retry a partially created item without checking the recorded IDs first.

The pre-seed SQLite backup is in the root-only riverlab directory on the repository disk. Preserve subsequent writes and object versions. Reverting the account hook deactivates the synthetic users at next initialization. A database restore alone would leave derived search and storage inconsistent, so reconcile by ledger and preserve later work before any rollback.

### OpenShelf public examples

Search Discover for **OpenShelf**. The six synthetic examples cover elevation, snowpack, streamflow, cactus flowering, cycling and astronomy from 2019 through 2024. Each includes a README and a nested data file. Filtering for GeoTIFF leaves two grids. Public access stays inside IAP. The SQLite profile exposes publication as the public-read switch, so all six use immutable mock publication. A new user sees them in Discover without membership or an entry in My Resources.

The [loader](../../scripts/discovery_trial.py) uses the fictional demo_fern account and a fresh Keycloak reader through the private VM ingress. Run only on an approved scientific test instance with the RiverLab accounts, persistent /db volume and mock DOI mode. From the matching checkout, generate the stdin program with `bash scripts/discovery_trial.sh`. This reuses the [login helper](smoke.py) and [GeoTIFF generator](../../scripts/riverlab_trial.py) without bundling any credentials. At the configured VM release directory, pipe that program to the same Compose environment as [identity startup](identity-start.sh) using `compose run --rm --no-deps -T initialize python -`. Use a single operator and wait for OpenShelf complete.

The private /db/openshelf-1.json ledger contains IDs and a randomly generated synthetic reader password. Never print or commit it. Reruns check the same IDs and bytes. If a creation is marked pending, reconcile the owner's existing draft and ID before retrying. Do not erase the ledger. The loader does not grant access to existing resources. A negative check expects the original eight RiverLab records to remain private to their collaborators.

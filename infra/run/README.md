# Scientific Cloud Run staging candidate

**Plan only.** Separate Terraform root for `hs-science-next` in `cuahsi-workflows`, us-central1. No customer VM, standalone disk, Cloud Run Job, MinIO service or dependency on the running hybrid trial. Nothing here imports or changes its state. [Cost model](https://github.com/sblack-usu/hydroshare/blob/f22677a9f/infra/checkpoint/COST.md#cloud-run-candidate) exceeds the review threshold. The current [web](https://hs-check-scientific-tewbhhaicq-uc.a.run.app/) and [S3](https://hs-check-scientific-s3-tewbhhaicq-uc.a.run.app/) URLs remain on the original deployment.

## Local exercise

Use a clean checkout with Docker Compose, Node 24, npm, Python and Git. The build pins the existing Keycloak provider source. For browser testing install the test dependencies in tests/ui and set HEADLESS_CHROME to a local Chromium executable.

```sh
sh infra/run/build.sh
sh infra/run/test.sh
# After review, stop only this stack, retaining its volumes
docker compose -f infra/run/compose.yaml stop
```

Use https://127.0.0.1:19880/ with the local development certificate. The isolated S3 edge uses 19881. The script creates random local secrets and synthetic registrations only. Local TLS and the fake GCS server replace the cloud ingress and storage. The smoke client uses the internal nginx hop for OIDC and the local TLS edge for boto3. The browser exercises the HTTPS entry. The separate local Compose project has a PostgreSQL database per application, Redis, Atlas Local and an emulator. It does not emulate IAP, private networking, IAM, real GCS retention or billing.

Verified locally with the scientific profile

- Six generation and mock DOI unit tests. Browser signup, application session and logout. Authentication via the Keycloak realm with no outbound mail.
- Worker stopped during resource creation and file upload. Path-style SigV4, georeferenced TIFF bytes, scoped listing, conditional collision, API download, live share and revocation with the same key. After restart, canonical JSON-LD, GeoTIFF metadata and ACL-filtered Atlas search. Authored edit, stale ETag denial and mock publication freeze.
- Synthetic overwrite before consumption, forced index failure after promotion, duplicate replay without a second promotion, removal and reindex. Failure injection runs only against a new disposable resource in the emulator.

## Service contract

- Web runs Vue/API with private loopback proxy and authorization listeners plus a Keycloak sidecar. IAP restricts access to the existing reviewer. The nginx filter forwards only application/realm cookies and strips IAP identity headers. Keycloak 26 stores online sessions in PostgreSQL. Its local cache is single-instance. Scale to zero may interrupt unfinished login, and Redis loss requires a new app session. Verify cold login and logout across revision changes. Registration has optional email verification, reserved-name controls and no email-based legacy link.
- Separate S3 service exposes only the signed data routes using the [existing client contract](../checkpoint/S3.md). Use the candidate service URL once approved. No bucket credentials. Existing gateway limits of 10 MiB per PUT and create-only data apply. No multipart, presigned URLs or large transfer claims. The managed adapter uses ADC, opaque generation-based ETags and GCS preconditions. Never send the old ETag to the new backend. A signed range reads the full small object internally.
- Versioned GCS data and metadata buckets and a private pending bucket. Only sanctioned proxy mutations and lifecycle operations schedule work. Out-of-band bucket writes are unsupported. The proxy rechecks authorization and freeze under the PostgreSQL resource lock, writes a per-path intent before changing the object, and applies generation preconditions. Failed operations can leave a harmless recheck. Publication writes its intent under the database transaction. No direct GCS event subscription is required.
- The FIMBox dev worker pattern (terraform/cloudrun_worker.tf at d76ca4f) supplies the manually scaled pool and Redis broker. The existing HydroShare extract and s3_events queues share one Celery solo process. Beat scans pending objects every 30 seconds, with expiring Redis dispatch suppression. The same row lock serializes processing. Work reads the latest object generation or absence, coalescing superseded events. A batch fingerprint covers paths, object and intent generations and lifecycle. After conditional canonical promotion a matching retry reconstructs the Atlas projection. Only then are intents conditionally deleted. Redis loss or a crashed consumer can delay delivery through the 120-second suppression window. Processing is at least once. A crash partway through clearing multiple markers can produce another equivalent generation. Long batches hold the row lock. Poison inputs need alerts and operator repair. Test real storage faults, partial cleanup and worker overlap before scaling.
- Each service has max one instance, four concurrent requests and four AnyIO thread tokens per Python process. Budget for up to 3×4 repository connections for web, 2×4 for S3, one worker and five Keycloak connections, **26** total at nominal maximum. Two overlapping revisions could require **52** plus administrative headroom. Check SHOW max_connections and observed pool use, enforce SQL role limits and drain revisions if necessary. A shared-core fit has not been demonstrated. Cloud SQL's managed SSD is included separately.

## Plan and approval gates

```sh
cd infra/run
umask 077
export TF_VAR_reviewer='sblack@cuahsi.org'
terraform init -backend=false
terraform fmt -check
terraform validate
terraform plan -input=false -out=.terraform/native.plan
terraform show -json .terraform/native.plan | python3 audit.py
terraform plan -input=false -var=larger=true -out=.terraform/higher.plan
terraform show -json .terraform/higher.plan | python3 audit.py
python3 estimate.py
```

Both credentialed plans passed with 52 creates, zero updates and zero deletes. The checks cover both services, IAP/S3 ingress flags, manual pool count, private SQL, bucket protection and allowed network resources. Plans do not check quotas, image existence, database roles, Atlas eligibility or the ability to apply. Do not publish state or binary plans. The Redis AUTH value can be present in state.

1. Obtain approval for incremental spending and overlap, Atlas provider/region, private network and service accounts, SQL Admin API and the additional signed endpoint. No additional IAP reviewers. Use a restricted encrypted state backend and a new plan. Review request-log retention for OIDC callback parameters. Confirm CIDRs, private service access, Direct VPC capacity, geographic policies and worker quotas.
2. Bootstrap foundations separately before provisioning services. Publish linux/amd64 builds of hs-next-app and hs-next-id under unique immutable tags in the new registry. Set images.app and images.identity accordingly. Do not apply the initial plan as a single operation. It references images and first secret versions that do not yet exist.
3. On an approved private administration path initialize **empty** databases only. Create separate non-admin repository and identity owner roles with distinct passwords, revoke PUBLIC connect and cross-database access, enable hstore and initialize repository_api/native.sql with repository ownership. Keycloak initializes identity. Require encrypted SQL. Basic Redis uses private networking and AUTH. Review transit encryption requirements before deployment. Populate version 1 of the seven Secret Manager entries outside state using the names in services.tf. Use a new signing key for synthetic staging only. Use the assigned static NAT IP as the only Atlas allowlist entry, TLS and least-privilege access to repository.discovery. Create fuzzy_search from hs_discover/search_indexes/fuzzy_search.json with an administrative identity. Verify Flex supports the index, facets and queries before accepting this cost.
4. Replan and review services. Confirm the configured origin matches the actual Run URL including realm redirects and immutable snapshot links. Validate IAP denial, OIDC callback, persistent sessions, scoped S3 and ACL denials, request signing, anonymous failures, synthetic queue loss, recovery and Atlas consistency. Recheck the generated SDK and notebook only with an approved programmatic IAP flow. No cloud acceptance has run for this candidate.

## Separate cutover decision

The hybrid pilot still has SQLite repository records and a PostgreSQL identity database. The native PostgreSQL legacy-schema proof does not cover the pilot's SQLite rows. Automatic approval review previously rejected converting those records because of account preservation and scope concerns. No importer or production migration is included. Obtain separate authorization for a snapshot, account-preserving mapping and restore rehearsal before touching pilot data.

Inventory all accounts including user-created ones, Keycloak subjects, PKs, ACLs, groups, resource IDs, URLs, lifecycle, DOIs, versions, immutable source links, file identities and checksums. Rehearse on approved copies. Compare all grants, denied reads, content digests and retained generations, rebuild Atlas and test fresh credentials. Preserve credential material only by an approved secure transfer. Freeze writes for final deltas, drain queues and validate counts again. Keep the current service URLs by switching their revisions only in a separately reviewed change with a single state owner. Avoid relinking historical snapshots to temporary staging hosts. Keep the original services, databases and object history intact. Roll back before accepting writes by restoring the previous revisions. After writes, freeze and reconcile deltas before reverting. No switch or retirement until the restore and comparison pass.

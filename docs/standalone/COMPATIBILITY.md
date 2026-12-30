# Native HydroShare PostgreSQL proof

The PostgreSQL overlay uses physical HydroShare tables directly. URL and S3 identifiers remain 32-character short IDs. Django joins grants by integer key. No views, row translation, import, background conversion or database migration runs against an existing repository. The original [read-only bridge experiment](https://github.com/sblack-usu/hydroshare/blob/feb2498ae/docs/standalone/COMPATIBILITY.md) is historical. The running cloud trial and populated local demo still use their original SQLite volumes.

## What stays in place

[Source revision](https://github.com/hydroshare/hydroshare/tree/4d2ac28c4) · [retained DDL](../../repository_api/native.sql) · [models](../../hs_access_control/models.py) · [identity allocation](../../repository_api/native.py)

| Physical tables | Native behavior |
|---|---|
| pages_page, hs_core_genericresource | Page id = page_ptr_id. Preserve short_id and 128-character DOI column. New rows get a neutral page title and slug based on the ID, empty required content and hstores, creator and user keys. Descriptive records remain in object storage. |
| hs_access_control_resourceaccess | One-to-one integer resource_id. Active gates lookup. Public and private links allow read. Discoverable alone admits search but grants no object access. Immutable and published block proxy writes. Mock publication reserves the DOI, then commits DOI and publication flags together. |
| hs_access_control_userresourceprivilege, hs_access_control_groupresourceprivilege | Join on resource_id. Preserve grantor, start and exhibit. Strongest explicit or active-group permission wins. Non-owner delegation requires shareable. |
| hs_access_control_groupaccess, hs_access_control_usergroupprivilege, hs_access_control_groupmembershiprequest | Keep policies, roles, request or invitation IDs and membership on existing group and user keys. |
| auth_user, auth_group, auth_user_groups, auth_group_permissions | Keep hashes and flags. Password validation has no automatic rehash writes. Django group cleanup traverses both framework join tables. |

## Reproduce on disposable local volumes

Use a separate clean checkout with the frontend built and the usual local random SIGN_KEY, STORE_KEY and BOB in .env. Choose unused loopback ports. These fixture commands insert synthetic rows and require a fresh isolated project. Never attach real volumes.

```sh
export COMPOSE_PROJECT_NAME=hs-native-proof-76 REPO_PORT=19480 REPO_S3_PORT=19481 SNAPSHOT_PORT=19482
export PROFILE=scientific DOI_MODE=mock COMPOSE_FILE=compose.yaml:compose.native.yaml
export PG_KEY="$(openssl rand -hex 32)"
docker compose up -d --build
# Once /api/config responds, with HEADLESS_CHROME and test dependencies installed
sh tests/check.sh
sh tests/compat/run.sh
```

[Generator](../../tests/compat/schema.py) extracts an allowlist from the historical development SQL at the pinned revision. Compare the resulting fresh schema byte-for-byte before running the [fixture](../../tests/compat/prove.py). Only Docker's empty-volume initialization executes DDL. Existing user rows suppress demo seeding. Use a fixed private PG_KEY for restarts.

## Observed results

PostgreSQL 16, 12 public tables and zero views. Synthetic pages 701–705, seven users, two groups, overlapping grants and a 98-character DOI exercised the live API. Reads and a share/revoke round trip preserved the table checksum. After a new resource and mock publication, hashing the original keys still gave the same digest. The generic run produced `e772231f56e2ad4b71a142600db64f7b0a2f2c1a2b28b4d414a23ee4b87396f1`. Generated timestamps and hashes vary per run. A rolled-back test also checked later required columns, private links, inactive and ambiguous IDs.

The scientific suite passed S3 signature, ETag, revocation, group, browser, raster, provenance and mock publication tests. Re-running initialization preserved the scientific row dump checksum. Generic acceptance and the Discover/landing-page browser test passed separately. All browser results here are local.

## Limits before any production decision

The historical development dump predates the Python model at the same commit. Check the deployed schema, sequences, constraints, required site ID, reviews, quota ownership, extra resource fields, authentication backends and supported password hashes with separate read-only approval. The insert path recognizes optional cached_metadata, quota_holder_id, spam_allowlisted and review_pending. Upstream review freezes via immutable. No review workflow or quota accounting runs here. Agreement-required data downloads fail closed pending an acceptance workflow. The local visitor name is reserved. The isolated DDL includes only in-scope foreign keys, not dependencies on sites, content types or framework permission records. The test database uses a local bootstrap role. Scope a separate application role before shared use.

Keep legacy columns even when unused. Dropping obsolete tables alone is a goal subject to the dependency audit. The proof does not establish that every deployed constraint permits it. No production schema, records or objects were accessed. Object metadata backfill and Atlas indexing remain separate work.

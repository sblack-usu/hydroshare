# Architecture checkpoint · demo/standalone-repository

## Decision and scope

Can an archive-only instance and a discipline-adjacent instance use one repository, with scoped S3 and configurable content types valuable enough to justify maintaining HydroShare? Compare the cost of adding another real type, operating the services and supporting ACL clients against those benefits. If the benefits fall short, evaluate community-supported alternatives such as Zenodo against the same workload and access requirements. No replacement decision or new engineering estimate follows from this proof. The prior 15–25 engineer-week estimate covered a different demo.

Fresh databases only. There is no legacy migration, upstream instance, federation, OIDC or production DOI endpoint. The starting point is fork develop 4d2ac28c4. The Compose pilot at 45bf0c641 supplied patterns for conditional requests, jobs, initialization and the in-memory raster reader.

## Dependency inventory and measured reduction

Tracing Python imports of hs_core, hs_composite_resource and hs_file_types found 51 files in hs_access_control, 13 in hs_rest_api, five in hs_rest_api2 and seven in django_s3. The old S3 auth SQL joined hs_core_genericresource and theme quota data. The previous event task imported resource-file linking and ORM metadata code. The standalone runtime has none of those imports.

| Area | Disposition |
| --- | --- |
| Django | Keep auth, framework contenttypes and the user and group resource subset of hs_access_control. Retain privilege codes, get_privilege and grantor, membership and resource relationships. BaseResource has only short_id, published and doi. SQLite and syncdb support this single-host demo. |
| Removed paths | Delete hs_core, descriptive ORM, hs_file_types, composite aggregations, collection, tools, ODM2, old REST routers, communities and group administration, theme, legacy storage and deployment scripts. Remove obsolete migrations, SQL snapshot and tests that require those apps. |
| Storage | Keep hs_s3_proxy and hs_s3_auth SigV4 verification and event router. Replace external SQL and cached policy with live local user and group grants. Use separate data and metadata buckets in private MinIO. |
| Processing | Keep Redis, Celery app and task names, hs_extract MediaObject builder, raster adapter, cloud-native schema classes and Atlas fuzzy_search index. Remove old content-type dispatch and ORM event tasks. |
| Browser | Reuse Mauriel’s 6016-dedicated-landing-page components at 670ce676d for Save and File URL, adapting the latter for local access. Restore discovery-atlas/frontend from 45bf0c641 including the responsive landing page, author card, table of contents, CzForm, CzFileExplorer, Leaflet and Discover. Connect the Vue routes to local session, proxy-backed metadata and live ACL endpoints. |

Against 4d2ac28c4 the branch removed 2,071 tracked files and added 85. Python files fell from 940 to 66. Git reports 169,235 Python lines deleted and 4,863 added, including tests and migrations. The whole diff includes generated files, vendored assets and fixtures. Reproduce with `git diff --shortstat 4d2ac28c4 HEAD -- '*.py'` and `git diff --name-only --diff-filter=D 4d2ac28c4 HEAD | wc -l`.

The previous checked-in pg.development.sql defines 206 tables, 122 prefixed hs_. Of these, 92 are in core (22), file types (43), tools (24), collection (2) and ODM2 (1). Fresh Django introspection returned 15 tables, eight framework tables and seven application tables (BaseResource, UserResourcePrivilege, GroupAccess, UserGroupPrivilege, GroupResourcePrivilege, GroupPolicy and GroupMembershipRequest). No legacy core, file-type or aggregation tables exist. These baselines compare a historical SQL artifact with the running demo. The group extension adds only two tables to existing demo volumes. Recheck with `docker compose exec api python -c 'import db; from django.db import connection; print(connection.introspection.table_names())'`.

Worker direct Python requirements dropped from 29 distinct requirement strings in the old hs_extract manifest to seven in runtime/worker.Dockerfile. This counts extras separately and excludes transitive libraries. For example xarray, netCDF4, h5py, zarr and s3fs are no longer requested. Both profiles use the same image, including raster dependencies. The API uses Django, FastAPI, Uvicorn, boto3, pymongo, Celery/Redis and httpx. Separate proxy dependencies include fastjsonschema. No measured image or operational savings are claimed.

## Authority and compatibility

- POST /api/resources allocates a local UUID and owner. The wrapper signs requests for the current caller. It has no MinIO key. The proxy validates signatures and calls auth for current rights on each operation. POST /api/resources/{pk}/credentials returns a 15-minute key restricted to that UUID. Use path-style SigV4, us-east-1 and conditional writes as in scoped_test.py.
- GET /api/resources/{pk}/authored reads repo-metadata/{pk}/.hsmetadata/user_metadata.json. PUT replaces the object with the quoted If-Match ETag. A stale edit returns 412. The resource edit JSON schema drives OpenAPI, API validation, form limits and direct proxy validation. GET /api/resources/{pk}/metadata returns the derived .hsjsonld/dataset_metadata.json in the same prefix. The canonical key is read-only for clients.
- File paths and conditional operations follow the [API inventory](API.md). Authored JSON is limited to 64 KiB.
- A 202 means storage accepted the write. The auth event router enqueues extraction after proxy acceptance. The single worker writes extracted fragments, rereads authored fields, merges a schema.org Dataset and replaces the Atlas projection. During processing a GET may return the previous record or 404. Discover checks the live database before returning each hit, including text and GeoTIFF queries.
- Legacy descriptive HSAPI endpoints are gone. The resource access routes below use the same live privilege calculation as S3 and Discover.

## Access compatibility

The baseline handlers were hs_core/views/resource_access_api.py, hs_rest_api/views/resource_share.py and hs_rest_api2/views/metadata.py at 4d2ac28c4. The relationship fields and unique pairs come from hs_access_control/models/privilege.py. GroupAccess retains the group and active flag. Effective privilege follows models/resource.py and sharing checks follow models/user.py.

| Route | Behavior |
| --- | --- |
| GET /api/resources/{pk}/access/ | Return users and groups with grantor and privilege. Owners see all grants. Other local readers see their own direct grants and memberships. |
| PUT or DELETE /api/resources/{pk}/access/ | Specify one of user_id and group_id, in JSON with privilege 1–4 for PUT or in the query for DELETE. Return 202. Requires at least edit. |
| POST /api/resources/{pk}/share/{privilege}/user/{user_id}/ | Accept owner, edit, view or none. Resolve numeric ID, username or unambiguous email. Return 204. |
| POST /api/resources/{pk}/share/{privilege}/group/{group_id}/ | Resolve a group name before numeric ID. Active membership required to grant, except for administrators. Groups cannot own resources. Use none to revoke. Return 204. |
| GET /api/resources/{pk}/permission | Return strongest direct or active-group privilege. Published resources allow public view. Editors become viewers on publication. |

Local groups researchers (asdf and bob), alice-team and bob-team are seeded once. Membership conveys the group's resource grant regardless of membership rank. On private resources the share routes permit sharing up to the caller's level. Owners manage other grants. Deleting one grant leaves independent access intact. A non-owner cannot promote their own group-derived rights to a persistent direct grant.

Differences include local UUIDs in resource fields, HTTP Basic, JSON writes, FastAPI validation errors and idempotent repeat owner grants. The original owner stands in for the protected quota holder. This demo uses the shareable default, restricts published ACL changes to owners and treats PUT code 4 as revocation. There is no quota, provenance, private link, invitation, community, group administration or legacy service-account API.

## DOI deposits

runtime/doi.py adapts get_datacite_deposit_json in hs_core/models.py and deposit_res_metadata_with_datacite in hs_core/hydroshare/resource.py. It builds a kernel-4 Dataset deposit from canonical JSON-LD, with creator, title, publication year, publisher, subject terms, abstract, landing URL and a deterministic hs.{id}-test suffix. Only the mock permits a fallback creator. The wrapper reserves publication in the DOI field, so new S3 writes fail while the owner checks the canonical record against authored fields. A successful creation requires HTTP 201, a matching identifier and findable state. Only then does the resource become public. Repeating publication queues a refresh without another deposit. Unconfirmed deposits remain private and write-locked with doi=pending. They require manual reconciliation. No automated provider lookup or retry is available.

Default DOI_MODE=mock uses an in-memory HTTP transport and a local mock identifier. The only alternative is test. The endpoint is fixed to https://api.test.datacite.org/dois from the original test settings. Redirects and environment proxy discovery are disabled. A separately authorized sandbox run would require DATACITE_TEST_REPOSITORY, DATACITE_TEST_PASSWORD, DATACITE_TEST_PREFIX, DATACITE_TEST_PUBLISHER, DATACITE_TEST_LANDING (an HTTPS base for the test UI) and an authored creator. Use only dedicated test values. Test mode would send metadata and register a sandbox record. No provider was contacted. The limited mapping omits richer author IDs, affiliations, funders, licenses and related identifiers.

## Configuring content

runtime/settings.py defines CATALOG, PROFILES and the editable schema. /api/config exposes enabled types. Generic always extracts file facts and SHA-256. Scientific additionally processes .tif and .tiff with hs_extract, shows dimensions and enables a GeoTIFF Discover filter. A failed raster parse leaves a generic file with an error description.

For another type add its schema and extension mapping to the catalog, select it per profile and test both states. Add a parser for byte-derived facts, project searchable fields and wire any specialized form or visualization to enabled types. The current form uses the resource edit schema with explicit sections and the worker has a GeoTIFF-specific dispatch. Arbitrary schema plug-ins are future work. Schemas express fields and constraints. They cannot alone implement parsing, multi-file grouping, map previews, ACL policy, publication, collection membership and cycle checks, or web-app launch and credential delegation. Collections and web-app connectors remain unsupported.

## Discover and resource views

The root Vue route uses /api/discover/ for search, suggestions and facets. Atlas Search matches terms against title, description, keywords, people, funders, filenames and content types. Every request scopes MongoDB results to resource IDs from current published, direct and active group access before pagination, suggestions or counts. The search projection may lag writes. The local ID list and offset pagination need a different strategy at scale.

All eight Discover filters remain. Subject keywords, author or contributor, funder, temporal coverage, content type, availability, creation year and publication year use the standalone projection. Coverage must fit inside the requested years. File applies in both profiles and GeoTIFF only in scientific. Availability supports Private and Published. The API also filters on modification year, grant name and file name. Sort by relevance, title, first author, creation, modification or publication date. No usage tracking for view-count sort, distinct public-unpublished or discoverable-only states, provider or collection membership filters, or disabled format facets.

Open /resource-v2/{id} for the responsive record. The resource edit schema supplies the form and API contract. The view includes authors, contributors, abstract, keywords, funding, related resources, additional properties, temporal and spatial coverage, file access and extracted facts. The offline Leaflet grid has no external basemap. Scientific can display the first WGS84 raster footprint when authored coverage is absent, plus band, dimension and extent details. Projected rasters are not reprojected. Account profiles, version histories, usage statistics, legacy aggregations and remote repository actions are outside this demo.

## Evidence and remaining risks

Both profiles passed acceptance.py, scoped_test.py and headless Chromium on fresh profile volumes. The checks covered the OpenAPI paths, creation, validation, conditional edits, upload and byte download, extraction, direct S3 scope across two resources, revocation with a previously issued key, Atlas text and profile filtering, mock DOI, anonymous access and write freeze. Chromium checks on the restored pages cover sign-in, type and keyword filtering, map, metadata editing with preservation of funding and relations, upload, file URL dialog and sharing. Publication and the write freeze are tested via API. Group checks covered name and numeric addressing, visibility, membership deactivation, combined direct and group privileges, previously issued S3 keys and the publication freeze. The local DataCite contract tests checked headers, payload, malformed responses, wrong identifiers, status codes, timeouts and redirects. An injected failure stayed private and locked and a repeated request did not submit again. The retained proxy and schema suite at the first milestone passed 73 tests on Python 3.11 with 60 warnings. Python 3.10 lacks asyncio.timeout used by the proxy.

Before broader use, add durable event reconciliation, orphan cleanup after ambiguous creation, indexing recovery and scalable authorization. Coordinate in-flight writes with publication, verify extraction completeness, add migrations, test concurrent workers and harden credentials, TLS, CSRF, file parsing and service isolation. The local worker and proxy have broad storage credentials. The current demo trusts its Docker network. No load, failure recovery, accessibility, production security or DOI provider testing was done.

## Cloud Run design to validate

Package static Vue assets with the API. Run request-driven API, proxy and internal auth with minimum instances zero, capped concurrency and private service identity. Replace SQLite with a small managed PostgreSQL database and MinIO with S3-compatible storage after checking SigV4 and conditional-write semantics. Keep Atlas Search. A polling Celery worker needs continuous CPU and Redis. Price that baseline separately against a queue-triggered Cloud Run Job adapter with bounded batches and idempotent replay. The latter needs implementation.

Measure idle and active hours, job seconds, extraction memory, DB connections, Redis and Atlas minimums, object count, storage, networking, egress and logs using archive-only and scientific workloads. Validate the illustrative under-$100/month low-use and roughly $300/month higher-use targets against observed traffic and current quotes before choosing a topology. No cloud resources were provisioned.

## Sharing and collaboration

Manage access adapts Mauriel’s cd.manage-access.vue from 670ce676d. The table, grant form, role menus, confirmations and styling use local identities and existing /api/resources/{pk}/access/ and share routes. /api/resources/{pk}/access/?include_targets=true supplies display names and eligible groups. The dialog protects the original owner and shows published grants read-only. Existing owner ACL APIs retain their behavior after publication. Quota transfer, invitations, private links, undo history and separate sharing flags require unavailable backend features.

The upstream my-resources.html, my-resources-facets.html, my-resources-trows.html and collaborate.html are Django templates. Their layout, roles, column choices, navigation and original group icon are adapted to Vue. /my-resources/ filters explicit grants by ownership and effective role. /collaborate/ shows the active local directory, direct shares between accounts, the viewer’s active groups, member roles and group resources. Other members’ private grants are excluded. /api/my-resources supplies relationships. Titles, people, dates and file counts come from canonical S3 through the metadata wrapper. Refresh re-reads documents. Visible tabs poll grants every three seconds and on focus. This demo reads all matching documents and needs pagination at scale. No communities, favorites, labels, activity history or bulk actions.

Run HEADLESS_CHROME=/path/to/chromium node ui/access.mjs with the demo environment. This creates a synthetic record, changes Bob’s direct and group access, checks both pages in independent browser sessions and verifies revocation.

## Per-file generations

This slice follows [metadata-generations.md](https://github.com/sblack-usu/hydroshare/blob/spec/file-based-metadata/docs/specs/metadata-generations.md). In scientific, open the GeoTIFF disclosure and Edit GeoTIFF metadata. CZNet renders the same RasterEdits contract validated at the API and signed S3 proxy. Edit a dataset title or description, the first band name or unit, add keywords, suppress extracted keywords or clear optional inherited values. Blank values revert to extraction. Reset overrides and save to return all fields to extraction. File identity, measured statistics, location, dimensions, checksum, access, provenance and publication remain service-controlled.

GET /api/config returns fileSchemas.GeoTIFF in scientific. GET and PUT /api/resources/{pk}/file-metadata-overrides/{name} use .hsmetadata/files/{scope}/user_metadata.json. The scope is SHA-256 of the exact resource-relative data/contents/ path. An absent override returns 204 without an ETag. Create with If-None-Match * after 204, then replace with the quoted If-Match ETag. A 412 requires reload. The proxy dispatches accepted edits through the existing event queue. The worker reads the raw extracted fragment and separate user and system inputs. It preserves the raw values through re-extraction and recomputes selected values. The existing Discover filters remain unchanged. New per-file overrides are excluded from the Atlas projection.

Canonical JSON-LD links the merge and manifest through PROV-O and hs terms. hs:sources carries selected value references. Editors and owners can follow the protected generation link for snapshots, actor receipts where available, superseded values and merge policy. Source identities use scope and content hashes. Keywords use normalized keys and retain all contributing links. Service-written system_metadata.json is separate at each scope. The worker retains verified dataset and manifest objects under immutable generation keys, rechecks input ETags and conditionally replaces the canonical object containing the current manifest reference. Protected detail uses current permissions. Published public readers cannot retrieve that detail.

Limits include one worker, no distributed leases or durable outbox, no object-lock retention, no historical ACL snapshots, no package environment archive or automatic schema upgrades. Input snapshots retain normalized JSON and source hashes for completed merges. Fast successive writes can coalesce. Identical content can share an actor receipt, so this is not an audit ledger. Older resources acquire provenance on the next successful merge. File scope covers one GeoTIFF and the first band's editable labels. Extraction and system subtrees can have a single source entry for a whole object. This is not a complete field registry.

Run the scientific tests with HEADLESS_CHROME=/path/to/chromium python3 raster_test.py and docker compose exec -T worker python runtime/test_generations.py. The browser test creates and mock-publishes a synthetic resource. It also requeues extraction, inspects protected snapshots, checks stale writes and tests reset, access and publication. Unit probes exercise keyword merging, suppression, missing input and failed output verification.


## File browser

The landing page adapts the dedicated landing branch's CzFileExplorer integration and HsUppy picker at 670ce676d using published CZNet Vue Core 0.4.0. Select up to 50 local files in Uppy. Each upload is buffered and limited to 10 MiB. Navigate folders, download, copy, move, rename and delete within one resource. The tree comes from canonical hasPart. Empty folders are temporary until populated.

Nested names map to data/contents/ within the resource. The API reads through the signed proxy and creates the destination through that same proxy. A move deletes the matched source after creation. Operations across objects and batches are not atomic. Inspect both paths after an interrupted transfer. A matching authored GeoTIFF sidecar is copied without overwriting an existing destination sidecar. Old path overrides remain after moves or deletion and can apply again if that path is reused. Raw S3 clients do not provide move intent. Extraction and search refresh asynchronously.

The local MinIO image ignored If-Match on direct DELETE in a synthetic test. The single-process gateway serializes file changes and checks the backend ETag after authorization before forwarding a signed conditional delete. scoped_test.py verifies 412 and unchanged bytes. Multiple processes or out-of-band writes need storage-native conditional deletion or distributed coordination.

No in-place file replacement, persistent empty folders, multipart resume, remote Companion or Google Drive import, web references, server archive extraction, folder or whole-resource ZIP, or BagIt export. This local integration does not claim compatibility with the unpublished sibling component checkout.


## Collaborate groups

At 4d2ac28c4 the user and group ACL models, groups-nav.html, find-groups.html, my-groups.html, group.html, group-members.html and create-group-modal.html define the source behavior. The standalone Vue page adapts their navigation, privacy choices, create form and membership actions. Those Django templates depend on the old profile and community context. GroupMembershipRequest is taken from models/group.py. GroupPolicy keeps the needed GroupAccess flags and text in a one-to-one extension so existing volumes need no column rewrites. GroupAccess.active and UserGroupPrivilege remain authoritative. Existing groups without settings default to private. Initialization adds the tables through migrate --run-syncdb.

Local users can search, create and join groups. Public shows membership, discoverable hides the roster and private requires membership or an outstanding invitation. Owners edit enrollment, require an explanation, invite, decide applications, assign roles and remove members. Only invitees accept invitations. With sharing enabled a Manager (CHANGE) can promote a Member (VIEW) to Manager or step down. The upstream user.py create_group_membership_request and act_on_group_membership_request require ownership for inviting and approving, even where group-members.html displays editor controls. Owners cannot demote or remove the last active owner. Leaving or removal immediately removes derived access except where another grant or publication still allows it. A resource owner can still revoke a grant after leaving.

Local differences include explicit manager controls, one outstanding application or invitation per target, no unauthenticated directory, external mail, profile photos, contact links, communities, group deletion or historical undo. Invitations and requests appear in Find Groups. Reopen details to refresh another user's changes. Only use automatic joining when all local accounts may receive the group's resource grants.

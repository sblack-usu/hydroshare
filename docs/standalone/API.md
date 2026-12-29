# Standalone API inventory

At 3e24e65be Swagger listed 21 paths and 26 method/path pairs. The cleanup at bbb7084a2 left 16 paths and 23 operations across seven groups. The membership workflows add five paths and eight operations, giving 21 paths and 31 operations in eight groups. Snapshot reads add four paths for **25 paths and 35 operations**. Five GET routes were consolidated and two file operations were added. Each Discover operation selector counts as part of one parameterized path.

Use /docs for examples and /openapi.json for the generated contract. All application operations start with /api. In the table, R expands to /api/resources/{pk}. Keep trailing slashes where shown.

| Path | Methods | Caller and reason to keep |
|---|---|---|
| /api/config | GET | App, Discover and landing page. Enabled types, form schemas and DOI mode. |
| /api/session | GET | App and private links. Check identity or challenge with require=true. |
| /api/resources | POST | Create dialog. Allocate a private resource and submit initial metadata. |
| /api/my-resources | GET | My Resources and Collaborate. Local grants, groups and visible relationships. |
| R/metadata | GET | Compatible full metadata including hasPart and extracted fields. Optional generation. |
| R/summary | GET | Landing and workspace. Small Dataset with pinned inventory links. |
| R/inventory/{kind} | GET | Resolve files, types or export graphs at a generation. See [resolution](INVENTORIES.md). |
| R/parts/{name} | GET | Load one relative file with effective metadata at a generation. |
| R/directory | GET | File browser. Live paginated S3 listing including pending uploads. |
| R/authored | GET, PUT | Resource editor. Read and conditionally replace authored fields. |
| R/file-metadata-overrides/{name} | GET, PUT | Scientific file editor. Read and conditionally set or reset GeoTIFF overrides. |
| R/generations/{generation} | GET | Provenance panel. Protected source and merge detail. |
| R/files/{name} | GET, PUT, POST, DELETE | Explorer and Uppy. Read, create, copy or move, and remove a relative path. |
| R/credentials | POST | External SigV4 clients, exercised by tests/integration/scoped_test.py. No browser needs the secret. |
| R/permission | GET | Landing page. Effective permission including group and public rights. |
| R/access/ | GET, PUT, DELETE | Manage Access reads grants and eligible targets. Keep numeric grant changes and explicit revocation for ACL clients. |
| R/share/{privilege}/user/{user_id}/ | POST | Manage Access uses named roles and resolves local user identifiers. |
| R/share/{privilege}/group/{group_id}/ | POST | Same form, distinct group resolution and membership rules. |
| R/publish | POST | Owner publication and write lock. Use mock mode for tests. |
| /api/discover/{operation} | GET | Discover uses search, facets and typeahead against Atlas with current access checks. |
| /api/groups | GET, POST | Find Groups and create a local group with an initial owner. |
| /api/groups/{gid} | GET, PUT | Privacy-filtered details and owner settings. |
| /api/groups/{gid}/requests | POST | Request membership, join automatically or invite a local person. |
| /api/groups/{gid}/requests/{request_id} | POST | Accept, decline or withdraw the pending item. |
| /api/groups/{gid}/members/{uid} | PUT, DELETE | Change a role, leave or remove an existing member. |

## Consolidations

- Session challenge replaces /signin. Config includes both former schema reads and the enabled type list.
- Access with include_targets=true replaces the separate sharing lookup. The two share paths preserve user and group role semantics for the Vue client. They share grant logic with numeric ACL operations.
- Discover search replaces the duplicate query endpoint. Removed redundant content-type and unused creator-only suggestion selectors.
- Renamed workspace to my-resources. Moved the legacy ACL, permission and Atlas clients under /api. File edits have a separate prefix so a nested file named authored can be downloaded. No legacy URL aliases.
- Browser pages and Swagger assets are presentation routes. Signed S3 uses a separate listener. Proxy health, authorization and MinIO event handling are service concerns and excluded from application Swagger. The event worker consumes storage notifications directly.

## File metadata

Read GET /api/resources/{pk}/metadata for effective file values. For example, given the returned dataset, use `dataset.hasPart.find(part => part.name === "logan1.tif")?.subjectOf`. Match the full relative name for nested files.

GET /api/resources/{pk}/file-metadata-overrides/{name} reads only the optional authored GeoTIFF document. When the file has extracted metadata and the override key alone is missing (S3 NoSuchKey), the API returns **204** without an ETag. Create with `If-None-Match: *`. A stored reset returns **200** with `{}` and an ETag. Use that ETag with If-Match for the next edit. A **404** means the dataset or extracted GeoTIFF is unavailable or the profile disables GeoTIFF.

For PUT include the selected file's `hs:fileIdentity` in `X-File-Identity` (use `legacy` when absent). A 409 requires refreshing the dataset. This guards an open editor against deletion and recreation at the same path. Each new file has its own override document. Explicit copy and move carry authored fields to the new identity. Re-extraction preserves identity.

## Write semantics

The wrapper hides object keys and signs requests to the proxy. The proxy checks current local access. Read the authored ETag before replacing a document. Send its quoted value in If-Match. A missing file override uses If-None-Match with a single asterisk on creation. On 412 reload before retrying. File move and deletion use the file ETag. Destinations must be new. See [file handling](STANDALONE.md#file-browser) for partial failures.

A 202 on a storage write does not guarantee an updated projection. Wait for the worker to merge the accepted inputs and poll canonical metadata before checking Atlas. A previous generation or a temporary 404 is possible. ACL checks use current relationships independently of indexing. Never expose the loopback demo credentials or protected manifests.

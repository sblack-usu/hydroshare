# Federation and shared tenancy through S3-compatible proxies

**Future proposal for discussion.** No change to the [two required thin-slice demos](thin-slice.md), their deployment boundary or estimates. The pilot illustrates layering a proxy in front of HydroShare. Federation would let each site also create, manage and publish its own resources. No reciprocal trust or production support is assumed.

## Two independent choices

- **Federation** connects independently operated deployments. A university can publish its own datasets, manage storage and link to resources at HydroShare or another university. Each site decides which peers to trust. No shared database, credential pool or global publication service is required.
- **Shared tenancy** places several organizations inside one deployment. A tenant is an isolation boundary, distinct from a generic or hydrology [deployment profile](architecture.md#4-tenant-deployment-profiles-candidate). Start with separate deployments where isolation is uncertain. A shared deployment could also federate.

## Candidate ownership and routing model

| Object | Proposed authority and behavior |
| --- | --- |
| Home resource | Its home owns identity, grants, quotas, metadata, versions, publication, withdrawal and deletion. Use a stable tuple such as `(home_id, tenant_id, resource_id, version_id)`. Reserve an explicit tenant for single-tenant homes. Treat a moving latest pointer separately from a fixed version. Never infer authority from a bucket, hostname or bare short ID. |
| Local zone | The local operator registers controlled buckets and credentials. Bind a resource to one resolved storage target. Additional buckets could use separate zones today or a future explicit placement table within a zone. Persist placement so adding a bucket cannot redirect existing data. |
| Remote reference | Store a local link ID, qualified home ID, selected version or latest, permitted paths and attribution. Keep local annotations separate. The source stays in its home zone. Linking neither imports a bucket nor grants rights over its contents. |
| Peer registry | Start with local administrator-managed entries mapping stable home IDs to exact HTTPS API and S3 origins, allowed tenants, issuers, audiences, operations and capabilities. A signed shared directory is a later option. Local trust decisions still apply. |

Upstream [zone configuration](https://github.com/hydroshare/hydroshare/blob/1f8a361d3b5724d616203aaa3f3e95fe17734e26/hydroshare/settings.py#L526), [quota-holder lookup](https://github.com/hydroshare/hydroshare/blob/1f8a361d3b5724d616203aaa3f3e95fe17734e26/django_s3/utils.py#L6) and [authorized bucket/prefix lookup](https://github.com/hydroshare/hydroshare/blob/1f8a361d3b5724d616203aaa3f3e95fe17734e26/hs_rest_api/views/service_account_minio.py#L128) describe local placement. The [S3 authorization path](https://github.com/hydroshare/hydroshare/blob/1f8a361d3b5724d616203aaa3f3e95fe17734e26/hs_s3_auth/api/routers/minio.py#L355) checks resource access. These are integration points, not evidence of remote delegation or multi-bucket placement.

Resolve directly to the authoritative home. Permit one cross-site hop from the local proxy to the home proxy. A home must serve locally owned targets or reject the request. For a link to another link, require an independently trusted direct binding to the original home. Reject unknown peers, loops, redirects, user-supplied endpoints and paths escaping the approved prefix. Constrain network egress to registered destinations. Never forward a client signature, cookie or broad storage credential across sites.

## Two example sequences

**A university publishes locally.**

1. The university operator adds a controlled bucket to its storage configuration and verifies namespace separation, quotas, retention and recovery. A researcher creates a private resource at that university. Its home records the placement and issues the local ID.
2. The local proxy checks edit rights, validates conditional authored JSON writes and routes files to local storage. Local events drive extraction, coherent metadata promotion and Discovery.
3. The university validates and freezes a version, publishes under its own policy and attributes the record to its home. Peers may discover that version when permitted. An unavailable peer cannot block this local publication.

**A university links to an authorized production HydroShare resource.** Illustrative only, assuming an approved peer relationship.

1. An editor supplies the production home ID and resource ID. The university checks link creation rights and resolves the registered home. Production authenticates the user and authorizes the selected version and paths. Save the link and attribution without copying files or credentials.
2. A reader opens the link. Check both local visibility and that reader’s current home permission. The university proxy requests the object through the production proxy using narrowly scoped delegation. The home resolves its zone and enforces access again. Stream the response and show home, original ID, version, citation and last verification time.
3. If the home revokes access, suppress data, derived previews and restricted search results even before reindexing. Removing the university link retires only local links, cached projections and pending work. It cannot delete the production resource.

## Second use case — a Critical Zone collaboration portal

This optional example sits outside the thin slice. Scott recalls that CZ Hub required repository-specific registration APIs and workflows. Its adapters normalized resource-level metadata to schema.org but did not extract scientific metadata from individual files. The proposed portal must expose one public registration contract for all repositories, with source-specific adapters behind it. It must preserve the normalized schema.org source metadata and its provenance alongside scientific metadata extracted from authorized files, tracing each extracted value to its file revision, content-type schema and extractor version.

Hydrologists, geologists and atmospheric scientists could link HydroShare streamflow records, EarthChem sample analyses and Zenodo atmospheric datasets to a shared field site. Several portals could present the same dataset without copying its payload or claiming ownership.

- **Connect.** Use a trusted HydroShare proxy where available. For repositories without an S3-compatible endpoint, use reviewed, read-only adapters for supported catalog APIs and landing links. Preserve repository, native ID, version, DOI, source URL, rights and retrieval time. Apply source visibility and access rules to metadata, files and derivatives. Where only metadata may be shown, offer a citation and source link without a download, preview or file extraction.
- **Enrich.** Keep authoritative source metadata separate from portal annotations and cross-dataset links. Configure [content-type schemas](schema-registry.md), extractors, [Discovery](discovery-content-metadata.md) indexes, facets, maps and landing views per portal. For example, filter by catchment, rock type and observation period, then open a site map with linked records. Record source revision, schema and extractor versions or contributor attribution for each enrichment.
- **Refresh.** Recheck access at display time and periodically reconcile source changes and withdrawals. Invalidate stale derivatives and search facets. Deduplicate by repository, native ID and version. Group verified cross-repository equivalents while preserving each citation and access decision. A shared DOI alone need not identify the same version.

## Trust, isolation and failure behavior

Prefer home-issued, short-lived credentials bound to subject, audience, tenant, version, object prefix and read action. Alternatives include an approved token exchange or explicit sign-in at the home followed by a local signing adapter. Verify issuer and subject mapping, expiry, delegation and revocation semantics first. A local OIDC login or matching username alone conveys no remote rights. If a home cannot provide suitably scoped access, use an authorized link-out only. Start with read-only remote access. Remote edits would require a separate home-approved contract.

For shared tenants, derive tenant context from authenticated membership and enforce it in database queries, storage policies, signing keys, job queues, cache keys, search, logs, backups and restores. Scope worker identities and quotas per tenant. Compare dedicated stores and indexes with partitioned equivalents using negative isolation tests. Audit the initiating and delegated principals without recording secrets. See [access policy](metadata-access-policy.md) and [identity options](keycloak-access-control-investigation.md).

- **Discovery.** Start with authorized local projections from linked resources. Deduplicate by qualified home/version and preserve distinct local annotations. An alternative is parallel queries to approved home indexes with explicit partial-result indicators. In either model recheck home and local rights before exposing names, snippets, geometry, facets, counts, exports or files. Recompute or suppress aggregates if eligibility changes. Follow the [Discovery contract](discovery-content-metadata.md).
- **Lifecycle.** Only the home deletes or withdraws the original. On confirmed removal, invalidate derived views, jobs and index entries and retain only permitted audit or citation evidence. A local publication may cite a mutable source as a dependency, without promising reproducibility or continued access. Require immutable versions, checksums, retention and redistribution rights before including remote bytes in a guaranteed [publication snapshot](resource-versioning.md). A licensed local copy would be a new attributed resource.

## Cross-deployment freshness

Direct writes to production or another home bypass the pilot proxy. This future design requires no production changes or upstream event feed.

1. **On resource open**, compare the current authorized object manifest or paginated listing with the last processed manifest. Detect additions, replacements and deletions using keys and version IDs where available, otherwise opaque ETags. ETags are not universal content checksums. Do not download payloads to compute checksums during this check. Confirm deletions only after a complete, authorized comparison.
2. **Periodically** reconcile registered resources in bounded batches so Discovery catches up without visits. Rate-limit by source, stagger scans, checkpoint pagination and coalesce concurrent refreshes per resource.
3. **Optionally** subscribe to authenticated upstream events where supported to reduce latency. Treat notifications as hints and retain reconciliation for missed or reordered events.

All three paths enqueue the same [idempotent extraction and reindex workflow](metadata-processing.md) for changed inputs. Deduplicate by qualified resource, key and revision or removal, reject stale work after unlinking and promote only a coherent generation. Show the last good state with last-checked time and a refreshing or stale indicator only while current source permissions are verified. On source outages back off and retry. Never infer deletion from a timeout or partial listing. On revocation or uncertain rights, withhold affected data, previews, search results and facets immediately.

## Suggested milestones and decisions

1. **Smallest experiment.** Run two isolated local proxies and fixture homes with identical short IDs and different bytes. Configure one trusted route and one read-only link. Verify correct routing, independent local publication during a peer outage, denied access after revocation despite a warm cache, rejection of a chained route and zero remote mutations after unlinking. Record hop counts, decision traces and revocation delay. No production connectivity.
2. Add one linked Discovery projection, open-time checks and bounded periodic reconciliation. Test stale facets, reordered events, withdrawal and recovery. Measure access-check latency before evaluating federated queries.
3. Independently test two tenants sharing a deployment, including maliciously mismatched tenant context, worker isolation and tenant-scoped restore. Assess version guarantees before considering cross-site publishing or writes.

**Questions for Scott**

- Who assigns stable home IDs, approves trust and handles home migration or retirement?
- Should one zone support multiple buckets, or should each new bucket receive a zone?
- Which homes can issue delegated read credentials, and what revocation delay is acceptable?
- Should Discovery expose only explicit links or query trusted catalogs more broadly?
- Which external dependencies qualify for publication, and which tenants require dedicated infrastructure?

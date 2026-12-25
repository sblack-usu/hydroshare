# Investigation: mapping hs_access_control to Keycloak

Status: proposed investigation, not a selected authorization backend. Related to [architecture checkpoint #6650](https://github.com/hydroshare/hydroshare/issues/6650), [target architecture](architecture.md), [roadmap](roadmap.md), [metadata access policy](metadata-access-policy.md) and [migration](metadata-migration.md).

## Current demonstration scope (December 24, 2026)

Separate future investigation; not a gate for the fresh demo. Use existing HydroShare API decisions for the pilot and introduce a provider-neutral contract. Existing ResourceAccess and privilege models reference BaseResource; S3 authorization directly queries legacy tables and needs adaptation. Validate parity and revocation before changing providers.

See [checkpoint decisions and source evidence](architecture-checkpoint-assessment.md#december-24-source-investigation-and-decisions). This scope takes precedence over conflicting earlier pilot assumptions below; future production requirements remain documented.

## 1. Objective

Determine whether Keycloak can become the authoritative source and/or policy decision point for HydroShare resource sharing and group membership, allowing independent services such as HSAuth and Discovery to authorize requests without direct dependency on HydroShare's Django access-control tables. Quantify feasibility, correctness, operating cost, performance and migration effort. Preserve existing identity, resource sharing, citation/publication behavior, and standard S3 access.

Do not assume that moving authentication to Keycloak also moves authorization. HydroShare already integrates Keycloak/OIDC; this investigation is about the additional application authorization graph and its consumers. No production access migration or Keycloak deployment changes are authorized by this document.

## 2. Current system: initial code inventory

Review based on upstream revision [f309edd](https://github.com/hydroshare/hydroshare/commit/f309edd35c5926006a62dc9e64fcebd63433e3a1); verify deployed version and configuration before testing. The current access model is more than a set of roles.

| Area | Existing implementation and behavior to characterize |
| --- | --- |
| Identity and linking | [hs_core/authentication.py](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_core/authentication.py) integrates Keycloak; [theme/views.py](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/theme/views.py) has account-update integration. Determine stable user linkage, local profile/state dependencies, legacy authentication and service accounts. |
| Direct resource grants | [privilege.py](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_access_control/models/privilege.py) contains UserResourcePrivilege with owner/change/view/none vocabulary; [resource.py](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_access_control/models/resource.py) computes declared and effective privileges. |
| Group access | UserGroupPrivilege and GroupResourcePrivilege represent membership/privilege and resource grants. Active group/user status and group privilege inheritance matter. Group administration and membership requests are distinct workflows ([group.py](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_access_control/models/group.py)). |
| Communities | UserCommunityPrivilege, GroupCommunityPrivilege, CommunityResourcePrivilege and community approval workflows ([community.py](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_access_control/models/community.py)). Do not assume community grants automatically apply everywhere: current ResourceAccess.get_effective_privilege excludes its community computation. Inventory actual callers and expected community behavior. |
| Resource state flags | ResourceAccess stores active, discoverable, public, shareable, review_pending, published, immutable, require_download_agreement and allow_private_sharing. These affect distinct actions. Discoverability is not equivalent to download permission. |
| Business operations | [user.py](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_access_control/models/user.py) implements checks and queries for resource/group/ community ownership, sharing, unsharing, undo, membership and state changes. A permitted action is not solely a coarse role check. |
| Grant history | [provenance.py](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_access_control/models/provenance.py) records grantor, grantee, entity and historical grant changes; limited undo is part of existing behavior. |
| Storage authorization | HSAuth [database.py](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_s3_auth/api/database.py) has direct SQL for view/edit privileges, discoverability, quota, user identity, Django-session and service-account resolution. [S3 authorization router](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_s3_auth/api/routers/minio.py) combines visibility, access, action, namespace and quota. [cache.py](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_s3_auth/api/cache.py) and [access-change hook](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_s3_auth/api/routers/access_control_changed.py) update cached access/visibility. |
| Resource listings and Discovery | Query-set methods distinguish explicitly granted resources from accessible resources. Inventory all callers for My Resources, group/community pages, APIs, counts, facets, search and storage lists. A per-resource check alone is not sufficient. |

The model documentation ([access-control model README](https://github.com/hydroshare/hydroshare/blob/f309edd35c5926006a62dc9e64fcebd63433e3a1/hs_access_control/models/README.md)) distinguishes declared from effective privilege. At the reviewed revision direct owners and superusers have special behavior; immutable resources downgrade ordinary CHANGE, while additional publication/operation checks may restrict an owner. Compare web/API/HSAuth behavior per operation rather than infer parity from a single effective-role method. Document existing inconsistencies for review; do not reproduce accidental privilege escalation or silently change policy.

## 3. Keycloak primitives and candidate mapping

Use the installed Keycloak version and the [Authorization Services Guide](https://www.keycloak.org/docs/latest/authorization_services/) and [Server Administration Guide](https://www.keycloak.org/docs/latest/server_admin/) as references. Keycloak supports resource servers, protected resources, scopes, user/group/role policies and permission evaluation, plus administrative/resource-management APIs. Test actual features on the chosen version. Realm/client administrative permissions are not the same as application-resource permissions.

| HydroShare concept | Candidate mapping to evaluate | Caution / evidence required |
| --- | --- | --- |
| User | Stable issuer/subject -> Keycloak user ID and legacy Django ID mapping | Never use mutable username/email as authoritative identity. Account linkage, disabled status and deletion tested. |
| Tenant | Realm and/or client/resource-server isolation | Compare isolation, shared identities, admin operations and cost; no implicit cross-tenant access. |
| Group membership | Keycloak group membership plus typed group-administration privileges where needed | HydroShare group member/viewer/owner semantics are not necessarily equivalent to simple Keycloak membership. Do not model arbitrary many-to-many relationships as a forced group tree. |
| Community | Explicit relationships or constrained group/permission model | Test approval and graph semantics; keep workflow state outside Keycloak if inappropriate. |
| Resource | One protected resource per HydroShare resource/version ID, tenant namespaced | Avoid resource-per-file and role-per-resource by default; evaluate cardinality and version identity. |
| Owner/change/view/none | Resource-specific user/group policies and permissions over action scopes | NONE means lack of grant unless an actual deny policy applies; preserve inherited grants and explicit restrictions. Multiple owners must work; a single Keycloak resource-owner attribute is insufficient by itself. |
| Role-like operations | Reusable scopes and policies | Candidate scopes: metadata.read, metadata.write, content.read, content.list, content.write, content.delete, sharing.manage, state.manage, publish, resource.delete. Not a final policy vocabulary. |
| Public/discoverable/link sharing | Distinct trusted resource-state conditions and application/proxy enforcement | Do not create millions of public-user grants. Preserve anonymous access, discovery-only visibility and link-sharing behavior without revealing private content. |
| Published/immutable and metadata policies | State-aware lifecycle and field-diff checks remain in trusted enforcement layer initially | Model coarse access separately from field validation, publication fencing, quota and S3 object preconditions; Keycloak authorization alone does not validate JSON diffs or bytes. |
| Grant provenance and undo | Application-owned append-only history linked to stable subjects and resource IDs | Keycloak administrative events are not assumed to replace HydroShare's grant semantics; verify audit and replay. |

Do not encode a user's full shared-resource inventory into an ordinary login token. Test resource-scoped authorization decisions or permission tokens; measure token size, issuance, expiry and revocation. Keycloak identity claims alone must never be accepted as a fresh resource-access decision.

## 4. Alternatives and proof of concept

| Candidate | Source of truth and decision path | Benefits and risks |
| --- | --- | --- |
| A. Current design, measured baseline | Keycloak identity; Django grants/state; HSAuth SQL/cache plus existing application checks | Known behavior and lowest migration risk; direct database coupling remains. |
| B. Identity/group integration plus application authorization | Keycloak owns selected identity/group membership; application retains resource grants and effective privileges via a stable authorization interface | Reduces duplicate identity/group state and hides database schema from consumers; synchronization and group privilege modeling still needed. |
| C. Keycloak native Authorization Services | Keycloak resource server holds resource and per-scope grants/policies; HSAuth and application enforce scoped decisions plus trusted repository-state restrictions | Potential centralized access evaluation and reusable service integration; benchmark policy/resource cardinality, listing, grant management, revocation, latency and availability. |
| D. Hybrid relationship/authorization service | Keycloak identity and groups where justified; resource permission graph remains in a dedicated authorization component with a narrow decision/list interface | Handles richer graph or bulk queries if native Keycloak model fails; extra service, operational costs and migration complexity. Evaluate only if alternatives B/C fail required criteria. |

Recommendation for investigation, not deployment: build C as a representative sandbox spike, compare with A and B, and evaluate D only if demonstrated gaps make it necessary. Avoid implementing one Keycloak realm/client role per resource. Compare reusable action scopes with per-resource user/group policies versus any more compact equivalent supported by the deployed version. A policy that grants a resource action must not grant unrelated resources in the same tenant.

### Logical request path for candidate C (other alternatives retain the same enforcement boundary)

```mermaid
flowchart LR
  U["Browser or standard S3 client"] --> P["HSAuth / S3 proxy"]
  K["Keycloak identity"] --> P
  P -->|"Subject, tenant, resource, action"| D["Keycloak authorization decision"]
  R["Resource sharing and groups"] --> D
  D -->|"Allow / deny"| P
  T["Trusted lifecycle and resource-state facts"] --> P
  M["Metadata field policy and quota"] --> P
  P -->|"Authorized conditional operation"| S[("S3 storage")]
  D --> A["Application and Discovery authorization boundary"]
  T --> A
```

This is a candidate logical diagram, not a new storage API. HSAuth remains the enforcement point for standard S3 operations. Resolve resource identifier from trusted path/bucket mapping; check each resource and source/destination for copy, list, delete and multipart operations. Apply namespace, publication, quota and field policies with current state. Ensure service identity cannot bypass end-user scope. A missing, stale, invalid or ambiguous decision denies access.

## 5. Investigation tasks

### 5.1 Inventory and contract

- Map all current database entities, relationships, permissions and consumers; identify identity/group/community features and grant history separately from application metadata.
- Capture a read-only aggregate inventory of resources, users, groups, communities, direct/group grant counts, membership fanout, sharing changes/day and typical authorization request rates. Do not export real permission data into a public repo or nonproduction environment; use synthetic fixtures.
- Produce an explicit truth table for resource actions, not just effective role, and separate authorization from quotas and lifecycle validation. Identify bulk-list requirements and protected anonymous/link access.
- Define a provider-neutral contract for checking one subject/resource/action, checking a bounded batch, enumerating accessible IDs with pagination and explicit-vs-inherited semantics, and issuing policy/access-change events. Keep the external S3 API unchanged. Do not require one authorization round trip per listed resource.

### 5.2 Keycloak sandbox and scalability

- Identify deployed Keycloak version, realm and client configuration, resource-management privileges, supported policy types, token validation/introspection options, event and audit facilities. Do not request broad production administrative credentials.
- Create isolated synthetic realm/client/resources, reusable action scopes, direct user and group grants, multiple owners, overlapping membership, and separate tenants. Automate deterministic fixture setup and teardown within the sandbox.
- Evaluate policy combination behavior (grant inheritance, denial, conflicts, disabled groups, contextual flags), policy management APIs, resource listing/query support and ability to enumerate accessible resources without loading every resource or embedding all grants in tokens. If a separate index is used, it remains derivative and fail-closed on stale visibility.
- Compare direct resource checks, batched checks and My Resources/Discovery authorization, under cold/warm cache, spikes and sustained access. Test grants, revocations, group membership changes, concurrent changes, expired credentials and unavailable Keycloak. Capture token size, retries, database work, CPU/memory, policy row counts, storage, management throughput and p50/p95/p99 latency.
- Use actual aggregate counts plus synthetic 1x, 2x and 10x scale scenarios; cover a large group and a user with many grants. Report configuration, environment, sample size and query mix. Agree acceptable latency, stale-grant bound, throughput and error budget before declaring a winner.

### 5.3 HSAuth, applications and cache

- Compare direct SQL in HSAuth with a provider-neutral authorization adapter; no production changes in the spike. Retain application-enforced trusted quota, content/path rules, publication constraints, authentication/session compatibility and conditional S3 behavior.
- Record which direct database queries would disappear versus remain (sessions, service credentials, quota, lifecycle, identity). Measure total system cost, including Keycloak's database/caches/request load and any additional authorization/listing index; fewer Django queries does not necessarily mean lower total cost.
- Distinguish authentication token expiry from authorization freshness. Define maximum tolerated revocation lag; simulate membership/permission revocation while a valid browser/S3 credential and earlier permission token are still present. Compare current-decision lookup, revision-aware caching, invalidation and short-lived permission tokens. Never depend solely on login token TTL, and prevent stale grants after publication or revocation. Fail closed on unreachable authoritative decision paths unless a separately reviewed policy explicitly proves a safe current decision.
- Enforce current access both at Discovery indexing and serving (including facets, counts, snippets, caches). Test group changes with many affected resources; use bounded reconciliation and revision-aware updates.
- Preserve standard S3 list/get/put/delete/copy/multipart semantics, short-lived grants and protected generated namespaces; no ordinary metadata endpoint is introduced.

### 5.4 Migration, compatibility and rollout

- Read-only export/transform of stable IDs and current grants; preserve original historical provenance and explicit vs inherited semantics. Map legacy IDs without guessing ambiguous user/group identities; isolate unresolved mappings, deny by default and retain legacy operation for those resources.
- Shadow-evaluate the proposed engine against existing authorization per action, including negative tests. Report mismatches with redacted identifying keys and investigate expected changes separately; no dual-authoritative writes.
- If approved, define authority per cohort, a versioned mapping checkpoint, replayable/out-of-order-safe change propagation (and reconciliation), and a clear cutover for grant writes. Test rollback without silently undoing accepted sharing changes. No destructive removal of Django tables before parity, migration, rollback and operational acceptance.
- Plan least-privilege service credentials, access rotation, audit trail, tenant isolation, backup/restore and failure recovery. Decide which system owns membership edits, resource grants, approval workflows and audit so they cannot drift independently.

## 6. Acceptance matrix

| Case | Required evidence |
| --- | --- |
| Owner, editor, viewer, unrelated and disabled user | Expected allow/deny for each action; legacy owner-specific behavior and superuser exceptions reviewed rather than blindly broadened. |
| Direct + multiple group grants | Correct inheritance when grants overlap, are lowered, or revoked; no permission amplification across tenants. |
| Group and community membership | Approved vs pending requests, disallowed membership, inactive groups, and current community semantics match expected behavior. |
| Public / discoverable / private / link-sharing | Distinguish resource metadata, listing, file reads and search; preserve download agreements and privacy. |
| Immutable / published / review pending | Correct field and content restrictions for all roles; stale draft permissions cannot bypass publication. |
| S3 proxy and legacy API | Equivalent permitted/denied operations, scope boundaries, quotas, multi-resource copy/list, protected paths, collection restrictions and correct failures. |
| Concurrent and revoked access | Revoked membership/grant and user disable take effect within approved bound; delayed changes cannot resurrect access. |
| Source outage and recovery | No stale or unauthorized reads/writes; alerts, retries, audit and reconciliation; documented behavior for public resources. |
| Accessible-resource listing and Discovery | Correct pagination, counts and explicit vs inherited lists; no restricted metadata or facets; bounded query cost. |
| Migration and rollback | Verified mapping, idempotent replay, preservation of new accepted grants, no unapproved implicit expansion; no production cutover until reviewed. |

Any unexplained authorization mismatch or cross-tenant disclosure is a blocking result. Use synthetic data and controlled load; report measured results, not claimed production scalability.

## 7. Deliverables and effort

Produce a source-backed privilege/action mapping matrix, runnable sandbox fixture and benchmark harness, measured comparison against the baseline, migration/cutover proposal, and a recommendation/ADR stating whether to retain, partially migrate or replace the existing authority. Document unsupported semantics and estimated implementation work separately. Obtain stakeholder review before selecting a backend.

| Investigation task | Provisional engineer-days |
| --- | ---: |
| Inventory call sites, map current operations and gather aggregate counts | 1–2 |
| Keycloak synthetic resource/group/permission spike | 2–3 |
| Parity, scalability, revocation and failure tests | 2–4 |
| HSAuth, listings, migration and rollback design | 1–2 |
| Findings, cost comparison and recommendation | 1 |
| **Investigation only** | **7–12** |

First-pass planning range, not a measured duration. Assumes access to an isolated Keycloak sandbox and aggregate baseline statistics; excludes production implementation, bulk migration, governance changes and cost of operating additional infrastructure. Review overlap with the existing access-policy work package. Do not add it blindly to the 62–108 engineer-day supporting subtotal.

## 8. Decision gate and dependencies

Run early, in parallel with schema and S3 proxy feasibility work, before committing to an authorization-provider-specific implementation or migration plan. Existing Django authority remains the baseline until evidence and review justify a cutover. Keep the existing logical [access policy contract](metadata-access-policy.md) provider-neutral where possible; trusted resource state and field-level enforcement remain necessary under any alternative. Update [architecture](architecture.md), [roadmap](roadmap.md), [OpenAPI](openapi-clients.md), [Discovery](discovery-content-metadata.md), and [migration](metadata-migration.md) with measured findings and remaining implementation estimates.

Open decisions: Keycloak realm/client layout, group/role mapping and tenant isolation, scope granularity, grant audit ownership, permission listing/index strategy, acceptable revocation/latency budget and whether all of the graph belongs in Keycloak. Do not assume moving authorization reduces cost until measured.

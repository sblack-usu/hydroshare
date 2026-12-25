# Proposed extension — resource workspaces for external workflows

**For discussion only.** This is a separate use case after the two [required thin-slice demos](thin-slice.md). It adds no acceptance gate, estimate, production endpoint or HydroShare execution engine.

A researcher opens a private resource, runs HAND-FIM twice with different streamflows, compares the resulting maps and marks a run for publication. A collaborator can inspect retained evidence after the execution service forgets the job.

## Smallest connector

Keep existing [web-app launch URLs](https://github.com/sblack-usu/hydroshare/blob/339b36503c5fd8a34b31867aebdb89e0325efb3f/hs_tools_resource/utils.py) and [resource applicability rules](https://github.com/sblack-usu/hydroshare/blob/339b36503c5fd8a34b31867aebdb89e0325efb3f/hs_tools_resource/models.py) for navigation. Launching an app grants no execution rights. Add one optional binding on a resource to a versioned, reviewed connector. The pilot renders the selected request schema and links runs to outputs. FIMBox keeps FastAPI, Celery, Redis, its worker and [Cloud Run deployment managed by Terraform](https://github.com/CUAHSI/FIMBox/blob/d76ca4f39a4a20d7f81f89366f3349c9b1f2ccc0/terraform/README.md). HydroShare owns resource identity, permissions, durable storage and lifecycle.

Example resolved descriptor for a synthetic resource. Store only the connector revision and workspace binding on the resource. Keep operation mappings and the HTTPS base URL behind the approved service alias in a trusted registry.

```json
{
  "connector": "cuahsi.hand-fim@1",
  "label": "Run flood mapping",
  "service": "fimbox-approved",
  "openapi": "https://github.com/CUAHSI/FIMBox/blob/d76ca4f39a4a20d7f81f89366f3349c9b1f2ccc0/sdk/openapi.json",
  "auth": "fimbox-session",
  "workspace": {
    "resource": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "relativePath": "workspaces/flood-study",
    "header": "X-FIMBox-Workspace"
  },
  "operations": {
    "create": "POST /workspaces",
    "open": "POST /workspaces/open",
    "submit": "POST /jobs/hand-fim",
    "status": "GET /jobs/{job_id}",
    "logs": "GET /jobs/{job_id}/logs"
  },
  "input": {
    "schema": "#/components/schemas/HandFimJobRequest",
    "editable": [
      "display_name",
      "scenarios"
    ],
    "fixed": {
      "execution_mode": "fimserv-2024",
      "max_procs": 1,
      "overwrite": false
    }
  },
  "output": {
    "relativePrefix": "jobs/{job_id}/outputs/",
    "files": "result.files",
    "manifests": "result.scenario_manifests"
  }
}
```

Pin and review the [OpenAPI document](https://github.com/CUAHSI/FIMBox/blob/d76ca4f39a4a20d7f81f89366f3349c9b1f2ccc0/sdk/openapi.json) and its references at registration. No arbitrary hosts, redirects, scripts or dynamic operations from resource metadata. Build URLs only from approved templates and validated IDs. Ignore returned URLs as routing instructions. The [generated SDK](https://github.com/CUAHSI/FIMBox/blob/d76ca4f39a4a20d7f81f89366f3349c9b1f2ccc0/sdk/README.md) can perform the calls. No SDK regeneration per resource.

## Example run

1. **Bind.** Resolve the authorized resource bucket and contents root through HydroShare. For example, bind `s3://resource/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/data/contents/workspaces/flood-study`. Require edit rights for creation. Check `GET /auth/config` for workspace enforcement. Use FIMBox’s interactive HydroShare login and a FIMBox session token, never the HydroShare provider token, for its API. Pilot OIDC sign-in alone does not establish this session. Create once with `{"name":"Flood study","location":"<resolved URI>"}` at an empty prefix. On subsequent visits open with `{"location":"<resolved URI>"}` and verify the returned workspace ID and location against the binding. Never initialize on failed open or overwrite on conflict.
2. **Submit.** Recheck current resource edit rights, lifecycle, workspace write permission and input entitlement as the submitter. Require the workspace header on every job and output call even though the schema marks it optional. Validate the following body against the selected operation and the narrower connector policy. Omit independent output destinations.

```json
{
  "display_name": "Flood study",
  "execution_mode": "fimserv-2024",
  "max_procs": 1,
  "overwrite": false,
  "scenarios": [
    {
      "ScenarioID": "single-reach-scenario",
      "Reaches": [
        {
          "HUC": "03020201",
          "ReachID": "8780625",
          "Streamflow": 7
        }
      ]
    }
  ]
}
```

3. **Track.** A 202 response supplies `job_id`. Key the run by resource ID, workspace ID and job ID. Freeze that binding at submission. A rerun gets a new ID and immutable output prefix even if the label is unchanged. Poll status and read logs from byte offset zero, continuing at `next_offset`. Treat `execution_state_known: false` as uncertain. On lost submission response, reconcile via workspace history and require confirmation of ambiguous matches. No documented idempotency key makes blind POST retries safe.
4. **Ingest.** On confirmed success, verify the returned bucket and prefix exactly, then resolve file keys and optional scenario manifests strictly beneath that run. Reject traversal, missing objects and unexpected locations. Resolve relative paths against the server-assigned prefix. Strip only a trailing separator when comparing prefixes. For streaming runs inspect manifests for tiles instead of relying on the file list alone. Since FIMBox can write outside the pilot proxy, use authorized status reconciliation to enqueue [processing](metadata-processing.md) once per artifact revision. Promote merged JSON-LD and update [pilot Discovery](discovery-content-metadata.md) only for eligible artifacts. For example, send a supported output GeoTIFF to the hydrology extractor and show the resulting resource in a spatial search. Never index logs, raw requests or private paths.
5. **Select.** Let authorized editors tag runs and select successful, verified generations explicitly. Freeze selected run IDs, input and output versions, evidence and checksums in the [publication snapshot](resource-versioning.md). Changes to labels or tags cannot rewrite it. Keep runs with mutable, unpinned external inputs exploratory until immutable versions and retention, licensing and access policies support publication and replay.

## Evidence and limits

The [FIMBox API guide](https://github.com/CUAHSI/FIMBox/blob/d76ca4f39a4a20d7f81f89366f3349c9b1f2ccc0/docker/api/README.md) describes the following durable files relative to the workspace. Reuse them rather than mirroring editable job history.

| Existing evidence | Pilot responsibility or gap |
| --- | --- |
| `workspace.json` | Match format, version and identity. A readable descriptor does not grant submission privileges. |
| `jobs/<id>/record.json` | Reference the original validated request, submitter, job type, status, error and UTC submission/start/finish times. Derive elapsed execution time only with both endpoints. Preserve nullable `result.peak_memory_bytes` as a sampled worker-container peak, potentially shared. |
| `jobs/<id>/worker.log` | Retain an authorized, redacted reference or checksum. Live logs may be incomplete. Never use editable archive attribution as authorization. |
| `jobs/<id>/outputs/` | Inventory retained scenarios, README, rasters, vectors and manifests. A unique path does not prove storage immutability. Require write-once enforcement or pinned protected versions and check for drift. |

Add a protected, create-only pilot S3 evidence document per run revision under `runs/<resource>/<workspace>/<job>/<revision>.json` in pilot storage. Pin the sanitized request and archive revisions, resolved parameters, connector and OpenAPI revisions, actual service and workflow commits, worker image digest, input dataset versions and checksums, timing, memory, terminal status, log reference and output inventory. Keep mutable tags and selection separately under conditional writes. The current output README lacks exact software and immutable dataset versions. Obtain them from trusted deployment and data manifests or mark unknown. Omit unavailable metrics rather than inventing values. An execution-mode label or SDK commit cannot supply that evidence.

Apply [current permissions](metadata-access-policy.md) to every read, preview, facet and publication, including source-specific restrictions. External inputs stay read-only. This example passes scenarios inline and uses FIMBox’s configured data. Arbitrary resource input manifests would require an explicit service contract. Limit writes to job bookkeeping and this run’s outputs. Verify enforced delegation before enabling execution. FIMBox currently keeps temporary credentials in Redis. That alone does not prove prefix confinement. FIMBox allocates the ID, so the service must constrain worker writes after allocation. Current temporary credentials may outlive logout or permission changes. Stop new actions on denial or expiry, withhold results, and revalidate before retry. Do not promise immediate worker interruption. Never persist secrets, bearer tokens, session headers or signed URLs in descriptors, records, logs or indexes.

## Proposed checks

1. Create and reopen a workspace, reject a substituted endpoint or descriptor, and verify a reader can inspect but cannot submit.
2. Run the [sample scenario](https://github.com/CUAHSI/FIMBox/blob/d76ca4f39a4a20d7f81f89366f3349c9b1f2ccc0/test-data/single_reach.json) twice with different flows and identical labels. Verify distinct IDs, disjoint output prefixes, unchanged first-run bytes and no input writes.
3. Drop a submission response and expire live job state. Recover retained evidence without duplicating work or treating unknown state as success.
4. Revoke access during execution. Confirm blocked reads, logs, previews and stale search facets. Measure residual worker credential lifetime.
5. Replay successful completion twice. Verify one indexed artifact generation, reject an out-of-prefix result and flag missing outputs without deleting history.
6. Select a verified run, inspect the frozen evidence for secrets and confirm later edits cannot alter it. Reject a mutable unversioned input for publication.

## Decisions for Scott

- Who registers and updates connectors? Start with administrator approval and resource-editor opt-in, or allow reviewed community submissions?
- Should users authorize a separate FIMBox session per service, or should a broker obtain short-lived delegated credentials? What maximum revocation delay is acceptable?
- Should a publication select one primary run or multiple named runs, and which artifacts and redacted logs should readers receive?

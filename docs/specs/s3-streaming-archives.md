# Streaming ZIP downloads through the S3 proxy

**Proposed extension only.** A user could download a selection or an entire resource as one ZIP without storing an archive. Compressing CSV, text or JSON before it leaves the server can reduce internet transfer. Already compressed GeoTIFFs, images and ZIPs can grow slightly from ZIP headers alone. Selecting fewer files saves bytes regardless of format. The proxy still reads every selected source byte and pays for reads, compute and delivery.

## Proposed contract

Reserve one read-only, **nonstandard** operation at the proxy, outside the object namespace. Leave ordinary S3 GET, HEAD, ListObjectsV2, PUT and DELETE unchanged. No archive object is created.

```http
POST /repo-data/{rid}/_archives/zip
Content-Type: application/json

{
  "selection": [
    {"file": "notes/readme.txt"},
    {"folder": "observations/2025"}
  ]
}
```

Use exactly one of a nonempty selection or `{"all":true}`. A folder selects descendants recursively at a slash boundary. Preserve paths from the resource root. The request may also carry an opaque `snapshot` issued for that resource. Reject unknown fields, duplicate JSON keys, arbitrary buckets, raw storage versions and URLs.

- **Direct client.** Obtain the same expiring resource credential from [the existing credentials API](../../infra/checkpoint/S3.md). A documented helper would sign the exact POST path, host, timestamp, content type and SHA-256 of the JSON bytes with header SigV4 (service `s3`, region `us-east-1`), then stream the response. Reject unsigned payloads, query credentials and redirects. Stock S3 commands have no ZIP operation.
- **Browser.** A proposed same-origin `POST /api/resources/{pk}/archive` would validate the session, origin and CSRF protection, sign as the caller and relay the proxy response with backpressure. Keep IAP and Keycloak in place. Use a streaming save destination where supported. A normal form POST with a CSRF token could start a native attachment download elsewhere. Avoid building a full browser Blob. Never give the browser bucket credentials.
- **Response.** After preflight, return `200 application/zip`, `Content-Disposition: attachment; filename="resource-<rid>.zip"`, `Cache-Control: private, no-store` and `Accept-Ranges: none`. Use a validated ID, omit unknown Content-Length and disable intermediary compression and buffering. Reject Range requests with 416. Clients can count downloaded bytes and completed entries, but compressed length is unknown. Restart from the beginning after interruption. Seeking or resumable archives need a separate design.

## Resolve and authorize before sending headers

1. Verify the signed request once using [the existing identity, expiry, freshness and resource binding](../../repository_api/auth.py). Reject internal snapshot credentials. Check the current local user, resource, download restrictions and effective read privilege. Require the proxy's existing ListBucket permission for enumeration and HeadObject/GetObject permission for **every** selected file. Apply these checks to the resolved S3 paths under the caller's identity. Never accept a broad service grant as proof of user access.
2. Resolve only logical keys beneath `repo-data/<rid>/data/contents/`. Page through the authorized inventory. Keep metadata buckets, sidecars, private traces, work markers and storage identifiers out of both the archive and error details. Use [valid_path](../../repository_api/models/files.py) for every selector and expanded path. Reject absolute paths, dot segments, encoded traversal, backslashes, control characters, device names and symlinks. Treat JSON names literally without URL decoding. Deduplicate identical keys from overlapping selections. Reject distinct names that collide after Unicode normalization or case folding, and file/directory conflicts. Sort by UTF-8 path. Emit regular files only. Virtual empty folders have no stored entry. Reject an empty result.
3. Bind the complete selection to one consistent inventory. For a draft, require a stable resource mutation revision across paginated enumeration and HEAD checks, or an equivalent writer-coordinated snapshot. A list of independently observed ETags alone cannot guarantee a point-in-time inventory. On a race, fail before output and ask the caller to refresh. For publication, use the frozen inventory and its exact file revisions. Never substitute draft data or silently omit pending files. If the system cannot prove a complete snapshot, decline the request.
4. Pin path, file identity, size, validator, trusted checksum where available and immutable GCS generation for each entry. Resolve snapshot references server-side and reject foreign or unavailable revisions. Read only that generation under a generation precondition. An ETag-only backend must condition every read on the pinned strong validator and identity or fail closed. A replaced file must never splice new bytes into an old entry. A pinned generation may finish only while policy still permits reading it. Never fall back to latest.
5. Before output, return a small structured error with a request ID. Use 400 for malformed selections, 403 for signature or access failure, 404 for missing selections after authorization, 409 for snapshot or name conflicts, 412 for failed validators, 413 for size limits and 429 with Retry-After for throttling. Deny a mixed unauthorized selection as a whole without disclosing which entries exist.

## Stream, cancel and verify

Use one source reader and one incremental ZIP64 writer per download. Read bounded generation-specific chunks, update source checksum and ZIP CRC-32, then write compressed or stored chunks directly to the response. Use UTF-8 names, data descriptors for sizes and CRCs and ZIP64 headers where sizes or offsets may overflow. Verify byte counts and available trusted source checksums before closing an entry. ETags are opaque validators. CRC checks ZIP integrity only. Write the central directory and end records only after every entry succeeds. Keep the preflight plan and directory within a fixed metadata budget. Never stage a complete file or archive on disk, in RAM or in object storage.

Start with STORE for already compressed inputs such as compressed COGs and DEFLATE at a low level for text. Determine compression from trusted format information or a bounded sample. Measure CPU seconds, storage operations, time to first byte and delivered bytes against separate downloads. Include retries and gateway charges when comparing costs.

Recheck active identity, credential expiry, live ACLs and publication restrictions before each object, at bounded intervals during large reads and before finalization. Reuse the verified principal without replaying the original request timestamp. Stop on revocation, expiration or an unavailable authorization service. Bytes already delivered cannot be recalled. On a failed read, checksum mismatch, timeout or disconnect, cancel upstream reads and compression promptly. After headers, reset the stream or close it incompletely. Never append an error file, finalize a partial ZIP or treat HTTP 200 alone as success. Clients should save to a partial name and verify the ZIP end records, entries and CRCs before accepting it.

Bound selector bytes, file count, total source bytes, metadata memory, compression CPU, download duration and concurrent transfers per user, resource and instance. Reserve quota before output and enforce byte and rate limits while streaming. Pause reads on a slow client. Choose limits from measured gateway deadlines, credential lifetime and memory headroom. Reject work that cannot fit. Audit request ID, internal actor and resource IDs, snapshot, counts, bytes read/sent, duration and outcome including cancellation. Exclude secrets, raw selectors and private paths.

## Current gaps

The [S3 edge](../../infra/checkpoint/s3-edge.sh) and [gateway](../../repository_api/gateway.py) do not admit this operation. A future change would need a narrow explicit route before the catch-all handler, with signed-body validation and end-to-end streaming tests. The [GCS adapter](../../repository_api/gcs.py) downloads whole objects and slices ranges in memory. The [storage agent](../../repository_api/object_agent.py) also materializes bodies. Both need bounded, cancellable, generation-pinned reads. Preserve the agent's read scope and keep cloud credentials there. The [existing file route](../../repository_api/routers/files.py) checks individual identities. A metadata generation alone does not establish a retrievable byte snapshot. Verify inventory consistency, historical byte retention, client compatibility and all proxy timeouts before advertising support.

## Acceptance tests for a future implementation

- Extract archives of 1 and 1,000 files with independent ZIP readers. Compare every path, length and SHA-256 to the selected snapshot. Cover nested Unicode names, repeated basenames in different folders, overlaps, empty selections, traversal and collisions.
- Stream a file larger than 4 GiB and a ZIP64 archive through the real gateway to fast and throttled clients. Record peak RSS for proxy, agent and relay. At fixed entry count, memory must stay within the configured budget as file size grows. Confirm no archive object or full temporary copy remains.
- Deny expired, tampered, foreign-resource, restricted and mixed-permission requests before ZIP bytes. Revoke a group grant mid-file, disconnect a client and inject storage failures. Verify bounded cancellation, incomplete output and accurate audit outcomes.
- Replace a draft file during enumeration and during streaming. Verify a consistent pinned result or explicit failure. Repeat a published download after later activity and check the frozen bytes. Simulate a missing pinned generation and confirm no substitution.
- Compare text and compressed COG workloads with direct downloads. Test quota rejection, slow readers, browser attachment handling and unchanged ordinary S3 operations.

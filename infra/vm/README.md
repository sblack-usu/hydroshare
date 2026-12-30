# Scientific pilot operations

The [cost model](../checkpoint/COST.md) covers the two managed HTTPS gateways and one VM. The [cutover record](../checkpoint/VM-GCS.md) describes the operational scope. Do not apply a plan that replaces the existing VM or detaches a disk.

### Local proof

Use a clean checkout with Docker, Compose v2.40 or newer, Node, Python and Git. Reserve loopback ports 19880 and 19881. Run from the repository root.

```sh
sh infra/run/build.sh
bash infra/vm/test.sh
sh infra/vm/test-transfer.sh
```

The first step reuses image tooling. It does not provision infrastructure. For a browser test install tests/ui dependencies and set HEADLESS_CHROME to Chromium. The local overlay connects the agents to an emulator. The application, identity, worker and gateway API paths retain the SQLite schema and local TLS. The transfer harness uses a disposable S3 emulator and fresh GCS emulator. Stop services with the same Compose settings in test.sh after use. The app-only MinIO option remains available in the root local configuration.

### Storage and concurrency

Three separate Unix sockets share operations between callers and storage agents. The API can only signal publication. The proxy verifies SigV4 and the current ACL and can write authored objects, create/delete files conditionally and record intent. Only the worker can publish derived objects and acknowledge pending work. It cannot write resource bytes. Clients never receive Google credentials. The VM agents have read-only root filesystems, no Linux capabilities and no public listener. They use host networking for ADC. The GCE service account is a trust boundary shared by the three agents. Bucket IAM grants it objectUser on these pilot buckets only. Socket permissions and application code separate agent duties within that identity. This is not per-process Google IAM. Keep metadata-server filtering on all application bridges and review the attached identity before reuse.

SQLite BEGIN IMMEDIATE serializes writers across containers on the same local file, including mutation, ACL changes, worker reconciliation and publication reservation. This sacrifices write concurrency across independent resources. Busy timeouts, large batches and SQLite I/O require monitoring. Never share the SQLite file over network storage. The worker rechecks current state against durable per-path intents. Old deliveries are coalesced and duplicate generation promotion is suppressed after an interrupted index update. The queue is advisory. Polling, delayed retries, incomplete marker cleanup and poisoned inputs still need operational monitoring. No additional search fields are indexed.

### Release discipline

Build the allowlisted code archive with bash infra/vm/package.sh using the private verified baseline archive for the provider JAR. Build the companion linux/amd64 image with infra/run/base.Dockerfile and infra/run/app.Dockerfile, using an isolated builder, the matching Vue build and the same revision. Save exactly one image tagged hsbucket-verified followed by a colon and short Git SHA to infra/vm/.private/app.tar.gz. Retain the image and code artifact in a restricted location with their SHA-256 values. No account or secrets file belongs in either artifact.

The existing trial has local protected science.tfvars, Terraform state and release inputs. Run terraform fmt -check, validate, test and review a full plan with that exact state. New repository storage uses repository_gcs and attach_storage_access. Pin state_gib to the existing allocation for any existing stack. Stage only reviewed immutable artifacts in the private release bucket. Changes to metadata_startup_script can force a replacement. For the existing pilot, update only the startup-script metadata key in place using the reviewed rendered script, verify its hash and verify a new full plan has no drift before a controlled restart. Keep rollback copies of the original metadata and volumes. Never log user content, callback parameters or credentials.

The initial transfer assumes unversioned, frozen source buckets. It refuses active or suspended source versioning, changed destinations or extra keys. Migrate a versioned source only after separate history mapping. Verify checksums, file IDs, current and previous manifests, grants, example sessions and public discovery. Check anonymous web redirect, unsigned S3 denial and a signed external S3 byte round trip. Stop and reconcile any post-switch writes before reverting storage. A recovery rehearsal, separate backups and explicit disposal approval are required before retiring retained media.

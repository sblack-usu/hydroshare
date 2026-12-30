# Scientific pilot storage and monthly cost

**Live today.** MinIO on one VM holds both resource files and metadata. The GCS bucket holds the private deployment archive. The two Cloud Run gateways provide HTTPS, IAP for the web application and a separate path to the VM for signed S3 requests. Three reviewers have web access. The S3 URL alone does not identify the storage backend.

**Recommended next step.** Keep the VM and both gateways. Move repository objects to private, versioned GCS buckets after an [isolated rehearsal and separate approval](VM-GCS.md). The VM-free option is deferred. No storage change has been made.

| Monthly USD before credits | Low | Higher |
|---|---:|---:|
| **Proposed VM with GCS** | **64.29** | **255.19** |
| VM with MinIO sized for the same objects and state allowance | 67.14 | 257.19 |
| Historical MinIO estimate with less disk capacity | 62.14 | 252.19 |
| [Deferred VM-free design](#cloud-run-candidate) | 114.67 | 322.76 |

These are list-price scenarios, **not bills or capacity tests**. Targets are below $100 low and around $300 higher. The proposed low case adds **$2.15/month** to the original estimate without shrinking the existing disk. With equal object capacity, modeled GCS costs $2.85 less low and $2.00 less higher than expanding MinIO. The reason to consider GCS is separating repository storage from a VM or disk failure. The databases still need independent recovery tests.

## What was checked

Read-only inspection of `hs-check-scientific` in `cuahsi-workflows` found an e2-standard-2 in us-central1-a, 30 GiB boot and 50 GiB state disks, both balanced. The startup script places Docker volumes on the state disk. Serial startup events reported MinIO running and Atlas Local healthy. The live startup archive SHA-256 matched the inspected release (`64f1f8882591…`). It mounts `objects:/data` and routes `repo-data` and `repo-metadata` to `http://minio:9000`. Both Run gateways use 1 vCPU and 512 MiB. No repository contents, usage totals or billing records were inspected. The higher VM is hypothetical.

## One VM with GCS

Iowa, Linux on demand, 730 hours. Rates checked against the linked provider pages. Totals use unrounded inputs. The same compute, request, download and Atlas Local assumptions apply to both VM storage options.

| Driver | Low | Higher |
|---|---:|---:|
| [E2](https://cloud.google.com/products/compute/pricing/general-purpose) standard-2 (2 vCPU, 8 GiB) $0.06701142/h or standard-4 (4 vCPU, 16 GiB) $0.13402284/h |48.92|97.84|
| [Balanced boot disk](https://cloud.google.com/compute/disks-image-pricing) 30 GiB at $0.000136986/GiB-h |3.00|3.00|
| Balanced state disk 50 GiB at the same rate, including databases, index, Redis, images, logs and headroom |5.00|5.00|
| [VM IPv4](https://cloud.google.com/vpc/network-pricing) $0.005/h |3.65|3.65|
| [Cloud Run gateways](https://cloud.google.com/run/pricing) web + S3 active seconds 8k + 2k or 350k + 150k × ($0.000024 + 0.5 × $0.0000025) |0.25|12.63|
| Web + S3 requests 80k + 20k or 3.5M + 1.5M at $0.40/M |0.04|2.00|
| [North America internet downloads](https://cloud.google.com/vpc/network-pricing) combined 10/900 GiB at $0.12/GiB |1.20|108.00|
| [One active secret](https://cloud.google.com/secret-manager/pricing) $0.06 and 1 GiB release archive $0.02 |0.08|0.08|
| [Regional Standard GCS](https://cloud.google.com/storage/pricing) current files and metadata 40/200 GiB at $0.02/GiB-month |0.80|4.00|
| Retained versions, generation history, temporary markers and soft deletes 10/50 GiB |0.20|1.00|
| Flat namespace Class A writes and lists 150k/2M at $0.005/k |0.75|10.00|
| Class B reads and metadata checks 1M/20M at $0.0004/k |0.40|8.00|
| **Total with Atlas Local** |**64.29**|**255.19**|

GCS charges use average billed bytes over the month. Count each live or retained object once. Include 87,600 monthly lists for a 30-second scan plus pagination, event processing, retries and manifest reads in the operation totals. Upload ingress and same-region GCS-to-VM reads have no separate transfer allowance. Downloads pass through the gateways, so count internet egress once. [Basic IAP](https://cloud.google.com/iap/pricing) and same-region VM-to-Run traffic add no modeled fee. An extra 100 GiB stored adds $2/month, 1M Class A operations $5, and 100 GiB downloaded about $12 at the initial rate.

**MinIO comparison.** The old $62.14/$252.19 model allocated 50/250 GiB total state disk, shared by objects and everything else. It predated the signed edge. Here the same combined Run totals are divided between both edges. Reserving 50 GiB for non-object state and adding 50/250 GiB of objects would require at least 100/300 GiB total on MinIO. Add $5/$25 of disk to the common $62.14/$232.19 base instead of GCS bytes and requests. Filesystem overhead and free-space margins may require more. During a GCS rehearsal keep the original 50 GiB disk intact. Do not assume any refund for freed disk space.

**Search.** Atlas Local shares the VM. Its incremental invoice line is zero but its CPU, memory and index growth compete with extraction and Keycloak. Check suitability and licensing before wider use. [Hosted Atlas Flex](https://www.mongodb.com/docs/atlas/billing/atlas-flex-costs/) would add $8/$30 at the assumed tiers, bringing the VM + GCS totals to $72.29/$285.19 before additional networking. Verify 5 GB capacity, search index and facet support, permitted connectivity and stable egress IP first. No hosted cluster is provisioned.

Exclude credits, discounts, taxes, labor, unusually high logging, extra secrets, cross-region traffic, backups, HA and one-time transfer/rehearsal costs. The higher case assumes the index and databases still fit 50 GiB. Measure rather than assume this. No dedicated NAT or load balancer is included for the VM.

## Validation before a decision

1. Record dated rates, approved project, region, profile, budget alert recipients and shutdown owner. Check billing export availability. Isolate pilot services, VM, disks and buckets in the shared project and report any unallocated SKUs separately. Budget alerts do not cap spend.
2. Measure 24 idle hours, then three days of light use and three of controlled higher traffic within the approved envelope. Record actual requests, Run billable seconds, cold latency, CPU, memory, disk high-water mark, ingress/egress, object versions and sizes, queue depth, task failures and time to searchable results. Exercise both profile settings sequentially on separate volumes. Do not generate 900 GiB just to measure transfer.
3. Reconcile billing export by day, service, region and SKU after billing lag. Separate one-time setup, sustained hourly charges, variable unit costs, credits and actual cash bill. Normalize fixed hours to 730 and multiply measured per-operation costs by agreed workloads. Show idle, both scenarios and sensitivity to database growth, retained history and downloads. Check equivalent service levels before comparing any existing repository bill.
4. Stop if projected spend exceeds the approved envelope, backlog does not drain or access checks fail. Record unattended costs after shutdown, including disks, retained objects and secret versions. Present observed spend alongside estimates and an option to stop.

## Cloud Run candidate

Deferred. The [service and worker-pool plan](../run/README.md) replaces the VM and has no live resources. Its prices are a separate alternative.

<details>
<summary>VM-free cost assumptions and overlap</summary>

The [separate scientific plan](../run/README.md) has no customer-managed VM or standalone disk. These are steady-state **estimates** before credits, in USD per month. Run `python3 infra/run/estimate.py` to reproduce the totals. Both scenarios keep one live worker. The higher scenario changes SQL and worker memory and assumes more traffic. It does not prove capacity.

| Monthly driver in us-central1, 730 hours | Low | Higher |
|---|---:|---:|
| [Cloud SQL PostgreSQL](https://cloud.google.com/sql/pricing) zonal Enterprise db-g1-small at $0.035/h or 1 CPU at $0.0413/h plus 3.75 GiB at $0.007/GiB-h |25.55|49.31|
| SQL SSD 10/40 GiB at $0.17 and backup 5/20 GiB at $0.08 |2.10|8.40|
| [Memorystore](https://cloud.google.com/memorystore/docs/redis/pricing) Basic 1 GiB at $0.049/h |35.77|35.77|
| [Cloud Run worker pool](https://cloud.google.com/run/pricing) 1 CPU at $0.000011244/s and 1/2 GiB at $0.000001235/GiB-s |32.79|36.04|
| Request-billed Cloud Run CPU $0.000024/s, RAM $0.0000025/GiB-s and $0.40/M requests |0.52|24.52|
| [Regional Standard GCS](https://cloud.google.com/storage/pricing) 50/250 GiB at $0.02, including history and soft deletes |1.00|5.00|
| Class A 150k/2M at $0.005/k and B 1M/20M at $0.0004/k |1.15|18.00|
| [Atlas Flex](https://www.mongodb.com/docs/atlas/billing/atlas-flex-costs/) conditional on compatibility, 100/500 ops/s tiers |8.00|30.00|
| [Cloud NAT](https://cloud.google.com/nat/pricing) static IP $0.005/h, allowance of two endpoint equivalents at $0.0014/h each, 1/20 GiB at $0.045 |5.74|6.59|
| North America egress 10/900 GiB at initial $0.12/GiB |1.20|108.00|
| [Registry](https://cloud.google.com/artifact-registry/pricing) 4 GiB at $0.10 plus seven active secret versions at $0.06 and 10k/100k reads at $0.03 per 10k |0.85|1.12|
| **Total** | **114.67** | **322.76** |

Web and Keycloak together consume 2 CPU and 2 GiB for 8k/350k active instance seconds, S3 1 CPU and 1 GiB for 2k/150k, with 0.1M/5M requests combined. Include cold starts in measurements. The worker polls 87,600 times/month at 30 seconds before retries and pagination. [Manual zero](https://docs.cloud.google.com/run/docs/configuring/workerpools/manual-scaling) stops processing. [CPU autoscaling](https://docs.cloud.google.com/run/docs/configuring/workerpools/cpu-autoscaling) requires a positive minimum and does not track queue depth. A 512 MiB pool would save only $1.62/month. Another 1 GiB worker adds $32.79 before traffic and needs concurrency testing.

SQL, Redis, worker and Atlas alone total **$102.11** low. Basic Redis has no HA and shared-core SQL has no SLA. Test the search definition, facets, latency and 5 GB limit in [Iowa](https://www.mongodb.com/docs/atlas/reference/google-gcp/). [Flex](https://www.mongodb.com/docs/atlas/reference/flex-limitations/) requires an approved public TLS endpoint with the NAT IP allowlisted. A [dedicated tier](https://www.mongodb.com/pricing) starting at $56.94 would add at least $48.94 low, subject to regional quote. Validate actual NAT endpoint accounting (gateway charge up to $0.044/h plus address and traffic), PITR logs, disk growth, version retention, build storage, logging, cold starts and cross-provider traffic separately.

Credits are shared across billing accounts' eligible usage. Check remaining Run allowances (180k CPU-s, 360k GiB-s, 2M requests and worker pricing equivalents of 384,204 CPU-s and 728,744 GiB-s), GCS 5 GB and 5k/50k operations, registry 0.5 GB and six secret versions plus 10k reads. Do not assume separate pools or subtract credits in the baseline.

**Overlap was declined.** With the current low baseline the combined monthly rate is about **$176.81** before additional existing S3 usage. A week adds roughly **$26.39** at the new low run rate, plus minimum provider charges, setup, copy traffic and retained assets. The $100 review threshold is already crossed by the candidate alone. Track the new service names and dedicated project resource labels, reconcile billed SKUs and external Atlas charges separately, then compare equivalent workloads after billing lag. No savings or bills have been observed for this plan.

</details>

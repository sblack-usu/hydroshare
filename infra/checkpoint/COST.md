# Cost trial · one independent instance

USD list-price scenarios for us-central1, 730 hours, Linux on demand, one profile running at a time. No discounts, free tiers, shared allocation or measured bill. The discussion targets are **below $100/month** at low usage and **around $300/month** at higher usage. Workloads below are assumptions for sensitivity testing. They do not establish capacity.

## Existing hybrid trial

| Monthly driver | Low | Higher |
| --- | ---: | ---: |
| [E2](https://cloud.google.com/products/compute/pricing/general-purpose) e2-standard-2 (2 vCPU, 8 GiB) at $0.06701142/h or e2-standard-4 (4 vCPU, 16 GiB) at $0.13402284/h | $48.92 | $97.84 |
| [Balanced persistent disk](https://cloud.google.com/compute/disks-image-pricing) at $0.000136986/GiB-hour, 30 GiB boot plus 50 or 250 GiB data | $8.00 | $28.00 |
| [One in-use VM IPv4](https://cloud.google.com/vpc/network-pricing) at $0.005/h for outbound downloads | $3.65 | $3.65 |
| [Request-based Cloud Run](https://cloud.google.com/run/pricing) active instance seconds (10,000 or 500,000) × ($0.000024/vCPU-s + 0.5 × $0.0000025/GiB-s) | $0.25 | $12.63 |
| Run requests at $0.40/million, 100,000 or 5 million | $0.04 | $2.00 |
| [Internet transfer](https://cloud.google.com/vpc/network-pricing) to North America, 10 or 900 GiB at $0.12/GiB | $1.20 | $108.00 |
| [One active secret](https://cloud.google.com/secret-manager/pricing) and [1 GiB Standard release allowance](https://cloud.google.com/storage/pricing) | $0.08 | $0.08 |
| **Estimated total using unrounded rates** | **$62.14** | **$252.19** |

The VM is the cost floor. It includes the API, Vue, SQLite, Keycloak and its PostgreSQL database, S3 proxy, auth, MinIO, Atlas Local, Redis and one polling worker. The identity upgrade uses the existing disk and memory allocation. Peak usage under load still needs measurement. Both the web entry and the optional S3 entry scale down to zero. The estimates predate remote S3 traffic. Add measured S3 requests, compute time, logs and egress before comparing the trial to the review threshold. [Basic IAP](https://cloud.google.com/iap/pricing) and same-region VM↔Run traffic have no separate allowance. No paid connector, NAT gateway, external load balancer or hosted Atlas cluster. Recheck SKU treatment in billing. Even 400 additional GiB at the initial transfer rate adds about $48 before tier adjustments. Running two profiles simultaneously needs two stacks.

Data disk includes container layers, retained generations, object data, indexes, queues and logs. The sizes are allocations, not usable archive capacities. Check available memory and disk after bootstrap. No allowance for unusual logging, build pulls, operations and secret reads below rounding, premium identity features, paid licenses, support, labor, taxes, backups, replication, recovery or managed replacements. Review image support and license terms before inviting colleagues. A single VM failure interrupts service. Price preservation and production service levels separately.

## Cloud Run candidate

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

**Overlap requires approval.** With the current low baseline the combined monthly rate is about **$176.81** before additional existing S3 usage. A week adds roughly **$26.39** at the new low run rate, plus minimum provider charges, setup, copy traffic and retained assets. The $100 review threshold is already crossed by the candidate alone. Track the new service names and dedicated project resource labels, reconcile billed SKUs and external Atlas charges separately, then compare equivalent workloads after billing lag. No savings or bills have been observed for this plan.

## Validation before a decision

1. Record dated rates, approved project, region, profile, budget alert recipients and shutdown owner. Enable billing export before the trial. Budget alerts do not cap spend. Use one dedicated project and capture project totals including unlabelled SKUs.
2. Measure 24 idle hours, then three days of light use and three of controlled higher traffic within the approved envelope. Record actual requests, Run billable seconds, cold latency, CPU, memory, disk high-water mark, ingress/egress, object versions and sizes, queue depth, task failures and time to searchable results. Exercise both profile settings sequentially on separate volumes. Do not generate 900 GiB just to measure transfer.
3. Reconcile billing export by day, service, region and SKU after billing lag. Separate one-time setup, sustained hourly charges, variable unit costs, credits and actual cash bill. Normalize fixed hours to 730 and multiply measured per-operation costs by agreed workloads. Show idle, both scenarios and sensitivity to database growth, retained history and downloads. Check equivalent service levels before comparing any existing repository bill.
4. Stop if projected spend exceeds the approved envelope, backlog does not drain or access checks fail. Record unattended costs after shutdown, including disks, retained objects and secret versions. Present observed spend alongside estimates and an option to stop.

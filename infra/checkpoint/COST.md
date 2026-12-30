# Cost trial · one independent instance

USD list-price scenarios for us-central1, 730 hours, Linux on demand, one profile running at a time. No discounts, free tiers, shared allocation or measured bill. The discussion targets are **below $100/month** at low usage and **around $300/month** at higher usage. Workloads below are assumptions for sensitivity testing. They do not establish capacity.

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

## Validation before a decision

1. Record dated rates, approved project, region, profile, budget alert recipients and shutdown owner. Enable billing export before the trial. Budget alerts do not cap spend. Use one dedicated project and capture project totals including unlabelled SKUs.
2. Measure 24 idle hours, then three days of light use and three of controlled higher traffic within the approved envelope. Record actual requests, Run billable seconds, cold latency, CPU, memory, disk high-water mark, ingress/egress, object versions and sizes, queue depth, task failures and time to searchable results. Exercise both profile settings sequentially on separate volumes. Do not generate 900 GiB just to measure transfer.
3. Reconcile billing export by day, service, region and SKU after billing lag. Separate one-time setup, sustained hourly charges, variable unit costs, credits and actual cash bill. Normalize fixed hours to 730 and multiply measured per-operation costs by agreed workloads. Show idle, both scenarios and sensitivity to database growth, retained history and downloads. Check equivalent service levels before comparing any existing repository bill.
4. Stop if projected spend exceeds the approved envelope, backlog does not drain or access checks fail. Record unattended costs after shutdown, including disks, retained objects and secret versions. Present observed spend alongside estimates and an option to stop.

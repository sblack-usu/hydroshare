# Scientific pilot · one VM with GCS

**Recommended cloud configuration — $64.29/month low, $255.19/month higher.** Keep one application VM, the HTTPS/IAP web gateway and the signed S3 gateway. Store resource files and metadata in private, versioned GCS buckets. These Iowa list-price scenarios are estimates. The targets are below $100 low and around $300 higher.

**Deployment correction pending.** MinIO is for local development only. The temporary pilot still uses it for both repository buckets. Its GCS bucket holds only the release archive. The [storage change](VM-GCS.md) requires separate approval and verified recovery before cutover.

## One VM with GCS

Iowa, Linux on demand, 730 hours. Rates checked against the linked provider pages. Totals use unrounded inputs. Actual consumption and capacity remain unmeasured.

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

**Search.** Atlas Local shares the VM. Its incremental invoice line is zero but its CPU, memory and index growth compete with extraction and Keycloak. Check suitability and licensing before wider use. [Hosted Atlas Flex](https://www.mongodb.com/docs/atlas/billing/atlas-flex-costs/) would add $8/$30 at the assumed tiers, bringing the VM + GCS totals to $72.29/$285.19 before additional networking. Verify 5 GB capacity, search index and facet support, permitted connectivity and stable egress IP first. No hosted cluster is provisioned.

Exclude credits, discounts, taxes, labor, unusually high logging, extra secrets, cross-region traffic, backups, HA and one-time transfer/rehearsal costs. The higher case assumes the index and databases still fit 50 GiB. Measure rather than assume this. No dedicated NAT or load balancer is included for the VM.

## Historical baseline

The [original estimate and deployment evidence](https://github.com/sblack-usu/hydroshare/blob/f22677a9f/infra/checkpoint/COST.md#what-was-checked) used 50/250 GiB of shared disk and modeled $62.14/$252.19. These were never measured bills. With the current 50 GiB state disk retained, GCS adds $2.15 low and $23 higher in storage and operations. The old higher estimate included $20 more disk. Both gateways now share the listed traffic allowance.

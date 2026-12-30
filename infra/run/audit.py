"""Read terraform show -json on stdin. Print counts only, never resource values."""

import json
import sys
from collections import Counter

changes = json.load(sys.stdin)["resource_changes"]
managed = [r for r in changes if r["mode"] == "managed"]
assert managed and all(r["change"]["actions"] == ["create"] for r in managed)
counts = Counter(r["type"] for r in managed)
assert counts["google_cloud_run_v2_worker_pool"] == 1
assert counts["google_cloud_run_v2_service"] == 2
assert counts["google_sql_database_instance"] == 1
assert counts["google_storage_bucket"] == 3
for r in managed:
    kind = r["type"]
    cfg = r["change"]["after"]
    if kind.startswith("google_compute_"):
        assert kind in {
            "google_compute_network",
            "google_compute_subnetwork",
            "google_compute_address",
            "google_compute_global_address",
            "google_compute_router",
            "google_compute_router_nat",
        }
    if kind == "google_cloud_run_v2_service":
        assert cfg["iap_enabled"] == (r["index"] == "web")
        assert cfg["invoker_iam_disabled"] == (r["index"] == "s3")
        assert cfg["template"][0]["scaling"][0]["max_instance_count"] == 1
    if kind == "google_cloud_run_v2_worker_pool":
        assert cfg["scaling"][0]["manual_instance_count"] == 1
    if kind == "google_storage_bucket":
        assert cfg["public_access_prevention"] == "enforced"
    if kind == "google_sql_database_instance":
        assert not cfg["settings"][0]["ip_configuration"][0]["ipv4_enabled"]
print(len(managed), "additions only, VM-free, ingress and storage assertions passed")

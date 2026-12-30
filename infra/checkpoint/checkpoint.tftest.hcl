mock_provider "google" {
  mock_data "google_project" {
    defaults = { number = "123456789000" }
  }
}
variables {
  project        = "example-hs-sandbox"
  colleagues     = ["reviewer@example.org"]
  secret_id      = "synthetic"
  secret_version = 1
  edge_image     = "docker.io/library/nginx@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}
run "private_generic" {
  command = plan
  assert {
    condition     = google_cloud_run_v2_service.web.iap_enabled && google_cloud_run_v2_service.web.template[0].scaling[0].min_instance_count == 0 && google_cloud_run_v2_service.web.template[0].scaling[0].max_instance_count == 2
    error_message = "IAP and bounded on-demand scaling required."
  }
  assert {
    condition     = google_cloud_run_v2_service_iam_member.iap.member == "serviceAccount:service-123456789000@gcp-sa-iap.iam.gserviceaccount.com" && google_iap_web_cloud_run_service_iam_member.colleague["reviewer@example.org"].member == "user:reviewer@example.org"
    error_message = "Restrict invocation to IAP and access to named users."
  }
  assert {
    condition     = google_compute_instance.state.machine_type == "e2-standard-2" && google_compute_disk.data.size == 50 && google_storage_bucket.code.public_access_prevention == "enforced" && google_cloud_run_v2_service.web.name == "hs-check-generic"
    error_message = "Check storage and generic defaults."
  }
  assert {
    condition     = google_cloud_run_v2_service.web.template[0].vpc_access[0].egress == "PRIVATE_RANGES_ONLY" && length(google_cloud_run_v2_service.web.template[0].vpc_access[0].network_interfaces) == 1 && google_compute_network.private.auto_create_subnetworks == false
    error_message = "Use Direct VPC egress through a dedicated network."
  }
  assert {
    condition     = one(google_compute_firewall.run_only.source_ranges) == "10.73.0.0/26" && one(one(google_compute_firewall.run_only.allow).ports) == "8000"
    error_message = "Only the dedicated Run range should reach the internal API."
  }
}
run "scientific" {
  command = plan
  variables {
    profile = "scientific"
    size    = "higher"
  }
  assert {
    condition     = google_compute_disk.data.size == 250 && google_compute_instance.state.machine_type == "e2-standard-4" && google_cloud_run_v2_service.web.name == "hs-check-scientific"
    error_message = "Check scientific profile and higher capacity."
  }
}
run "reject_unsafe_project" {
  command = plan
  variables {
    project = "production-demo"
  }
  expect_failures = [var.project]
}
run "reject_anonymous" {
  command = plan
  variables {
    colleagues = ["allUsers"]
  }
  expect_failures = [var.colleagues]
}
run "signed_s3_only" {
  command = plan
  variables {
    profile   = "scientific"
    remote_s3 = true
  }
  assert {
    condition     = google_cloud_run_v2_service.web.iap_enabled && google_cloud_run_v2_service.s3[0].invoker_iam_disabled && google_cloud_run_v2_service.s3[0].template[0].scaling[0].min_instance_count == 0 && google_cloud_run_v2_service.s3[0].template[0].scaling[0].max_instance_count == 1 && one(google_compute_firewall.s3[0].source_ranges) == "10.73.2.0/26" && one(one(google_compute_firewall.s3[0].allow).ports) == "9000"
    error_message = "Separate signed S3 ingress from IAP and only allow the dedicated subnet to reach the proxy."
  }
}

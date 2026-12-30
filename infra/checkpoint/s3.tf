variable "remote_s3" {
  type        = bool
  default     = false
  description = "Explicit opt-in to public HTTPS ingress for signed S3 data requests only."
}
resource "google_compute_subnetwork" "s3" {
  count         = var.remote_s3 ? 1 : 0
  name          = "${local.name}-s3"
  region        = var.region
  network       = google_compute_network.private.id
  ip_cidr_range = "10.73.2.0/26"
}
resource "google_compute_firewall" "s3" {
  count                   = var.remote_s3 ? 1 : 0
  name                    = "${local.name}-s3"
  network                 = google_compute_network.private.id
  source_ranges           = [google_compute_subnetwork.s3[0].ip_cidr_range]
  target_service_accounts = [google_service_account.state.email]
  allow {
    protocol = "tcp"
    ports    = ["9000"]
  }
}
resource "google_cloud_run_v2_service" "s3" {
  count                = var.remote_s3 ? 1 : 0
  name                 = "${local.name}-s3"
  location             = var.region
  labels               = local.labels
  ingress              = "INGRESS_TRAFFIC_ALL"
  invoker_iam_disabled = true
  deletion_protection  = false
  template {
    service_account                  = google_service_account.edge.email
    timeout                          = "120s"
    max_instance_request_concurrency = 4
    scaling {
      min_instance_count = 0
      max_instance_count = 1
    }
    vpc_access {
      network_interfaces {
        network    = google_compute_network.private.id
        subnetwork = google_compute_subnetwork.s3[0].id
      }
      egress = "PRIVATE_RANGES_ONLY"
    }
    containers {
      image   = var.edge_image
      command = ["/bin/sh", "-ec"]
      args    = [replace(file("${path.module}/s3-edge.sh"), "S3_BACKEND", "${google_compute_address.backend.address}:9000")]
      resources {
        limits   = { cpu = "1", memory = "512Mi" }
        cpu_idle = true
      }
    }
  }
}
output "s3_endpoint" { value = one(google_cloud_run_v2_service.s3[*].uri) }

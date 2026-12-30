# Adapted from CUAHSI/platform-recipes hydroshare/infrastructure/cloud-native/module
# at a6ca120. Prerequisite APIs and IAP service identity are operator-owned.
locals {
  name    = "hs-check-${var.profile}"
  zone    = "${var.region}-${var.zone_suffix}"
  release = "${path.module}/oidc.tgz"
  sha     = fileexists(local.release) ? filesha256(local.release) : "missing"
  labels  = { purpose = "hs-checkpoint", profile = var.profile }
}
data "google_project" "sandbox" {}
resource "google_compute_network" "private" {
  name                    = local.name
  auto_create_subnetworks = false
}
resource "google_compute_subnetwork" "run" {
  name          = "${local.name}-run"
  region        = var.region
  network       = google_compute_network.private.id
  ip_cidr_range = "10.73.0.0/26"
}
resource "google_compute_subnetwork" "state" {
  name                     = "${local.name}-state"
  region                   = var.region
  network                  = google_compute_network.private.id
  ip_cidr_range            = "10.73.1.0/28"
  private_ip_google_access = true
}
resource "google_compute_address" "backend" {
  name         = local.name
  address_type = "INTERNAL"
  subnetwork   = google_compute_subnetwork.state.id
}
resource "google_compute_firewall" "run_only" {
  name                    = "${local.name}-api"
  network                 = google_compute_network.private.id
  source_ranges           = [google_compute_subnetwork.run.ip_cidr_range]
  target_service_accounts = [google_service_account.state.email]
  allow {
    protocol = "tcp"
    ports    = ["8000"]
  }
}
resource "google_service_account" "edge" {
  account_id = "${local.name}-edge"
}
resource "google_service_account" "state" {
  account_id = "${local.name}-state"
}
resource "google_storage_bucket" "code" {
  name                        = "${var.project}-${local.name}-code"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  labels                      = local.labels
}
resource "google_storage_bucket_object" "previous" {
  count  = fileexists("${path.module}/release.tgz") ? 1 : 0
  name   = "${filesha256("${path.module}/release.tgz")}.tgz"
  bucket = google_storage_bucket.code.name
  source = "${path.module}/release.tgz"
  lifecycle {
    prevent_destroy = true
  }
}
resource "google_storage_bucket_object" "current" {
  name   = "${local.sha}.tgz"
  bucket = google_storage_bucket.code.name
  source = local.release
  lifecycle {
    precondition {
      condition     = local.sha != "missing"
      error_message = "Build the reviewed release with sh package.sh before planning."
    }
  }
}
resource "google_storage_bucket_iam_member" "reader" {
  bucket = google_storage_bucket.code.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.state.email}"
}
resource "google_secret_manager_secret_iam_member" "configuration" {
  secret_id = var.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.state.email}"
}
resource "google_cloud_run_v2_service" "web" {
  name                = local.name
  location            = var.region
  labels              = local.labels
  ingress             = "INGRESS_TRAFFIC_ALL"
  iap_enabled         = true
  deletion_protection = false
  template {
    service_account                  = google_service_account.edge.email
    timeout                          = "120s"
    max_instance_request_concurrency = 8
    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }
    vpc_access {
      network_interfaces {
        network    = google_compute_network.private.id
        subnetwork = google_compute_subnetwork.run.id
      }
      egress = "PRIVATE_RANGES_ONLY"
    }
    containers {
      image   = var.edge_image
      command = ["/bin/sh", "-ec"]
      args    = [replace(file("${path.module}/edge.sh"), "BACKEND_IP", google_compute_address.backend.address)]
      resources {
        limits   = { cpu = "1", memory = "512Mi" }
        cpu_idle = true
      }
    }
  }
}
resource "google_cloud_run_v2_service_iam_member" "iap" {
  name     = google_cloud_run_v2_service.web.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "serviceAccount:service-${data.google_project.sandbox.number}@gcp-sa-iap.iam.gserviceaccount.com"
}
resource "google_iap_web_cloud_run_service_iam_member" "colleague" {
  for_each               = var.colleagues
  location               = var.region
  cloud_run_service_name = google_cloud_run_v2_service.web.name
  role                   = "roles/iap.httpsResourceAccessor"
  member                 = "user:${each.value}"
  depends_on             = [google_cloud_run_v2_service_iam_member.iap]
}
resource "google_compute_disk" "data" {
  name   = "${local.name}-data"
  type   = "pd-balanced"
  zone   = local.zone
  size   = var.state_gib
  labels = local.labels
  lifecycle { prevent_destroy = true }
}
resource "google_compute_instance" "state" {
  name                      = local.name
  zone                      = local.zone
  machine_type              = var.size == "low" ? "e2-standard-2" : "e2-standard-4"
  allow_stopping_for_update = true
  labels                    = local.labels
  boot_disk {
    initialize_params {
      image = "ubuntu-os-cloud/ubuntu-2404-lts-amd64"
      size  = 30
      type  = "pd-balanced"
    }
  }
  attached_disk {
    source      = google_compute_disk.data.id
    device_name = "repository"
  }
  network_interface {
    subnetwork = google_compute_subnetwork.state.id
    network_ip = google_compute_address.backend.address
    # Outbound package and container downloads. No external ingress firewall rules.
    access_config {}
  }
  metadata = { block-project-ssh-keys = "true", enable-oslogin = "TRUE" }
  service_account {
    email  = google_service_account.state.email
    scopes = ["cloud-platform"]
  }
  metadata_startup_script = templatefile("${path.module}/startup.sh.tftpl", {
    s3_overlay = var.remote_s3 ? file("${path.module}/s3.yaml") : ""
    origin     = google_cloud_run_v2_service.web.uri
    ip         = google_compute_address.backend.address
    profile    = var.profile
    project    = var.project
    secret     = var.secret_id
    version    = var.secret_version
    bucket     = google_storage_bucket.code.name
    object     = var.vm_release == "" ? google_storage_bucket_object.current.name : google_storage_bucket_object.vm_release[0].name
    sha        = var.vm_release == "" ? local.sha : var.vm_release
    image_sha  = var.vm_image_sha
    vm_stage   = file("${path.module}/../vm/stage.sh")
    vm_smoke   = file("${path.module}/../vm/smoke.py")
    use_gcs    = var.vm_release != ""
  })
  depends_on = [google_storage_bucket_iam_member.reader, google_secret_manager_secret_iam_member.configuration]
}
output "review_url" { value = google_cloud_run_v2_service.web.uri }

# Preserve the first, pre-Keycloak artifact for this trial's rollback. No VM replacement.
moved {
  from = google_storage_bucket_object.release
  to   = google_storage_bucket_object.previous[0]
}

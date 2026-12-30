# Independent staging state. No imports or references to the existing trial state.
terraform {
  required_version = ">= 1.9"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "= 7.46.2"
    }
  }
}
locals {
  project = "cuahsi-workflows"
  region  = "us-central1"
  name    = "hs-science-next"
  roles   = toset(["web", "s3", "worker"])
  origin  = "https://${local.name}-web-${data.google_project.trial.number}.${local.region}.run.app"
  image   = "${local.region}-docker.pkg.dev/${local.project}/${local.name}"
}
provider "google" {
  project = local.project
  region  = local.region
}
data "google_project" "trial" {
  project_id = local.project
}
variable "reviewer" {
  type = string
  validation {
    condition     = var.reviewer == "sblack@cuahsi.org"
    error_message = "Maintain the single approved IAP reviewer."
  }
}
variable "larger" {
  type    = bool
  default = false
}
variable "images" {
  type    = object({ app = string, identity = string })
  default = { app = "candidate", identity = "candidate" }
  validation {
    condition     = alltrue([for tag in values(var.images) : can(regex("^[a-z0-9][a-z0-9.-]{1,62}$", tag))])
    error_message = "Use immutable release tags in the isolated registry."
  }
}
resource "google_project_service" "sql" {
  service            = "sqladmin.googleapis.com"
  disable_on_destroy = false
}
resource "google_artifact_registry_repository" "app" {
  repository_id = local.name
  location      = local.region
  format        = "DOCKER"
  docker_config { immutable_tags = true }
}
resource "google_compute_network" "run" {
  name                    = local.name
  auto_create_subnetworks = false
}
resource "google_compute_subnetwork" "run" {
  name                     = local.name
  region                   = local.region
  network                  = google_compute_network.run.id
  ip_cidr_range            = "10.79.0.0/24"
  private_ip_google_access = true
}
resource "google_compute_global_address" "private" {
  name          = local.name
  purpose       = "VPC_PEERING"
  address_type  = "INTERNAL"
  prefix_length = 20
  network       = google_compute_network.run.id
}
resource "google_service_networking_connection" "psa" {
  network                 = google_compute_network.run.id
  service                 = "servicenetworking.googleapis.com"
  reserved_peering_ranges = [google_compute_global_address.private.name]
}
resource "google_compute_router" "atlas" {
  name    = local.name
  network = google_compute_network.run.id
}
resource "google_compute_address" "atlas" {
  name = local.name
}
resource "google_compute_router_nat" "atlas" {
  name                               = local.name
  router                             = google_compute_router.atlas.name
  nat_ip_allocate_option             = "MANUAL_ONLY"
  nat_ips                            = [google_compute_address.atlas.self_link]
  source_subnetwork_ip_ranges_to_nat = "LIST_OF_SUBNETWORKS"
  subnetwork {
    name                    = google_compute_subnetwork.run.id
    source_ip_ranges_to_nat = ["ALL_IP_RANGES"]
  }
}
resource "google_sql_database_instance" "db" {
  name                = local.name
  database_version    = "POSTGRES_16"
  deletion_protection = true
  depends_on          = [google_project_service.sql, google_service_networking_connection.psa]
  settings {
    edition               = "ENTERPRISE"
    tier                  = var.larger ? "db-custom-1-3840" : "db-g1-small"
    availability_type     = "ZONAL"
    disk_type             = "PD_SSD"
    disk_size             = var.larger ? 40 : 10
    disk_autoresize_limit = var.larger ? 80 : 20
    ip_configuration {
      ipv4_enabled    = false
      private_network = google_compute_network.run.id
      ssl_mode        = "ENCRYPTED_ONLY"
    }
    backup_configuration {
      enabled                        = true
      point_in_time_recovery_enabled = true
      transaction_log_retention_days = 2
    }
    deletion_protection_enabled = true
  }
}
resource "google_sql_database" "database" {
  for_each = toset(["repository", "identity"])
  instance = google_sql_database_instance.db.name
  name     = each.key
}
# FIMBox terraform/redis.tf, d76ca4f. Never share queues or credentials.
resource "google_redis_instance" "queue" {
  name               = local.name
  tier               = "BASIC"
  memory_size_gb     = 1
  redis_version      = "REDIS_7_2"
  authorized_network = google_compute_network.run.id
  connect_mode       = "PRIVATE_SERVICE_ACCESS"
  auth_enabled       = true
  redis_configs      = { maxmemory-policy = "noeviction" }
  depends_on         = [google_service_networking_connection.psa]
}
resource "google_storage_bucket" "store" {
  for_each                    = toset(["data", "metadata", "pending"])
  name                        = "${local.project}-${local.name}-${each.key}"
  location                    = local.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  versioning { enabled = each.key != "pending" }
  lifecycle { prevent_destroy = true }
}
resource "google_service_account" "runtime" {
  for_each   = local.roles
  account_id = "${local.name}-${each.key}"
}
resource "google_storage_bucket_iam_member" "objects" {
  for_each = { for p in setproduct(local.roles, keys(google_storage_bucket.store)) : join("-", p) => p }
  bucket   = google_storage_bucket.store[each.value[1]].name
  role     = each.value[0] == "worker" && each.value[1] == "data" ? "roles/storage.objectViewer" : "roles/storage.objectUser"
  member   = "serviceAccount:${google_service_account.runtime[each.value[0]].email}"
}
output "atlas_allowlist_ip" { value = google_compute_address.atlas.address }
output "app" { value = google_cloud_run_v2_service.http["web"].uri }
output "s3" { value = google_cloud_run_v2_service.http["s3"].uri }

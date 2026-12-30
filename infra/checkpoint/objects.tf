variable "repository_gcs" {
  type    = bool
  default = false
}
variable "attach_storage_access" {
  type    = bool
  default = false
}
variable "state_gib" {
  type    = number
  default = 10
  validation {
    condition     = var.state_gib >= 10 && floor(var.state_gib) == var.state_gib
    error_message = "Use whole GiB, at least 10. Never reduce an existing allocation."
  }
}
resource "google_storage_bucket" "repository" {
  for_each                    = var.repository_gcs ? toset(["data", "metadata", "pending"]) : toset([])
  name                        = "${var.project}-${local.name}-${each.key}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  labels                      = local.labels
  versioning { enabled = each.key != "pending" }
  lifecycle { prevent_destroy = true }
}
resource "google_storage_bucket_iam_member" "agent" {
  for_each = var.attach_storage_access ? google_storage_bucket.repository : {}
  bucket   = each.value.name
  role     = "roles/storage.objectUser"
  member   = "serviceAccount:${google_service_account.state.email}"
}
variable "vm_release" {
  type    = string
  default = ""
  validation {
    condition     = var.vm_release == "" || can(regex("^[a-f0-9]{64}$", var.vm_release))
    error_message = "Expected the verified VM storage release SHA256."
  }
}
resource "google_storage_bucket_object" "vm_release" {
  count  = var.vm_release == "" ? 0 : 1
  name   = "${var.vm_release}.tgz"
  source = "${path.module}/.terraform/vm.tgz"
  bucket = google_storage_bucket.code.name
  lifecycle {
    precondition {
      condition     = var.attach_storage_access && var.repository_gcs && var.remote_s3 && var.profile == "scientific" && var.project == "cuahsi-workflows" && filesha256("${path.module}/.terraform/vm.tgz") == var.vm_release
      error_message = "Check scientific pilot scope, bucket access and release checksum."
    }
  }
}
variable "vm_image_sha" {
  type    = string
  default = ""
  validation {
    condition     = var.vm_image_sha == "" || can(regex("^[a-f0-9]{64}$", var.vm_image_sha))
    error_message = "Use a compressed Docker image SHA-256."
  }
}
resource "google_storage_bucket_object" "vm_image" {
  count  = var.vm_image_sha == "" ? 0 : 1
  name   = "${var.vm_image_sha}.tar.gz"
  source = "${path.module}/../vm/.private/app.tar.gz"
  bucket = google_storage_bucket.code.name
  lifecycle {
    precondition {
      condition     = var.vm_release != "" && filesha256("${path.module}/../vm/.private/app.tar.gz") == var.vm_image_sha
      error_message = "Verify image and VM release first."
    }
  }
}

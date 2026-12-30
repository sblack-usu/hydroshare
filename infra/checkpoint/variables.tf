variable "project" {
  type        = string
  description = "Dedicated nonproduction project approved for this trial."
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.project)) && !can(regex("prod|beta|^hydroshare-403701$", var.project))
    error_message = "Use a dedicated test project. Existing HydroShare projects are excluded."
  }
}
variable "region" {
  type    = string
  default = "us-central1"
}
variable "zone_suffix" {
  type    = string
  default = "a"
}
variable "profile" {
  type    = string
  default = "generic"
  validation {
    condition     = contains(["generic", "scientific"], var.profile)
    error_message = "Choose generic or scientific."
  }
}
variable "colleagues" {
  type        = set(string)
  description = "Named same-organization IAP users. No groups or anonymous grants."
  validation {
    condition     = length(var.colleagues) > 0 && alltrue([for u in var.colleagues : can(regex("^[a-zA-Z0-9._+-]+@[a-zA-Z0-9.-]+[.][a-zA-Z]+$", u))])
    error_message = "Supply individual Workspace addresses."
  }
}
variable "secret_id" {
  type        = string
  description = "Existing Secret Manager secret name in the dedicated project."
  validation {
    condition     = can(regex("^[A-Za-z0-9_-]+$", var.secret_id))
    error_message = "Use the secret name only."
  }
}
variable "secret_version" {
  type = number
  validation {
    condition     = var.secret_version >= 1 && floor(var.secret_version) == var.secret_version
    error_message = "Pin a numbered secret version."
  }
}
variable "size" {
  type    = string
  default = "low"
  validation {
    condition     = contains(["low", "higher"], var.size)
    error_message = "Use low or higher."
  }
}
variable "edge_image" {
  type        = string
  description = "Reviewed official nginx linux/amd64 image by digest."
  validation {
    condition     = can(regex("^docker.io/library/nginx@sha256:[a-f0-9]{64}$", var.edge_image))
    error_message = "Pin a verified official nginx digest."
  }
}

locals {
  # Operators add the first versions out of band. Never generate SQL passwords in state.
  access = {
    web    = toset(["PG_KEY", "SIGN_KEY", "KC_LINK", "KC_SECRET", "KC_DATABASE_PASSWORD", "ATLAS_URI", "REDIS_PASSWORD"])
    s3     = toset(["PG_KEY", "SIGN_KEY"])
    worker = toset(["PG_KEY", "REDIS_PASSWORD", "ATLAS_URI"])
  }
  bindings = merge([for role, names in local.access : { for n in names : "${role}-${n}" => [role, n] }]...)
  env = {
    HS_DATABASE            = "postgres"
    PG_HOST                = google_sql_database_instance.db.private_ip_address
    PG_USER                = "repository"
    PG_SSLMODE             = "require"
    REDIS_HOST             = google_redis_instance.queue.host
    REDIS_PORT             = tostring(google_redis_instance.queue.port)
    REPOSITORY_ORIGIN      = local.origin
    SNAPSHOT_ORIGIN        = local.origin
    PROFILE                = "scientific"
    DOI_MODE               = "mock"
    REQUIRE_VERIFIED_EMAIL = "false"
    HS_GCS_DATA            = google_storage_bucket.store["data"].name
    HS_GCS_METADATA        = google_storage_bucket.store["metadata"].name
    HS_GCS_PENDING         = google_storage_bucket.store["pending"].name
    AUTH_SERVICE_URL       = "http://127.0.0.1:8001"
    HS_PROXY_URL           = "http://127.0.0.1:9000"
    KC_INTERNAL            = "http://127.0.0.1:8081"
  }
}
resource "google_secret_manager_secret" "secret" {
  for_each  = local.access.web
  secret_id = "${local.name}-${lower(replace(each.key, "_", "-"))}"
  replication {
    auto {}
  }
}
resource "google_secret_manager_secret_iam_member" "read" {
  for_each  = local.bindings
  secret_id = google_secret_manager_secret.secret[each.value[1]].id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.runtime[each.value[0]].email}"
}
resource "google_cloud_run_v2_service" "http" {
  for_each             = toset(["web", "s3"])
  name                 = "${local.name}-${each.key}"
  location             = local.region
  ingress              = "INGRESS_TRAFFIC_ALL"
  iap_enabled          = each.key == "web"
  invoker_iam_disabled = each.key == "s3"
  deletion_protection  = true
  template {
    service_account                  = google_service_account.runtime[each.key].email
    timeout                          = "180s"
    max_instance_request_concurrency = 4
    scaling {
      min_instance_count = 0
      max_instance_count = 1
    }
    vpc_access {
      network_interfaces {
        network    = google_compute_network.run.id
        subnetwork = google_compute_subnetwork.run.id
      }
      egress = each.key == "web" ? "ALL_TRAFFIC" : "PRIVATE_RANGES_ONLY"
    }
    containers {
      name  = "app"
      image = "${local.image}/app:${var.images.app}"
      args  = [each.key]
      ports { container_port = 8080 }
      resources {
        limits   = { cpu = "1", memory = "1Gi" }
        cpu_idle = true
      }
      dynamic "env" {
        for_each = local.env
        content {
          name  = env.key
          value = env.value
        }
      }
      dynamic "env" {
        for_each = setsubtract(local.access[each.key], ["KC_DATABASE_PASSWORD"])
        content {
          name = env.key
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.secret[env.key].secret_id
              version = "1"
            }
          }
        }
      }
    }
    dynamic "containers" {
      for_each = each.key == "web" ? [1] : []
      content {
        name  = "identity"
        image = "${local.image}/identity:${var.images.identity}"
        resources {
          limits   = { cpu = "1", memory = "1Gi" }
          cpu_idle = true
        }
        dynamic "env" {
          for_each = {
            KC_DB_URL           = "jdbc:postgresql://${google_sql_database_instance.db.private_ip_address}:5432/identity?sslmode=require"
            KC_DB_USERNAME      = "identity"
            KC_DB_POOL_MAX_SIZE = "5"
            KC_HOSTNAME         = "${local.origin}/auth"
            APP_ORIGIN          = local.origin
            JAVA_OPTS_KC_HEAP   = "-Xms96m -Xmx512m"
          }
          content {
            name  = env.key
            value = env.value
          }
        }
        dynamic "env" {
          for_each = { KC_DB_PASSWORD = "KC_DATABASE_PASSWORD", KC_LINK = "KC_LINK", KC_SECRET = "KC_SECRET" }
          content {
            name = env.key
            value_source {
              secret_key_ref {
                secret  = google_secret_manager_secret.secret[env.value].secret_id
                version = "1"
              }
            }
          }
        }
      }
    }
  }
  depends_on = [google_secret_manager_secret_iam_member.read, google_storage_bucket_iam_member.objects, google_compute_router_nat.atlas]
}
resource "google_cloud_run_v2_service_iam_member" "iap" {
  name     = google_cloud_run_v2_service.http["web"].name
  location = local.region
  role     = "roles/run.invoker"
  member   = "serviceAccount:service-${data.google_project.trial.number}@gcp-sa-iap.iam.gserviceaccount.com"
}
resource "google_iap_web_cloud_run_service_iam_member" "review" {
  cloud_run_service_name = google_cloud_run_v2_service.http["web"].name
  location               = local.region
  role                   = "roles/iap.httpsResourceAccessor"
  member                 = "user:${var.reviewer}"
  depends_on             = [google_cloud_run_v2_service_iam_member.iap]
}

# FIMBox d76ca4f terraform/cloudrun_worker.tf, combined HydroShare extract and s3_events queues.
resource "google_cloud_run_v2_worker_pool" "events" {
  name                = "${local.name}-events"
  location            = local.region
  deletion_protection = true
  scaling { manual_instance_count = 1 }
  template {
    service_account = google_service_account.runtime["worker"].email
    vpc_access {
      network_interfaces {
        network    = google_compute_network.run.id
        subnetwork = google_compute_subnetwork.run.id
      }
      egress = "ALL_TRAFFIC"
    }
    containers {
      image = "${local.image}/app:${var.images.app}"
      args  = ["worker"]
      resources {
        limits = { cpu = "1", memory = var.larger ? "2Gi" : "1Gi" }
      }
      dynamic "env" {
        for_each = local.env
        content {
          name  = env.key
          value = env.value
        }
      }
      dynamic "env" {
        for_each = local.access.worker
        content {
          name = env.key
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.secret[env.key].secret_id
              version = "1"
            }
          }
        }
      }
    }
  }
  depends_on = [google_secret_manager_secret_iam_member.read, google_storage_bucket_iam_member.objects, google_compute_router_nat.atlas]
}

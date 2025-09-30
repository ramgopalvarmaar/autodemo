# Terraform configuration for AutoDemo GCP infrastructure
terraform {
  required_version = ">= 1.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# Variables
variable "project_id" {
  description = "The GCP project ID"
  type        = string
}

variable "region" {
  description = "The GCP region"
  type        = string
  default     = "us-central1"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "prod"
}

# Storage buckets
resource "google_storage_bucket" "autodemo_storage" {
  name          = "${var.project_id}-autodemo-storage"
  location      = var.region
  storage_class = "STANDARD"

  versioning {
    enabled = true
  }

  lifecycle_rule {
    condition {
      age = 7
    }
    action {
      type          = "SetStorageClass"
      storage_class = "NEARLINE"
    }
  }

  lifecycle_rule {
    condition {
      age = 30
    }
    action {
      type          = "SetStorageClass"
      storage_class = "COLDLINE"
    }
  }

  lifecycle_rule {
    condition {
      age = 90
    }
    action {
      type = "Delete"
    }
  }
}

resource "google_storage_bucket" "autodemo_backup" {
  name          = "${var.project_id}-autodemo-backup"
  location      = var.region
  storage_class = "STANDARD"

  versioning {
    enabled = true
  }

  lifecycle_rule {
    condition {
      age = 90
    }
    action {
      type = "Delete"
    }
  }
}

# Cloud Run services
resource "google_cloud_run_v2_service" "autodemo_backend" {
  name     = "autodemo-backend"
  location = var.region

  template {
    containers {
      image = "gcr.io/${var.project_id}/autodemo-backend:latest"
      
      resources {
        limits = {
          cpu    = "2"
          memory = "2Gi"
        }
      }

      env {
        name  = "GEMINI_API_KEY"
        value = var.gemini_api_key
      }

      env {
        name  = "AUTODEMO_CORS_ORIGINS"
        value = "https://${google_cloud_run_v2_service.autodemo_frontend.uri}"
      }

      env {
        name  = "WORK_DIR"
        value = "/tmp/jobs"
      }
    }

    scaling {
      min_instance_count = 0
      max_instance_count = 10
    }

    timeout = "3600s"
  }

  traffic {
    percent = 100
    type    = "TRAFFIC_ALLOCATION_TYPE_LATEST"
  }
}

resource "google_cloud_run_v2_service" "autodemo_frontend" {
  name     = "autodemo-frontend"
  location = var.region

  template {
    containers {
      image = "gcr.io/${var.project_id}/autodemo-frontend:latest"
      
      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
      }

      env {
        name  = "NEXT_PUBLIC_API_URL"
        value = google_cloud_run_v2_service.autodemo_backend.uri
      }
    }

    scaling {
      min_instance_count = 0
      max_instance_count = 5
    }
  }

  traffic {
    percent = 100
    type    = "TRAFFIC_ALLOCATION_TYPE_LATEST"
  }
}

# IAM bindings
resource "google_cloud_run_service_iam_binding" "autodemo_backend_public" {
  location = google_cloud_run_v2_service.autodemo_backend.location
  service  = google_cloud_run_v2_service.autodemo_backend.name
  role     = "roles/run.invoker"
  members  = ["allUsers"]
}

resource "google_cloud_run_service_iam_binding" "autodemo_frontend_public" {
  location = google_cloud_run_v2_service.autodemo_frontend.location
  service  = google_cloud_run_v2_service.autodemo_frontend.name
  role     = "roles/run.invoker"
  members  = ["allUsers"]
}

# Secret Manager for API keys
resource "google_secret_manager_secret" "gemini_api_key" {
  secret_id = "gemini-api-key"

  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "gemini_api_key" {
  secret      = google_secret_manager_secret.gemini_api_key.id
  secret_data = var.gemini_api_key
}

# Variables for secrets
variable "gemini_api_key" {
  description = "Gemini API key"
  type        = string
  sensitive   = true
}

# Outputs
output "backend_url" {
  value = google_cloud_run_v2_service.autodemo_backend.uri
}

output "frontend_url" {
  value = google_cloud_run_v2_service.autodemo_frontend.uri
}

output "storage_bucket" {
  value = google_storage_bucket.autodemo_storage.name
}

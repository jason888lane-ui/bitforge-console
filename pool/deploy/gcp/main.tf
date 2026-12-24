terraform {
  required_version = ">= 1.6.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
  zone    = var.zone
}

resource "google_compute_address" "pool" {
  name   = "${var.name}-ip"
  region = var.region
}

resource "google_compute_disk" "data" {
  name = "${var.name}-data"
  type = "pd-balanced"
  zone = var.zone
  size = var.data_disk_gb
}

resource "google_compute_instance" "pool" {
  name         = var.name
  machine_type = var.machine_type
  zone         = var.zone
  tags         = ["bitforge-pool"]

  boot_disk {
    initialize_params {
      image = "ubuntu-os-cloud/ubuntu-2404-lts-amd64"
      size  = 30
      type  = "pd-balanced"
    }
    auto_delete = true
  }

  attached_disk {
    source      = google_compute_disk.data.id
    device_name = "bitforge-data"
    mode        = "READ_WRITE"
  }

  network_interface {
    network = var.network
    access_config {
      nat_ip = google_compute_address.pool.address
    }
  }

  metadata_startup_script = file("${path.module}/startup.sh")

  service_account {
    scopes = ["https://www.googleapis.com/auth/logging.write", "https://www.googleapis.com/auth/monitoring.write"]
  }

  scheduling {
    automatic_restart   = true
    on_host_maintenance = "MIGRATE"
  }

  labels = {
    app         = "bitforge-pool"
    environment = var.environment
  }

  depends_on = [google_compute_firewall.stratum, google_compute_firewall.ssh]
}

resource "google_compute_firewall" "stratum" {
  name        = "${var.name}-stratum"
  network     = var.network
  target_tags = ["bitforge-pool"]

  allow {
    protocol = "tcp"
    ports    = ["3333", "3339", "3340", "3349"]
  }

  source_ranges = ["0.0.0.0/0"]
  description   = "Public Bitcoin Stratum V1/V2 Solo and PPLNS listeners only"
}

resource "google_compute_firewall" "ssh" {
  name        = "${var.name}-ssh"
  network     = var.network
  target_tags = ["bitforge-pool"]

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }

  source_ranges = [var.admin_cidr]
  description   = "SSH restricted to the administrator-supplied CIDR"
}

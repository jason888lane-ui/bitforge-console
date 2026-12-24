variable "project_id" {
  description = "Existing Google Cloud project with billing enabled."
  type        = string
}

variable "region" {
  type    = string
  default = "us-central1"
}

variable "zone" {
  type    = string
  default = "us-central1-a"
}

variable "name" {
  type    = string
  default = "bitforge-pool"
}

variable "machine_type" {
  description = "Starter production-pilot shape; resize after measured load testing."
  type        = string
  default     = "e2-standard-4"
}

variable "data_disk_gb" {
  description = "Persistent Docker, Bitcoin, PostgreSQL and Valkey data disk."
  type        = number
  default     = 300
}

variable "network" {
  type    = string
  default = "default"
}

variable "admin_cidr" {
  description = "Your public IP in CIDR form, for example 203.0.113.10/32. Never use 0.0.0.0/0."
  type        = string

  validation {
    condition     = can(regex("^([0-9]{1,3}\\.){3}[0-9]{1,3}/([0-9]|[12][0-9]|3[0-2])$", var.admin_cidr)) && var.admin_cidr != "0.0.0.0/0"
    error_message = "admin_cidr must be one IPv4 CIDR and must not allow SSH from the whole internet."
  }
}

variable "environment" {
  type    = string
  default = "pilot"
}

output "pool_public_ip" {
  value       = google_compute_address.pool.address
  description = "Configure miner Stratum endpoints to this static IP after the pool is deployed and tested."
}

output "ssh_command" {
  value       = "gcloud compute ssh ${google_compute_instance.pool.name} --zone ${var.zone} --project ${var.project_id}"
  description = "SSH command for the administrator."
}

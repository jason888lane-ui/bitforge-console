# BITFORGE Console

Static HTML/CSS/JavaScript operations interface for the Bitforge Bitcoin mining pool.

## Google Cloud architecture

- **Dashboard:** containerized static site on Google Cloud Run.
- **Bitcoin Core + Stratum:** persistent Compute Engine VM with durable SSD storage. Do not use Cloud Run for Stratum TCP listeners or the Bitcoin Core data directory.
- **API:** private FastAPI service on the persistent host or a separately secured service. Do not put the backend bearer token in browser JavaScript.
- **Database:** PostgreSQL is the intended durable accounting store. The current backend's SQLite implementation is not a production multi-process accounting database.
- **Secrets:** Secret Manager or tightly scoped VM service-account access. Never commit RPC credentials, payout keys, API tokens, or wallet seed material.

## Deploy dashboard to Cloud Run

The GitHub Actions workflow `.github/workflows/deploy-cloud-run.yml` builds the container and deploys it to Cloud Run using Workload Identity Federation.

Configure these GitHub repository secrets:

- `GCP_PROJECT_ID`: Google Cloud project ID.
- `GCP_WIF_PROVIDER`: full Workload Identity Provider resource name.
- `GCP_DEPLOY_SERVICE_ACCOUNT`: deploy service account email.
- `GCP_REGION`: deployment region (for example `us-central1`).

The deploy service account should have only the permissions needed to submit builds and deploy the named Cloud Run service. Configure Workload Identity Federation with a GitHub repository/branch condition; do not use a long-lived service-account JSON key.

The static dashboard container is only the web interface. It does not deploy Bitcoin Core, Stratum, the API, or the database. The dashboard intentionally does not send protected API tokens from browser code.

## Local container test

```bash
docker build -t bitforge-console .
docker run --rm -p 8080:8080 bitforge-console
```

Open `http://localhost:8080`.

## Production release gate

The current backend has documented blockers: full-block submission is incomplete, payout broadcasting is not implemented, Stratum and accounting require adversarial and end-to-end tests, and the backend repository is archived. Do not accept real ASIC hashpower, hold customer funds, or promise payouts until those blockers are resolved and independently tested.

## Network boundaries

- Never expose Bitcoin Core RPC (8332) to the public internet.
- Stratum TCP ingress must terminate on a persistent TCP-capable host, not a static Cloud Run frontend.
- Keep operator APIs private; enforce authentication, authorization, rate limiting, audit logging, and TLS.
- Use durable disks and verified off-host backups for blockchain and accounting data.

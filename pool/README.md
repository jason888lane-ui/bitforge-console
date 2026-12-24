# BITFORGE Pool Core

A clean rebuild of the BITFORGE mining-pool backend. This service is intentionally separated from the static console.

## Current implementation stage

This initial foundation provides:
- FastAPI service with authenticated operational endpoints.
- Bitcoin Core JSON-RPC client supporting cookie or username/password authentication.
- Read-only node health and network inspection.
- Explicit safety gates: block submission and payouts are disabled by default.
- PostgreSQL migration defining worker sessions, share records, block states, an idempotent satoshi ledger, and payout batch records.
- Unit tests for configuration, JSON-RPC request/response validation, cookie authentication, API authentication, and read-only node routes.

It is **not yet a production mining pool**. Stratum V1/V2, share validation, full block assembly/submission, durable share accounting, payout signing, reorg reconciliation, and operational hardening remain required before launch.

## Database schema

The first PostgreSQL migration is `migrations/001_pool_ledger.sql`. Apply it to a dedicated PostgreSQL database with a migration role:

```bash
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f migrations/001_pool_ledger.sql
```

The schema stores monetary values as integer satoshis, deduplicates Stratum submissions, and gives ledger and payout operations idempotency keys. It is a persistence foundation only: the API does not yet write to these tables, calculate PPLNS/FPPS rewards, or sign/broadcast payouts.

## Local development

Python 3.12+ is recommended.

```bash
cd pool
python -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
uvicorn bitforge_pool.main:app --host 127.0.0.1 --port 8000
```

Operational endpoints require `BITFORGE_API_TOKEN`:
- `GET /health` — process health only.
- `GET /api/v1/node/status` — authenticated Bitcoin Core status.
- `GET /api/v1/node/template` — authenticated read-only getblocktemplate probe.

Never expose Bitcoin Core RPC to the public internet. Keep credentials in a secret manager or protected environment file. Do not put RPC credentials, API tokens, wallet keys, or seed phrases in frontend code.

## Deployment target

Use a dedicated GCP Compute Engine VM with persistent disk for Bitcoin Core and the Stratum TCP listener. Use managed PostgreSQL for pool state. The console may be deployed separately. Do not deploy the mining node or Stratum listener as a serverless HTTP-only service.

## Mainnet gate

Keep block submission and payouts disabled until complete block construction, consensus validation, independent accounting tests, reorg handling, signer threat model, backups, security review, and signet/regtest interoperability are proven.

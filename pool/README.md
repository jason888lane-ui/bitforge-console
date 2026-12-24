# BITFORGE Bitcoin Mining Pool

BITFORGE is being assembled as a deployable Bitcoin pool stack, not as a hand-written Stratum implementation. The production mining data plane is pinned to the Blitzpool Rust engine; the small Python service in this directory is an operator-facing read-only health/RPC adapter.

## Engine selection

The engine is pinned as a Git submodule at engine/blitzpool, release 2.4.6, commit 77782d286c9a9a883001146a89a1b05652ceb402. It provides Bitcoin Stratum V1 and V2, vardiff, worker/session handling, Bitcoin Core v31/v32 template integration over IPC/TDP, PPLNS coinbase payouts, a PostgreSQL/Redis-backed split-role architecture, and confirmation-gated orphan-safe settlement. Its release notes include schema migrations and upgrade requirements.

**Payout-model limitation:** this engine provides Solo and PPLNS-style non-custodial coinbase payouts, not FPPS. FPPS is not enabled or represented as implemented in BITFORGE. Adding FPPS would require a separately specified, funded payout-risk model, audited expected-value calculations, fee treatment, reserve controls, and reconciliation. Do not promise FPPS until that work is complete.

**License:** the engine is AGPL-3.0-or-later. If BITFORGE modifies or operates a network service based on it, comply with the AGPL source-availability requirements and retain notices. Review the license before commercial deployment.

## Repository layout

- engine/blitzpool/ — pinned upstream Bitcoin mining engine (submodule).
- src/bitforge_pool/ — BITFORGE operator API adapter; read-only node inspection only.
- tests/ — adapter and RPC tests.
- .env.example — local adapter settings.

The adapter does not duplicate the engine's accounting database. The engine owns its PostgreSQL migrations and Redis streams. Do not apply an independent BITFORGE ledger schema to the engine database.

## Deploy

Follow the [BITFORGE regtest and GCP deployment runbook](deploy/README.md). A starter regtest TOML file is provided at deploy/bitforge.regtest.toml.example; copy it into the submodule's simple-setup directory and replace every placeholder before starting services.

## Clone

```bash
git clone --branch codex/bitforge-new-pool-core --recurse-submodules https://github.com/jason888lane-ui/bitforge-console.git
cd bitforge-console/pool/engine/blitzpool
git checkout 77782d286c9a9a883001146a89a1b05652ceb402
```

Read the pinned engine's README.md, DEPLOYMENT.md, and release upgrade notes before deploying. The recommended production topology uses Bitcoin Core v31/v32 with IPC enabled, PostgreSQL, Redis, and separate front/API/payout/stats/notify roles as appropriate.

## Adapter development

Python 3.12+ is recommended.

```bash
cd pool
python -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
uvicorn bitforge_pool.main:app --host 127.0.0.1 --port 8000
```

The adapter exposes:
- `GET /health` — process health only.
- `GET /api/v1/node/status` and `/api/v1/node/template` — authenticated read-only Bitcoin Core inspection.
- `GET /api/v1/pool/health`, `/summary`, `/shares`, `/workers`, `/accepted`, `/rejected`, and `/info` — authenticated read-only proxy routes to the private Blitzpool API.

Never expose Bitcoin Core RPC or IPC publicly. Keep RPC credentials, API tokens, wallet files, private keys, and seed phrases out of source control and frontend code.

## Release gate

The presence of the upstream engine does not make BITFORGE production-ready by itself. Before mainnet service: build and run the pinned engine, validate its regtest/signet flows, verify miner connection and accepted/rejected shares, confirm block propagation and maturity/reorg handling, test PostgreSQL/Redis restore, review payout coinbase outputs and fee configuration, run load/security tests, and complete a capped pilot. No FPPS or custodial payout claim is permitted until separately implemented and audited.

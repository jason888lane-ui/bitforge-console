# NORTHHASH

Bitcoin mining infrastructure for independent miners, hosting operators, and mining farms.

This directory is the first implementation foundation inside the existing Bitforge Console repository. The original console remains untouched. NORTHHASH is being introduced on the `northhash-foundation` branch.

## Current scope

- FastAPI control-plane API
- PostgreSQL-backed miner registry
- Bearer-token protection for write and operational endpoints
- Docker Compose development stack with PostgreSQL and a Bitcoin Core **regtest** node
- Health and miner inventory endpoints
- Public-facing pre-release landing page at `site/index.html`

## Not production mining yet

This foundation does **not** currently accept real ASIC shares, construct/submit mainnet blocks, calculate pool rewards, or issue payouts. There is no production Stratum V1/V2 gateway in this first commit. Do not point real miners at it or advertise payouts until those components are implemented, security-reviewed, and tested end to end.

## Quick start

1. Copy `.env.example` to `.env`.
2. Replace all placeholder passwords and tokens with long, unique random values. Keep `.env` private.
3. Run `docker compose up --build -d` from this directory.
4. Check `GET http://localhost:8080/health`.
5. Load the environment variables in your shell before making authenticated requests:

```bash
set -a
. ./.env
set +a
curl -X POST http://localhost:8080/api/workers \
  -H "Authorization: Bearer $NORTHHASH_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"worker_name":"test-rig-01","model":"test-device","firmware":"manual","source":"operator-enrolled"}'
```

List miners with `GET /api/workers` and the same authorization header.

## Services

- API: `8080`
- PostgreSQL: internal Docker network only
- Bitcoin Core: regtest only; RPC remains internal and is not published to the host

The regtest node is for integration development, not mainnet mining. Use durable SSD-backed storage for any later full-node deployment.

## Security boundaries

- Never expose Bitcoin Core RPC to the public internet.
- Use TLS/reverse proxy and a secrets manager before any internet-facing deployment.
- Miner discovery must be opt-in and limited to networks the operator owns or is authorized to manage. This build uses explicit enrollment, not network scanning.
- AI may recommend operational changes; it must not control private keys, sign payouts, or autonomously move funds.
- Firmware updates and miner configuration changes require owner authorization and audit logging.

## Planned milestones

1. API, database, deployment and observability foundation.
2. Authenticated Stratum V1 gateway with share validation and test vectors.
3. Bitcoin Core template handling, coinbase/merkle construction and regtest block-submission tests.
4. Durable share ledger, transparent reward accounting and independently verifiable payout statements.
5. Stratum V2 integration using a maintained implementation and interoperability tests.
6. Opt-in miner adapters for BraiinsOS, stock ASIC firmware and other supported interfaces.
7. AI-assisted monitoring, anomaly detection and predictive maintenance with human approval gates.
8. Mainnet security review, load tests, incident response and staged launch.

## License and status

Pre-release development software. No uptime, profitability, rewards, or payout guarantees.

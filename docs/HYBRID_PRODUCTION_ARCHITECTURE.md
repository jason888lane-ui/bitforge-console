# BITFORGE Hybrid Production Architecture

**Status:** Architecture baseline, not a production-readiness declaration  
**Decision:** Replit control plane + independently operated Bitcoin mining data plane  
**Objectives:** Operate BITFORGE-owned ASICs and onboard customer-owned ASICs  
**Version:** 1.0

## 1. Executive decision

BITFORGE is split into two independently deployable planes:

- **Control plane (Replit):** customer-facing web application, administration, account and worker management, pool configuration, reporting, billing integration, support workflows, and read-only operational views.
- **Mining data plane (dedicated Linux infrastructure):** Stratum TCP endpoints, ASIC sessions, job distribution, share validation, Bitcoin Core connectivity, block-candidate assembly and submission, and payout execution controls.

Replit is not the Stratum host, Bitcoin full-node host, payout signer, or durable source of truth for mining shares. A Replit outage must not stop miners from hashing or prevent the data plane from safely recording accepted work.

The existing static console remains a separate frontend deployment. The existing archived `bitforge-backend` repository is the mining implementation reference and must be deliberately restored or migrated before production code changes are made. The separate `bitforge-omega-quant` repository is not part of this system.

### Existing backend audit snapshot

The archived backend is not an empty prototype. Its Stratum module already implements subscription and authorization, extranonce allocation, difficulty/job notifications, share validation, coinbase construction (including witness-commitment handling), candidate block assembly, and a `submitblock` call guarded by `BITFORGE_ENABLE_BLOCK_SUBMISSION`. It also contains an initial PPLNS allocation routine.

However, the management REST API's `/jobs` and `/shares` routes remain header-only and explicitly report block submission as not implemented. The Stratum path still needs independent protocol and Bitcoin test vectors, end-to-end submission tests, durable event delivery, robust reorg/reconciliation handling, multi-tenant isolation, and production database/payout controls. Existing code is a foundation to audit and test, not a production certification.

## 2. System topology

```text
                         CUSTOMERS / OPERATORS
                                  |
                          HTTPS / WebAuthn
                                  |
                    +---------------------------+
                    | Replit: CONTROL PLANE     |
                    |---------------------------|
                    | Web app / Admin console   |
                    | FastAPI management API    |
                    | Tenant & worker accounts  |
                    | Pool config / reporting   |
                    | Customer onboarding       |
                    +-------------+-------------+
                                  |
                      authenticated HTTPS API
                      + signed event ingestion
                                  |
             +--------------------+--------------------+
             |                                         |
    +--------v---------+                      +--------v---------+
    | PostgreSQL       |                      | Event/Job Broker  |
    | durable ledger   |                      | optional at scale |
    | tenants/workers  |                      | retry + backoff   |
    | shares/payouts   |                      +------------------+
    +------------------+
             ^
             | durable event batches / reconciliation
             |
    +--------+---------------------------------------------------+
    | DEDICATED LINUX MINING DATA PLANE                           |
    |                                                            |
    |  Public TCP endpoint                                       |
    |       |                                                    |
    |  Stratum V1 gateway (TLS where supported)                  |
    |       |                                                    |
    |  auth -> sessions -> vardiff -> job distribution           |
    |       |                                                    |
    |  share validator -> duplicate/stale checks                 |
    |       |                                                    |
    |  block candidate assembler -> Bitcoin Core RPC             |
    |                                      |                     |
    |                             getblocktemplate / submitblock  |
    |                                                            |
    |  local durable spool + outbox + health/metrics              |
    +-------------------------------+----------------------------+
                                    |
                         private RPC network only
                                    |
                          +---------v---------+
                          | Bitcoin Core      |
                          | mainnet full node |
                          | durable chain DB  |
                          +-------------------+
                                    |
                          Bitcoin P2P network

    ASIC miners connect directly to the dedicated Stratum TCP endpoint.
    The Replit control plane never sits in the per-share network path.
```

## 3. Workload placement

| Workload | Placement | Reason |
|---|---|---|
| Public website and customer dashboard | Existing static console / Replit web app | HTTP workload |
| Customer identity and administration API | Replit deployment | HTTP control plane |
| Tenant, worker, share summary and payout ledger | Managed PostgreSQL | Durable transactional state |
| Stratum V1 TCP gateway | Dedicated Linux host(s) | Persistent arbitrary TCP sockets |
| Bitcoin Core mainnet node | Dedicated Linux host, private network | Persistent disk, P2P and RPC |
| Job distribution and share validation | Mining data plane | Low latency and miner-session affinity |
| Block assembly and submitblock | Mining data plane | Must remain close to Bitcoin Core |
| Payout construction and approval | Isolated payout service | Financial key and authorization boundary |
| Logs, metrics and alerts | External observability service | Independent incident visibility |

Replit may run the web/API control plane only. Do not assume a Replit web deployment provides a public arbitrary-TCP Stratum listener, persistent full-node storage, or a suitable continuously running Bitcoin daemon. Confirm current Replit deployment limits before each deployment.

## 4. Network and security boundaries

### Public ingress

- HTTPS only for the web app and control API.
- Stratum TCP exposed only on explicitly configured mining ports on the dedicated host.
- Use a static address, host firewall, connection limits, per-IP rate limits, and DDoS mitigation suitable for raw TCP.
- Add Stratum TLS on a separately documented port when miner firmware supports it.
- Do not place ordinary Stratum TCP behind a standard HTTP reverse proxy.
- Do not expose Bitcoin Core RPC (normally 8332) to the public internet.

### Private service network

- Stratum gateway to Bitcoin Core RPC: private interface or private overlay only.
- Stratum gateway to event ingestion: authenticated outbound HTTPS.
- Replit to data plane: authenticated management API, never direct node RPC.
- Use separate credentials per service and rotate them.
- Restrict RPC methods and source addresses wherever the node architecture permits.

### Identity and secrets

- Customer identity is tenant-scoped; every worker belongs to one tenant.
- ASIC credentials are unique per worker and stored as strong salted password hashes or equivalent one-way verifiers.
- Admin access requires MFA and role-based authorization.
- Replit secrets hold only control-plane credentials. No Bitcoin private keys, seed phrases, wallet descriptors with signing authority, or node RPC passwords in frontend code or source control.
- Use a dedicated payout signer or isolated wallet process with explicit approval limits.
- Redact credentials, authorization headers, worker passwords, and payout destinations from logs.

## 5. Mining protocol requirements

The first external-miner compatibility target is Stratum V1.

Required behavior before production:

1. `mining.subscribe` with extranonce negotiation.
2. `mining.authorize` with tenant/worker identity and credential verification.
3. `mining.configure` where extensions are supported.
4. `mining.set_difficulty` and `mining.notify` job delivery.
5. `mining.submit` validation, duplicate detection, stale-job rejection, and accurate difficulty accounting.
6. Variable difficulty with bounded minimum/maximum values and anti-flapping controls.
7. Clean-job signaling and safe job invalidation on template changes.
8. Session reconnect behavior, timeouts, backpressure, and per-worker rate limits.
9. Correct coinbase/extranonce construction and merkle-root calculation.
10. Full block-candidate reconstruction and Bitcoin Core `submitblock` handling.

An accepted pool share is not automatically a Bitcoin block. A block candidate must meet the network target and pass full block validation. Only a successful node acceptance followed by canonical-chain confirmation can be recorded as a found block.

## 6. Bitcoin Core and block lifecycle

- Run a fully synchronized mainnet Bitcoin Core node for production.
- Keep RPC private and authenticated.
- Generate templates using `getblocktemplate` with the required rules and capabilities.
- Track template height, previous block hash, version, bits, target, time bounds, coinbase value, transactions, and template expiry.
- Build the full candidate, including coinbase transaction, transaction list, merkle root, and header.
- Submit the complete serialized block using `submitblock`.
- Record the raw node result, candidate hash, template ID, and timestamps.
- Monitor chain tips and reorganizations; mark blocks as pending, confirmed, orphaned, or rejected.
- Never infer a successful block from a valid 80-byte header alone.

Regtest and signet are development/test environments. Mainnet mode must be an explicit deployment setting and must fail closed if payout configuration, node sync, or block submission checks are incomplete.

## 7. Accounting and payout design

Use an append-only, auditable ledger in PostgreSQL. Store integer satoshi amounts only; never use floating-point BTC for accounting.

Core records:

- tenants, users, memberships, roles
- workers and credential metadata
- jobs and job-template versions
- shares, including worker, job, difficulty, timestamp, validation result and unique submission key
- block candidates and canonical block observations
- accounting epochs and reward allocations
- pool fees, adjustments and reconciliation entries
- payout batches, payout outputs, transaction IDs and confirmation states
- immutable audit events

Recommended initial reward model: **PPLNS**, with a clearly published window, pool fee, minimum payout, confirmation policy, and treatment of orphaned blocks. PPS should not be enabled until the pool has a separately funded reserve, independently reviewed variance/risk controls, and a proven settlement process.

Payout state machine:

`accrued -> eligible -> queued -> approved -> broadcast -> confirmed`

Failure states include `held`, `rejected`, and `reversed`, each requiring an auditable reason and compensating ledger entry. Never edit or delete historical share or payout ledger rows to correct a mistake.

Payout safeguards:

- minimum payout and dust policy
- daily and per-tenant limits
- address validation and change controls
- approval separation for large batches
- transaction fee policy and fee-rate ceilings
- idempotency keys and duplicate-broadcast protection
- reconciliation against Bitcoin Core wallet/transaction data
- configurable confirmation depth
- no customer withdrawal until funds are actually broadcast and confirmed according to the published policy

## 8. Control-plane API contract

The control API is not on the per-share hot path. Initial versioned routes:

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Control-plane health |
| GET | `/api/v1/pool/status` | Aggregated node, Stratum and accounting status |
| GET | `/api/v1/pool/config` | Public pool configuration |
| GET | `/api/v1/tenants/me` | Authenticated tenant profile |
| GET/POST | `/api/v1/workers` | List/register tenant workers |
| POST | `/api/v1/workers/{id}/rotate-credential` | Rotate worker secret, show once |
| GET | `/api/v1/workers/{id}/stats` | Worker hashrate and share summaries |
| GET | `/api/v1/earnings` | Ledger-derived earnings |
| GET | `/api/v1/payouts` | Payout history and states |
| POST | `/internal/v1/events/shares:batch` | Authenticated data-plane share events |
| POST | `/internal/v1/events/blocks` | Authenticated block lifecycle events |
| GET | `/internal/v1/reconciliation` | Restricted operational reconciliation |

All internal event ingestion must be authenticated, replay-resistant, idempotent, schema-validated, and rate-limited. Use event IDs and unique database constraints to prevent duplicate accounting.

## 9. Customer and owned ASIC operations

Both classes of miners use the same protocol and accounting pipeline.

- **BITFORGE-owned miners:** internal tenant/account, operator-owned worker credentials, internal reporting, and separate cost/revenue reporting.
- **Customer-owned miners:** customer tenant, isolated worker namespace, customer-controlled payout address, published fee schedule, and tenant-scoped reporting.
- Customers must be able to pause/revoke workers and rotate credentials.
- Do not perform unsolicited scans of public IP ranges. Hardware discovery must use customer-provided inventory, explicit opt-in local network discovery, or an approved facility integration.
- Customer onboarding must disclose pool fees, reward method, payout thresholds, stale-share handling, custody model, and operational risks.

## 10. AI-assisted customer discovery

The discovery subsystem is a control-plane workflow, not a mining protocol feature.

Permitted inputs include customer-submitted ASIC inventory, opted-in local discovery, public business contact information, and consented facility integrations. The system may classify hardware models, estimate compatibility, prepare onboarding recommendations, and prioritize follow-up.

It must not scan third-party networks, attempt default credentials, access miner interfaces without authorization, or represent a prospect as a customer before verification and consent.

## 11. Reliability, observability and recovery

Measure at minimum:

- Stratum connection count, auth failures, reconnects and session duration
- accepted/rejected/stale/duplicate shares and reject reasons
- worker hashrate estimates and vardiff changes
- job-template age and job distribution latency
- Bitcoin Core sync state, peer count, RPC latency and chain-tip height
- block candidates, submitblock outcomes, confirmations and reorgs
- event outbox depth, ingestion lag and duplicate-event count
- ledger-to-payout reconciliation differences
- payout batch state and signer availability

Operational requirements:

- structured logs with correlation IDs
- metrics and alert thresholds
- durable local event spool if the control plane is unavailable
- retry with exponential backoff and bounded queues
- encrypted backups and documented restore drills
- node data volume monitoring
- tested host replacement and service recovery runbooks
- incident response and customer communication procedures

A control-plane outage must not silently lose accepted shares. The data plane must durably spool signed/identified events and replay them idempotently after recovery.

## 12. Deployment environments

### Development

- Regtest only.
- Fake/test credentials only.
- Local or ephemeral database.
- Block submission and payout to real addresses disabled.
- CI tests and protocol fixtures.

### Staging

- Signet or isolated test environment.
- Dedicated staging node and database.
- Real ASIC connectivity may be tested with explicit operator-owned devices.
- Payout workflows use test-only funds and keys.
- Fault injection, restart and replay tests.

### Production

- Mainnet node fully synchronized and monitored.
- Dedicated TCP-capable Linux host with persistent storage.
- Managed PostgreSQL with backups and tested restore.
- Separate control-plane and mining-plane credentials.
- Reviewed Stratum compatibility and full-block submission.
- Payout signer isolation and approval policy.
- Load, security, reorg, failover and reconciliation tests.
- Written operator approval before accepting customer hashpower.

## 13. Launch gates

Production customer onboarding is blocked until every gate is verified:

- [ ] Stratum V1 compatibility tested against multiple ASIC firmware families.
- [ ] Full coinbase and merkle construction verified against independent test vectors.
- [ ] Full candidate submission to Bitcoin Core succeeds on test networks.
- [ ] Mainnet block submission path reviewed and guarded.
- [ ] Share difficulty and duplicate/stale accounting independently tested.
- [ ] PPLNS calculation verified with deterministic fixtures and reorg cases.
- [ ] Ledger is append-only and all satoshi arithmetic is integer-safe.
- [ ] Payout construction, signing, broadcast and confirmation are tested end to end.
- [ ] Tenant isolation and worker credential rotation are security-tested.
- [ ] Reconciliation proves every payout against ledger and chain records.
- [ ] Monitoring, backups, restore drills and incident runbooks are operational.
- [ ] Fees, reward method, payout terms and customer disclosures are published.
- [ ] Human production launch approval is recorded.

**Current status:** Architecture defined. This document does not assert that the existing implementation has passed these gates. Keep production mining and customer payouts disabled until evidence is attached to each gate.

## 14. Immediate implementation sequence

1. Restore or migrate the archived mining backend into an active, writable repository without mixing it with the quantitative platform.
2. Establish a reproducible test baseline and audit current API, database, Stratum and Bitcoin RPC code.
3. Replace SQLite production accounting with PostgreSQL migrations and append-only ledger constraints.
4. Complete and test Stratum V1 protocol handling and full block candidate submission.
5. Implement the authenticated control-plane/data-plane event contract and durable outbox.
6. Implement PPLNS allocation and payout state machine with real chain reconciliation.
7. Add the Replit control-plane web/API integration and tenant-facing operational views.
8. Run staging acceptance tests before any mainnet customer launch.

---

**Non-goal:** Replit is not used to mine Bitcoin, host a full node, hold signing keys, or accept public Stratum TCP sessions.

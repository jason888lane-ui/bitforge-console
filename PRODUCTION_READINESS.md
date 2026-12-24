# BITFORGE production readiness gates

**Current release classification: NOT PRODUCTION READY.** This repository is the static dashboard only. A green frontend deployment is not evidence that the mining pool is safe or operational.

## Architecture boundary

- Cloud Run hosts the static console only.
- A persistent Compute Engine VM (or equivalent TCP-capable host) is required for Bitcoin Core and Stratum.
- Keep Bitcoin Core RPC bound to a private interface/network. Never expose 8332 publicly.
- The backend API must use authenticated operator access. Never place a bearer token, RPC password, wallet private key, or seed phrase in browser JavaScript.
- Use PostgreSQL with explicit migrations for durable multi-process accounting. SQLite on a single VM is a development/single-process mode, not a high-availability accounting design.
- Store secrets in Secret Manager or a restricted runtime secret mount. Use least-privilege service accounts.

## Blocking engineering work

1. Protocol correctness: implement and test complete Stratum V1 job construction, extranonce handling, target/difficulty updates, share validation, duplicate detection, vardiff, disconnect/reconnect behavior, and full block assembly/submission. Add Stratum V2 only after V1 correctness.
2. Consensus integration: validate coinbase construction, merkle root, header fields, network difficulty, template freshness, witness commitment, block serialization, and Bitcoin Core submitblock outcomes on regtest and signet. Never assume an 80-byte header is a complete block.
3. Accounting correctness: define the payout scheme precisely; reconcile block reward, transaction fees, pool fee, share weights, rounding, maturity, orphan/reorg behavior, idempotency, and immutable ledger entries. Independently verify with property-based and adversarial tests.
4. Payout safety: implement a separately controlled payout signer, address validation, minimum thresholds, fee policy, approval limits, idempotent transaction creation, reconciliation, and audit trail. No automatic mainnet payout until a threat model and independent review pass.
5. Authentication and abuse controls: per-user and per-worker credentials, password hashing with a modern password KDF, authorization scopes, rate limits, connection caps, replay protection, request validation, CSRF protection for cookie sessions, and security event logging.
6. Durability and recovery: database migrations, transaction isolation, backups, restore drills, monitoring, alerting, disk exhaustion protection, and tested recovery from VM loss and database corruption.
7. Operations: TLS, firewall allowlists, DDoS strategy, capacity tests, observability, incident runbooks, key rotation, dependency scanning, pinned deployment artifacts, and rollback procedures.
8. Independent verification: external security review, consensus/protocol test vectors, multiple-miner interoperability tests, load tests, accounting reconciliation, and a documented sign-off.

## Release gates

- [ ] Unit and property tests pass.
- [ ] Regtest integration suite passes, including accepted and rejected blocks.
- [ ] Signet interoperability tests pass.
- [ ] Full-block submission and block acceptance verified.
- [ ] Payout ledger reconciles exactly to satoshi.
- [ ] Reorg and orphan handling verified.
- [ ] Restore drill passes from off-host backup.
- [ ] Security review has no unresolved critical/high findings.
- [ ] Monitoring and on-call/incident process tested.
- [ ] Mainnet rollout starts with a capped, monitored pilot and no custody of user funds until payout controls are independently approved.

A production label must not be applied until every required gate has evidence attached to a release.

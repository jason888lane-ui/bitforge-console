# NORTHHASH security baseline

- Treat this code as pre-release. Do not expose it as a public mining pool.
- Keep API, database, and Bitcoin RPC credentials in an untracked secret file or secrets manager.
- The Compose API is bound to loopback by default. Put a hardened TLS reverse proxy in front only after reviewing authentication, rate limits, logging, and abuse controls.
- Bitcoin RPC is private to the Docker network and must never be published publicly.
- Use explicit miner enrollment. Any later discovery feature must be opt-in and limited to operator-authorized networks.
- Do not store wallet private keys in this service. AI components must never sign transactions or initiate payouts.
- Before mainnet: add role-based user auth, per-worker credentials, audit events, rate limiting, backup/restore tests, dependency scanning, penetration testing, and a documented incident process.

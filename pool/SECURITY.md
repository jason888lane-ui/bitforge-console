# Security baseline

- Bitcoin Core RPC must remain private and must never be bound to a public interface.
- Use a dedicated Bitcoin Core RPC account with only the permissions required by the pool.
- Use cookie authentication where practical; otherwise use unique high-entropy credentials stored in Secret Manager.
- The API requires a bearer token of at least 32 characters. Rotate it and keep it out of browser code and logs.
- Do not commit `.env`, RPC cookies, wallet files, private keys, seed phrases, or payout signer material.
- Run the API behind TLS and a restrictive firewall. The sample Docker image is not a complete production deployment.
- Block submission and payouts are hard-disabled in this foundation. Do not bypass these gates.
- Do not accept customer deposits or custody miner funds until payout design, signer isolation, reconciliation, and an independent security review are complete.
- ASIC discovery is based on miners explicitly configured to connect to the pool. Any LAN inventory feature must be opt-in and limited to networks the operator administers.

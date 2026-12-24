# BITFORGE deployment runbook

This runbook uses the pinned Blitzpool 2.4.6 engine. The regtest configuration enables PPLNS with a 1.5% fee and low test difficulty. Start with a private regtest environment; do not point customer miners at mainnet until all gates in the pool README pass.

## Requirements

- Linux x86_64 or ARM64 server with a supported Docker Engine and Docker Compose 2.20+.
- Bitcoin Core 32 from the bundled compose profile, or an independently operated Bitcoin Core 31/32 node running the multi-process bitcoin-node binary with an IPC socket. Ordinary bitcoind without IPC is not compatible with this engine.
- Persistent disk for Bitcoin Core, PostgreSQL, and Valkey/Redis data.
- A stable public IP and a firewall you control for Stratum TCP ingress.
- A valid Bitcoin payout address for each miner. Never put wallet seed phrases or private keys into the pool config.

For a real public pool, use a dedicated GCP Compute Engine Linux VM with persistent SSD storage. Android/Andronix is suitable for editing and limited local tests, not a reliable public Stratum endpoint.

## 1. Clone with the engine

From the repository root:

```bash
git clone --branch codex/bitforge-new-pool-core --recurse-submodules https://github.com/jason888lane-ui/bitforge-console.git
cd bitforge-console/pool/engine/blitzpool
git checkout 77782d286c9a9a883001146a89a1b05652ceb402
cd simple-setup
```

The submodule is pinned to release 2.4.6. Do not update it to a floating main branch.

## 2. Configure a private regtest pool

```bash
cp ../../../deploy/bitforge.regtest.toml.example blitzpool.toml
cp .env.example .env
```

Edit simple-setup/bitcoin.conf and replace CHANGE-ME with a long random RPC password. Put the exact same password in blitzpool.toml under [bitcoin_rpc]. Keep these values private.

Set these values in blitzpool.toml for regtest:
- network = "regtest"
- [bitcoin_rpc] port = 18443
- [tdp] bitcoin_core_version = 32 (or leave the documented default if it is 32)

Set BITCOIN_CHAIN=regtest and PG_PASSWORD to the same database password used in blitzpool.toml in .env.

Build the pinned pool image, then generate the Stratum V2 authority key:

```bash
docker compose build
docker compose run --rm --no-deps front --sv2-keygen
```

Copy the printed private key into [sv2] authority_privkey_hex in blitzpool.toml. Keep it secret and back it up securely. Do not commit blitzpool.toml or .env.

## 3. PPLNS pooled mining

The supplied BITFORGE regtest configuration enables PPLNS by default with a 1.5% example fee, low test difficulty, and a placeholder fee address. Generate a valid regtest fee address before starting the pool. Start only the bundled Bitcoin node:

```bash
docker compose --profile bitcoin up -d bitcoin
docker compose exec bitcoin /app/bin/bitcoin-cli -chain=regtest -rpcuser=blitzpool -rpcpassword=YOUR_RPC_PASSWORD createwallet bitforge-fees
docker compose exec bitcoin /app/bin/bitcoin-cli -chain=regtest -rpcuser=blitzpool -rpcpassword=YOUR_RPC_PASSWORD -rpcwallet=bitforge-fees getnewaddress pool-fees bech32
```

Put the returned regtest address in the existing [pplns] fee_address setting. The example uses a 1.5% pool fee; treat this as a test value, and explicitly approve and publish the fee policy before mainnet. In simple-setup/docker-compose.yml, uncomment ports 3340 and 3349 on the front service for PPLNS miners. Solo ports remain 3333 and 3339.

## 4. Start regtest services

For an automated disposable end-to-end startup check, run `bash pool/deploy/regtest-smoke.sh` from the repository root on a Linux host with Docker Compose. It creates a temporary regtest wallet, generates a fee address, starts the Bitcoin node and pool, checks the API and verifies Stratum V1 job delivery on the PPLNS port. It removes the temporary Docker volumes when finished. This is a protocol/startup smoke test, not a proof-of-work share-submission, payout, or mainnet acceptance test.

```bash
docker compose --profile bitcoin up -d --build
docker compose ps
docker compose logs --tail=100 front back bitcoin
```

The pool uses two processes: front (miner connections and API) and back (payout, stats, notifications). PostgreSQL and Valkey are internal services and should not be exposed publicly. The API listener is bound to loopback in the smoke script; retain that restriction in any manual deployment.

The simple setup publishes Stratum TCP ports 3333 and 3339 and HTTP API port 3334. In simple-setup/docker-compose.yml, bind the API mapping to 127.0.0.1:3334:3334 or remove the host mapping; the operator adapter reaches front:3334 over the private Docker network. Do not expose port 3334, operator port 8000, Bitcoin Core RPC, or the IPC socket publicly.


## 5. Start the authenticated BITFORGE operator adapter

From the repository root, create the adapter's private environment file:

```bash
cp pool/deploy/operator-api.env.example pool/deploy/.env
openssl rand -hex 32
```

Put the generated 64-character token in BITFORGE_API_TOKEN. Set BITCOIN_RPC_PASSWORD to the exact RPC password used in simple-setup/bitcoin.conf and blitzpool.toml. Keep pool/deploy/.env private; it is ignored by Git.

Start the adapter on the private Blitzpool Docker network:

```bash
docker compose -f pool/deploy/operator-api.compose.yml up -d --build
docker compose -f pool/deploy/operator-api.compose.yml ps
```

The adapter is published only on 127.0.0.1:8000. It proxies read-only engine health, pool summary, share totals, worker history, and Bitcoin node status behind BITFORGE_API_TOKEN. The Pages Functions proxy should reach this adapter through a named HTTPS tunnel or reverse proxy; set Cloudflare Pages POOL_API_ORIGIN to that HTTPS hostname and POOL_API_TOKEN to the same token. Never put the token in browser JavaScript.

## GCP Compute Engine host (infrastructure only)

The Terraform files in `pool/deploy/gcp/` create a starter Linux host, a reserved regional IPv4 address, and a 300 GB persistent data disk. The startup script installs Docker and moves Docker's data root onto that disk. It does **not** deploy the pool, configure secrets, or start miners.

**This creates billable Google Cloud resources. Do not run `terraform apply` until you have reviewed the plan, confirmed billing is enabled, and approved the recurring costs.** A static IPv4 address, VM uptime, persistent disk, snapshots, network egress, and Bitcoin traffic can all incur charges. The `e2-standard-4` and 300 GB disk are starter assumptions, not a cost guarantee or capacity certification.

From a machine with Terraform and the Google Cloud CLI installed:

```bash
gcloud auth application-default login
gcloud config set project YOUR_GCP_PROJECT_ID
cd pool/deploy/gcp
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars`: set the real project ID and your current public IPv4 as a single-host CIDR (for example `198.51.100.20/32`). Do not broaden the SSH rule to the whole internet.

```bash
terraform init
terraform fmt -check
terraform validate
terraform plan -out=bitforge.plan
# Review the plan and monthly cost exposure before proceeding.
terraform apply bitforge.plan
terraform output
```

After the VM is ready, SSH using the printed command. Clone this branch with its pinned engine, then run the regtest smoke test before any mainnet configuration:

```bash
git clone --branch codex/bitforge-new-pool-core --recurse-submodules https://github.com/jason888lane-ui/bitforge-console.git
cd bitforge-console
bash pool/deploy/regtest-smoke.sh
```

The smoke test deletes its temporary Docker volumes, so do not run it after creating production data on that host. For mainnet, follow the remaining deployment steps, use strong independently generated secrets, set up backups and restore tests, and only then expose the Stratum ports. The Terraform firewall intentionally does not open SSH globally, Bitcoin RPC, the pool HTTP API, or the operator API.

To remove the infrastructure after taking any needed backups: `terraform destroy` (this deletes the VM, static IP, and persistent disk; export and preserve any data first).

## 6. Mainnet deployment

Only after regtest validation:
- Use a dedicated GCP Compute Engine Linux VM, not Android/Andronix.
- Configure network = "mainnet", BITCOIN_CHAIN=main, and Bitcoin RPC port 8332.
- Set unique strong database, RPC, and SV2 key material. Store secrets outside Git.
- Attach persistent disks and verify restart/restore procedures for Bitcoin Core, PostgreSQL, and Valkey.
- Allow inbound TCP 3333/3339 for Solo miners. If PPLNS is enabled, also allow 3340/3349. Keep 3334 private to the Docker network or bound to loopback. Keep 8000 bound to loopback and expose it only through the authenticated HTTPS tunnel. Keep 8332 and IPC private.
- Wait for Bitcoin Core initial synchronization and verify the engine reports the expected network before advertising the pool.
- Begin with a capped private pilot and independently verify submitted blocks, coinbase outputs, confirmations, and reorg handling.

## 7. Payout model and operating capital

The pinned engine supports Solo and PPLNS-style non-custodial coinbase payouts. It does not implement FPPS. Do not advertise FPPS, PPS, or guaranteed daily earnings. FPPS would require a separate audited payout engine and working-capital reserve; it is not enabled by this build.

## 8. ASIC connection

Once the pool is reachable, configure each miner you own or are authorized to administer with:
- URL for PPLNS: stratum+tcp://YOUR_POOL_PUBLIC_IP:3340 (only if PPLNS is enabled); Solo: stratum+tcp://YOUR_POOL_PUBLIC_IP:3333
- Worker/user: YOUR_BTC_ADDRESS.worker01
- Password: x

Use the miner's own management interface to configure the endpoint. The pool cannot discover or configure arbitrary miners across the internet.

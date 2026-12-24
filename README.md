# Bitforge Console

Static HTML, CSS and JavaScript frontend for the Bitforge mining operations console and node-hosting guide.

## Cloudflare Pages deployment

The repository includes a GitHub Actions workflow at `.github/workflows/deploy-pages.yml`.

1. In Cloudflare, create a Pages project named `bitforge-console`.
2. In GitHub, open **Settings → Secrets and variables → Actions** for this repository.
3. Add repository secrets:
   - `CLOUDFLARE_API_TOKEN`: a token scoped to the intended Cloudflare account with permission to deploy Pages projects.
   - `CLOUDFLARE_ACCOUNT_ID`: the Cloudflare account ID.
4. Push to `main`, or run **Actions → Deploy Bitforge Console to Cloudflare Pages → Run workflow**.

The workflow copies only the actual site files into `dist/` and deploys that directory. It does not publish the backend, database, secrets, or Bitcoin blockchain data.

## Architecture and limits

- **Cloudflare Pages:** static dashboard and hosting guide.
- **Persistent Linux host:** Bitcoin Core, Bitforge API, database, and any future Stratum service.
- **Network boundary:** do not expose Bitcoin Core RPC (8332) publicly. Expose only explicitly secured application endpoints. Stratum requires a real TCP-capable host and a separately reviewed firewall configuration.
- **Storage:** the backend Compose file currently uses an unpruned mainnet node (`-prune=0`) and named Docker volumes. The host needs a large, durable SSD and enough headroom for ongoing blockchain growth.
- **Free tier caveat:** a free static website does not provide free always-on CPU, RAM, disk, bandwidth, or electricity for a Bitcoin full node. Do not treat trial credits or a small free VM as a production mining host.

## Production status

The legacy backend is not the active mining engine. The new pinned Blitzpool engine in `pool/engine/blitzpool` is the intended mining data plane. It has not yet been deployed or validated end-to-end; do not accept production ASIC hashpower until the regtest, security, restore, and pilot release gates in `pool/README.md` pass.

## BITFORGE Bitcoin pool backend

The clean pool backend and pinned mining engine are in [pool/](pool/README.md). The mining engine is pinned as a submodule; clone the implementation branch with `--branch codex/bitforge-new-pool-core --recurse-submodules`. See [the regtest/GCP deployment runbook](pool/deploy/README.md). The public console remains a static Cloudflare Pages site with Pages Functions; the pool engine and Bitcoin node belong on a persistent Linux host such as GCP Compute Engine.

### Secure dashboard API proxy

The Pages Functions proxy exposes only explicitly allowlisted GET routes to the private FastAPI operator adapter. In the Cloudflare Dashboard, open Workers & Pages → bitforge-console → Settings → Variables and Secrets, then add these values for the Production environment:

- POOL_API_ORIGIN — HTTPS origin reachable by Pages Functions (for example, a protected Cloudflare Tunnel to the GCP host).
- POOL_API_TOKEN — secret value matching BITFORGE_API_TOKEN on the adapter.

The deployment workflow copies the functions directory into the Pages artifact. Never put the token in assets/site.js or any browser bundle. Do not expose Bitcoin Core RPC or IPC publicly. The dashboard displays engine health, aggregate miner count/hashrate, share totals, and Bitcoin node status. Individual worker details, payout ledger views, and payout execution are not integrated.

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
- **Replit:** optional control-plane web application and management API only.
- **Persistent Linux host:** Bitcoin Core, Stratum TCP gateway, mining API/data plane, and durable event spool.
- **Managed PostgreSQL:** tenant records, immutable share/accounting ledger, and payout reconciliation.
- **Network boundary:** do not expose Bitcoin Core RPC (8332) publicly. Expose only explicitly secured application endpoints. Stratum requires a real TCP-capable host and a separately reviewed firewall configuration.
- **Storage:** the legacy backend Compose file uses named Docker volumes. The production node needs a large, durable SSD and enough headroom for ongoing blockchain growth.
- **Free tier caveat:** a free static website does not provide free always-on CPU, RAM, disk, bandwidth, or electricity for a Bitcoin full node. Do not treat trial credits or a small free VM as a production mining host.

## Production status

The management REST API's `/jobs` and `/shares` endpoints are header-only and report `block_submission: NOT_IMPLEMENTED`. The separate Stratum module contains coinbase construction and a full-block `submitblock` path behind a disabled-by-default safety flag. That path still requires independent test vectors, end-to-end validation, durable accounting, reorganization handling, and payout reconciliation before accepting customer hashpower or representing payouts as available.

See [the hybrid production architecture](docs/HYBRID_PRODUCTION_ARCHITECTURE.md) for the audited service boundaries, security model, accounting design, deployment environments, and launch gates.

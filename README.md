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

The backend currently reports `block_submission: NOT_IMPLEMENTED` and validates submitted 80-byte headers only. Complete coinbase construction, full-block submission, production Stratum compatibility, payout accounting, authentication, and end-to-end testing are prerequisites before accepting real ASIC hashpower or representing payouts as available.

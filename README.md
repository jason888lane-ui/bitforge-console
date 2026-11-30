# Bitforge Console

Static HTML, CSS and JavaScript operations console for the Bitforge backend.

## Backend connection

The console reads only the public, aggregate endpoints:

- `GET /health`
- `GET /stats`

Set the backend origin in the `bitforge-api-base` meta tag in `index.html`:

```html
<meta name="bitforge-api-base" content="https://api.example.com">
```

Leave the value empty when the console and API are served from the same origin. For local Ubuntu development, the console also accepts an `?api=http://127.0.0.1:8080` query parameter; this override is restricted to loopback HTTP addresses. The backend must allow the exact console origin in `BITFORGE_CORS_ORIGINS`. The browser never receives the admin API token or individual worker credentials.

## Security boundaries

- The public dashboard displays aggregate health and counters only.
- Worker listings, node diagnostics, job creation, share submission, worker registration, and ASIC discovery require an admin bearer token.
- Miner worker credentials are created through the protected backend API and supplied as the Stratum V1 authorization password.
- Do not put admin or worker secrets in this static frontend.

## Current limits

A healthy API response does not prove that Stratum is reachable, an ASIC is connected, a block has been accepted by Bitcoin Core, or a payout has been sent. Those require separate runtime tests. The ledger and payout UI remains a placeholder until authenticated ledger and payout endpoints are implemented.

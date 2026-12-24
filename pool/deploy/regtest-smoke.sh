#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
SETUP="$ROOT/pool/engine/blitzpool/simple-setup"

if [[ ! -f "$SETUP/docker-compose.yml" ]]; then
  echo "Pinned Blitzpool submodule is missing. Clone with --recurse-submodules." >&2
  exit 2
fi

for tool in docker openssl python3 curl sed; do
  command -v "$tool" >/dev/null || { echo "Missing required tool: $tool" >&2; exit 2; }
done

RPC_PASSWORD="$(openssl rand -hex 32)"
DB_PASSWORD="$(openssl rand -hex 32)"
SV2_KEY="$(openssl rand -hex 32)"

cp "$ROOT/pool/deploy/bitforge.regtest.toml.example" "$SETUP/blitzpool.toml"
cat > "$SETUP/.env" <<EOF
PG_PASSWORD=$DB_PASSWORD
BITCOIN_CHAIN=regtest
EOF

python3 - "$SETUP/blitzpool.toml" "$RPC_PASSWORD" "$DB_PASSWORD" "$SV2_KEY" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
for old, new in (
    ("CHANGE-ME-USE-A-LONG-RANDOM-RPC-PASSWORD", sys.argv[2]),
    ("CHANGE-ME-USE-A-UNIQUE-DATABASE-PASSWORD", sys.argv[3]),
    ("CHANGE-ME-GENERATE-WITH-DOCKER-COMPOSE", sys.argv[4]),
):
    if old not in text:
        raise SystemExit(f"Missing expected config placeholder: {old}")
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8")
PY

python3 - "$SETUP/bitcoin.conf" "$RPC_PASSWORD" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
if "rpcpassword=CHANGE-ME" not in text:
    raise SystemExit("Bitcoin Core RPC password placeholder not found")
path.write_text(text.replace("rpcpassword=CHANGE-ME", f"rpcpassword={sys.argv[2]}"), encoding="utf-8")
PY

cd "$SETUP"
cleanup() {
  docker compose --profile bitcoin down -v --remove-orphans || true
}
trap cleanup EXIT

echo "Building and starting the isolated regtest Bitcoin node..."
docker compose --profile bitcoin up -d bitcoin

BTC_CLI=(docker compose exec -T bitcoin /app/bin/bitcoin-cli -chain=regtest -rpcuser=blitzpool "-rpcpassword=$RPC_PASSWORD")

echo "Waiting for Bitcoin Core RPC..."
READY=0
for _ in $(seq 1 90); do
  if "${BTC_CLI[@]}" getblockchaininfo >/dev/null 2>&1; then READY=1; break; fi
  sleep 5
done
test "$READY" -eq 1 || { echo "Bitcoin Core did not become ready." >&2; exit 1; }

"${BTC_CLI[@]}" createwallet bitforge-smoke >/dev/null
MINER_ADDRESS="$("${BTC_CLI[@]}" -rpcwallet=bitforge-smoke getnewaddress miner bech32 | tr -d '\r')"
FEE_ADDRESS="$("${BTC_CLI[@]}" -rpcwallet=bitforge-smoke getnewaddress pool-fees bech32 | tr -d '\r')"
test -n "$MINER_ADDRESS" && test -n "$FEE_ADDRESS"

# Give the private chain enough history for the pool's normal startup checks.
"${BTC_CLI[@]}" generatetoaddress 101 "$MINER_ADDRESS" >/dev/null

python3 - "$SETUP/blitzpool.toml" "$FEE_ADDRESS" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = "CHANGE-ME-REGTEST-FEE-ADDRESS"
if old not in text:
    raise SystemExit("PPLNS fee address placeholder not found")
path.write_text(text.replace(old, sys.argv[2]), encoding="utf-8")
PY

# The upstream compose template comments out PPLNS listeners by default.
python3 - "$SETUP/docker-compose.yml" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
for old, new in (
    ('      # - "3340:3340"', '      - "3340:3340"'),
    ('      # - "3349:3349"', '      - "3349:3349"'),
):
    if old not in text:
        raise SystemExit(f"Expected PPLNS port declaration not found: {old}")
    text = text.replace(old, new)
# The operator API shares this private Docker network. Do not publish its API port.
if '      - "3334:3334"' not in text:
    raise SystemExit("Expected engine API port declaration not found")
text = text.replace('      - "3334:3334"', '      - "127.0.0.1:3334:3334"')
path.write_text(text, encoding="utf-8")
PY

echo "Starting pool front/back, PostgreSQL and Valkey..."
docker compose --profile bitcoin up -d --build

echo "Waiting for healthy engine API and fresh template feed..."
HEALTH=""
READY=0
for _ in $(seq 1 90); do
  HEALTH="$(curl -fsS http://127.0.0.1:3334/api/health 2>/dev/null || true)"
  if [[ -n "$HEALTH" ]] && python3 -c 'import json,sys; d=json.loads(sys.argv[1]); c=d.get("checks",{}); sys.exit(0 if d.get("status")=="healthy" and c.get("database")=="connected" and c.get("tdp")=="connected" else 1)' "$HEALTH"; then
    READY=1
    break
  fi
  sleep 5
done
test "$READY" -eq 1 || { docker compose logs --tail=100 front back bitcoin; echo "Pool health check failed." >&2; exit 1; }

POOL_SUMMARY="$(curl -fsS http://127.0.0.1:3334/api/pool)"
SHARE_SUMMARY="$(curl -fsS http://127.0.0.1:3334/api/info/shares)"
python3 - "$POOL_SUMMARY" "$SHARE_SUMMARY" <<'PY'
import json
import sys
pool, shares = map(json.loads, sys.argv[1:])
assert "totalMiners" in pool and "totalHashRate" in pool, pool
assert "accepted1d" in shares and "rejected1d" in shares, shares
PY

echo "Checking PPLNS Stratum V1 subscribe, authorize, and mining-job notification..."
python3 - "$MINER_ADDRESS" <<'PY'
import json
import socket
import sys
import time

worker = sys.argv[1] + ".ci-smoke"
with socket.create_connection(("127.0.0.1", 3340), timeout=10) as sock:
    sock.settimeout(1)
    stream = sock.makefile("r", encoding="utf-8", newline="\n")
    sock.sendall((json.dumps({"id": 1, "method": "mining.subscribe", "params": []}) + "\n").encode())
    sock.sendall((json.dumps({"id": 2, "method": "mining.authorize", "params": [worker, "x"]}) + "\n").encode())

    subscribed = authorized = notified = False
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline and not notified:
        try:
            line = stream.readline()
        except socket.timeout:
            continue
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        if message.get("id") == 1 and message.get("result"):
            subscribed = True
        elif message.get("id") == 2 and message.get("result") is True:
            authorized = True
        elif message.get("method") == "mining.notify":
            notified = True

    assert subscribed, "Stratum subscribe did not succeed"
    assert authorized, "Stratum worker authorization did not succeed"
    assert notified, "Stratum server did not send a mining job"
print("PPLNS Stratum V1 handshake passed")
PY

echo "BITFORGE regtest smoke passed: Bitcoin Core, TDP, PostgreSQL, Valkey, PPLNS API and Stratum V1 job delivery."

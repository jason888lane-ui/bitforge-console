#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
ENGINE="$ROOT/pool/engine/blitzpool"
SETUP="$ENGINE/simple-setup"

if [[ ! -f "$SETUP/docker-compose.yml" ]]; then
  echo "Pinned Blitzpool submodule is missing. Clone with --recurse-submodules." >&2
  exit 2
fi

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
docker compose --profile bitcoin up -d

cleanup() {
  docker compose --profile bitcoin down -v --remove-orphans || true
}
trap cleanup EXIT

echo "Waiting for Bitcoin Core RPC..."
for _ in $(seq 1 90); do
  if docker compose exec -T bitcoin bitcoin-cli -datadir=/app/data -conf=/app/bitcoin.conf -regtest getblockchaininfo >/dev/null 2>&1; then
    break
  fi
  sleep 5
done

docker compose exec -T bitcoin bitcoin-cli -datadir=/app/data -conf=/app/bitcoin.conf -regtest getblockchaininfo >/dev/null

docker compose exec -T bitcoin bitcoin-cli -datadir=/app/data -conf=/app/bitcoin.conf -regtest createwallet bitforge-smoke >/dev/null
MINER_ADDRESS="$(docker compose exec -T bitcoin bitcoin-cli -datadir=/app/data -conf=/app/bitcoin.conf -regtest -rpcwallet=bitforge-smoke getnewaddress | tr -d '\r')"
test -n "$MINER_ADDRESS"

echo "Waiting for pool API and TDP health..."
HEALTH=""
for _ in $(seq 1 90); do
  HEALTH="$(curl -fsS http://127.0.0.1:3334/api/health 2>/dev/null || true)"
  if [[ -n "$HEALTH" ]] && python3 -c 'import json,sys; d=json.loads(sys.argv[1]); sys.exit(0 if d.get("status") == "healthy" else 1)' "$HEALTH"; then
    break
  fi
  sleep 5
done

python3 - "$HEALTH" <<'PY'
import json
import sys
health = json.loads(sys.argv[1])
assert health["status"] == "healthy", health
assert health["checks"]["database"] == "connected", health
assert health["checks"]["tdp"] == "connected", health
PY

POOL_SUMMARY="$(curl -fsS http://127.0.0.1:3334/api/pool)"
SHARE_SUMMARY="$(curl -fsS http://127.0.0.1:3334/api/info/shares)"
python3 - "$POOL_SUMMARY" "$SHARE_SUMMARY" <<'PY'
import json
import sys
pool = json.loads(sys.argv[1])
shares = json.loads(sys.argv[2])
assert "totalMiners" in pool, pool
assert "totalHashRate" in pool, pool
assert "accepted1d" in shares, shares
assert "rejected1d" in shares, shares
PY

echo "Checking Stratum V1 subscribe, authorize, and job notification..."
python3 - "$MINER_ADDRESS" <<'PY'
import json
import socket
import sys
import time

worker = sys.argv[1] + ".ci-smoke"
with socket.create_connection(("127.0.0.1", 3333), timeout=10) as sock:
    sock.settimeout(1)
    stream = sock.makefile("r", encoding="utf-8", newline="\n")
    sock.sendall((json.dumps({"id": 1, "method": "mining.subscribe", "params": []}) + "\n").encode())
    sock.sendall((json.dumps({"id": 2, "method": "mining.authorize", "params": [worker, "x"]}) + "\n").encode())

    subscribed = False
    authorized = False
    notified = False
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
print("Stratum V1 smoke test passed")
PY

echo "BITFORGE regtest smoke test passed: Bitcoin Core, PostgreSQL, TDP, pool API, and Stratum V1."

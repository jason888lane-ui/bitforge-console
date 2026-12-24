import asyncio

import httpx
from fastapi import Depends, FastAPI, HTTPException

from bitforge_pool.auth import require_api_token
from bitforge_pool.bitcoin_rpc import BitcoinRPC, BitcoinRPCError
from bitforge_pool.config import get_settings

app = FastAPI(title="BITFORGE Pool API", version="0.2.0")


def rpc_client() -> BitcoinRPC:
    settings = get_settings()
    return BitcoinRPC(
        url=settings.bitcoin_rpc_url,
        username=settings.bitcoin_rpc_user,
        password=settings.bitcoin_rpc_password.get_secret_value()
        if settings.bitcoin_rpc_password
        else None,
        cookie_file=settings.bitcoin_cookie_file,
    )


async def pool_engine_get(
    path: str,
    transport: httpx.AsyncBaseTransport | None = None,
):
    settings = get_settings()
    url = settings.pool_engine_api_url.rstrip("/") + path
    try:
        async with httpx.AsyncClient(
            timeout=settings.pool_engine_api_timeout_seconds,
            transport=transport,
        ) as client:
            response = await client.get(url, headers={"accept": "application/json"})
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="Mining engine API unavailable") from exc

    if not isinstance(payload, (dict, list)):
        raise HTTPException(status_code=503, detail="Mining engine API returned invalid data")
    return payload


@app.get("/health")
async def health():
    return {"system": "BITFORGE Pool Core", "status": "ONLINE", "stage": "foundation"}


@app.get("/api/v1/node/status", dependencies=[Depends(require_api_token)])
async def node_status():
    settings = get_settings()
    try:
        rpc = rpc_client()
        blockchain, network = await asyncio.gather(
            rpc.call("getblockchaininfo"), rpc.call("getnetworkinfo")
        )
    except BitcoinRPCError as exc:
        raise HTTPException(status_code=503, detail="Bitcoin Core unavailable") from exc

    actual_chain = blockchain.get("chain")
    expected_chain = settings.bitcoin_network
    return {
        "network_expected": expected_chain,
        "network_matches": actual_chain == expected_chain,
        "chain": actual_chain,
        "blocks": blockchain.get("blocks"),
        "headers": blockchain.get("headers"),
        "initial_block_download": blockchain.get("initialblockdownload"),
        "connections": network.get("connections"),
        "version": network.get("version"),
    }


@app.get("/api/v1/node/template", dependencies=[Depends(require_api_token)])
async def node_template_probe():
    """Read-only template probe; does not construct or submit a block."""
    try:
        template = await rpc_client().call("getblocktemplate", [{"rules": ["segwit"]}])
    except BitcoinRPCError as exc:
        raise HTTPException(status_code=503, detail="Unable to obtain block template") from exc
    return {
        "height": template.get("height"),
        "version": template.get("version"),
        "bits": template.get("bits"),
        "curtime": template.get("curtime"),
        "transactions": len(template.get("transactions", [])),
        "coinbasevalue_sats": template.get("coinbasevalue"),
        "submission_enabled": False,
    }


@app.get("/api/v1/pool/health", dependencies=[Depends(require_api_token)])
async def pool_health():
    return await pool_engine_get("/api/health")


@app.get("/api/v1/pool/summary", dependencies=[Depends(require_api_token)])
async def pool_summary():
    return await pool_engine_get("/api/pool")


@app.get("/api/v1/pool/shares", dependencies=[Depends(require_api_token)])
async def pool_shares():
    return await pool_engine_get("/api/info/shares")


@app.get("/api/v1/pool/workers", dependencies=[Depends(require_api_token)])
async def pool_workers():
    return await pool_engine_get("/api/info/workers")


@app.get("/api/v1/pool/accepted", dependencies=[Depends(require_api_token)])
async def pool_accepted():
    return await pool_engine_get("/api/info/accepted")


@app.get("/api/v1/pool/rejected", dependencies=[Depends(require_api_token)])
async def pool_rejected():
    return await pool_engine_get("/api/info/rejected")


@app.get("/api/v1/pool/info", dependencies=[Depends(require_api_token)])
async def pool_info():
    return await pool_engine_get("/api/info")

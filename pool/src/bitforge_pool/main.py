import asyncio

from fastapi import Depends, FastAPI, HTTPException

from bitforge_pool.auth import require_api_token
from bitforge_pool.bitcoin_rpc import BitcoinRPC, BitcoinRPCError
from bitforge_pool.config import get_settings

app = FastAPI(title="BITFORGE Pool API", version="0.1.1")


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

import httpx
import pytest

from bitforge_pool.bitcoin_rpc import BitcoinRPC, BitcoinRPCError


@pytest.mark.asyncio
async def test_rpc_sends_json_rpc_request_and_basic_auth():
    seen = {}

    def handler(request):
        seen["body"] = request.read().decode()
        seen["auth"] = request.headers["authorization"]
        return httpx.Response(200, json={"result": {"blocks": 42}, "error": None, "id": 1})

    rpc = BitcoinRPC(
        "http://node.test:8332/",
        username="pool-user",
        password="pool-password",
        transport=httpx.MockTransport(handler),
    )

    assert await rpc.call("getblockchaininfo") == {"blocks": 42}
    assert '"method":"getblockchaininfo"' in seen["body"]
    assert seen["auth"].startswith("Basic ")


@pytest.mark.asyncio
async def test_rpc_preserves_explicit_empty_params():
    seen = {}

    def handler(request):
        seen["body"] = request.read().decode()
        return httpx.Response(200, json={"result": [], "error": None, "id": 1})

    rpc = BitcoinRPC(
        "http://node.test:8332/",
        username="u",
        password="p",
        transport=httpx.MockTransport(handler),
    )

    assert await rpc.call("getpeerinfo", []) == []
    assert '"params":[]' in seen["body"]


@pytest.mark.asyncio
async def test_rpc_rejects_mismatched_response_id():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200, json={"result": {}, "error": None, "id": 999}
        )
    )
    rpc = BitcoinRPC(
        "http://node.test:8332/",
        username="u",
        password="p",
        transport=transport,
    )

    with pytest.raises(BitcoinRPCError, match="ID"):
        await rpc.call("getnetworkinfo")


@pytest.mark.asyncio
async def test_rpc_rejects_bitcoin_core_error():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={
                "result": None,
                "error": {"code": -1, "message": "failure"},
                "id": 1,
            },
        )
    )
    rpc = BitcoinRPC(
        "http://node.test:8332/",
        username="u",
        password="p",
        transport=transport,
    )

    with pytest.raises(BitcoinRPCError, match="returned an error"):
        await rpc.call("getblocktemplate")


@pytest.mark.asyncio
async def test_rpc_reads_cookie_file(tmp_path):
    cookie = tmp_path / ".cookie"
    cookie.write_text("__cookie__:secret-value", encoding="utf-8")
    rpc = BitcoinRPC("http://node.test:8332/", cookie_file=cookie)

    assert rpc._auth() == ("__cookie__", "secret-value")


@pytest.mark.asyncio
async def test_rpc_fails_closed_for_missing_cookie(tmp_path):
    rpc = BitcoinRPC("http://node.test:8332/", cookie_file=tmp_path / "missing")

    with pytest.raises(BitcoinRPCError, match="cookie"):
        await rpc.call("getblockchaininfo")

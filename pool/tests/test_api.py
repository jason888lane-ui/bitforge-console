# ruff: noqa: I001
from fastapi.testclient import TestClient
from pydantic import SecretStr

from bitforge_pool import auth, main
from bitforge_pool.config import Settings


TOKEN = "test-token-" + ("x" * 40)


class FakeRPC:
    async def call(self, method, params=None):
        if method == "getblockchaininfo":
            return {
                "chain": "regtest",
                "blocks": 101,
                "headers": 101,
                "initialblockdownload": False,
            }
        if method == "getnetworkinfo":
            return {"connections": 3, "version": 270000}
        if method == "getblocktemplate":
            return {
                "height": 102,
                "version": 536870912,
                "bits": "207fffff",
                "curtime": 1700000000,
                "transactions": [{"txid": "abc"}],
                "coinbasevalue": 5000000000,
            }
        raise AssertionError(f"Unexpected RPC method: {method}")


def configured_settings():
    return Settings(
        bitforge_api_token=SecretStr(TOKEN),
        bitcoin_rpc_user="rpc-user",
        bitcoin_rpc_password=SecretStr("rpc-password"),
        bitcoin_network="regtest",
    )


def test_health_is_public_and_reports_foundation_stage():
    client = TestClient(main.app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["stage"] == "foundation"


def test_node_status_requires_bearer_token(monkeypatch):
    monkeypatch.setattr(auth, "get_settings", configured_settings)
    client = TestClient(main.app)

    response = client.get("/api/v1/node/status")

    assert response.status_code == 401


def test_node_status_reports_chain_match(monkeypatch):
    monkeypatch.setattr(auth, "get_settings", configured_settings)
    monkeypatch.setattr(main, "get_settings", configured_settings)
    monkeypatch.setattr(main, "rpc_client", FakeRPC)
    client = TestClient(main.app)

    response = client.get(
        "/api/v1/node/status", headers={"Authorization": f"Bearer {TOKEN}"}
    )

    assert response.status_code == 200
    assert response.json()["network_matches"] is True
    assert response.json()["blocks"] == 101


def test_template_probe_is_read_only(monkeypatch):
    monkeypatch.setattr(auth, "get_settings", configured_settings)
    monkeypatch.setattr(main, "rpc_client", FakeRPC)
    client = TestClient(main.app)

    response = client.get(
        "/api/v1/node/template", headers={"Authorization": f"Bearer {TOKEN}"}
    )

    assert response.status_code == 200
    assert response.json()["height"] == 102
    assert response.json()["coinbasevalue_sats"] == 5000000000
    assert response.json()["submission_enabled"] is False


@pytest.mark.asyncio
async def test_pool_engine_get_forwards_fixed_path_and_parses_json(monkeypatch):
    settings = configured_settings()
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        return __import__("httpx").Response(
            200,
            json={"status": "healthy", "checks": {"database": "connected"}},
        )

    transport = __import__("httpx").MockTransport(handler)
    result = await main.pool_engine_get("/api/health", transport)

    assert seen["url"] == "http://127.0.0.1:3334/api/health"
    assert result["status"] == "healthy"


@pytest.mark.asyncio
async def test_pool_engine_get_fails_closed_on_upstream_error(monkeypatch):
    settings = configured_settings()
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    transport = __import__("httpx").MockTransport(
        lambda request: __import__("httpx").Response(502, json={"error": "unavailable"})
    )

    from fastapi import HTTPException
    import pytest

    with pytest.raises(HTTPException) as error:
        await main.pool_engine_get("/api/pool", transport)

    assert error.value.status_code == 503


def test_pool_health_endpoint_requires_auth_and_returns_engine_health(monkeypatch):
    monkeypatch.setattr(auth, "get_settings", configured_settings)
    monkeypatch.setattr(main, "get_settings", configured_settings)

    async def fake_engine_get(path):
        assert path == "/api/health"
        return {"status": "healthy", "checks": {"database": "connected"}}

    monkeypatch.setattr(main, "pool_engine_get", fake_engine_get)
    client = TestClient(main.app)

    assert client.get("/api/v1/pool/health").status_code == 401
    response = client.get(
        "/api/v1/pool/health", headers={"Authorization": f"Bearer {TOKEN}"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

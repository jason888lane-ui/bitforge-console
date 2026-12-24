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

import pytest
from pydantic import SecretStr, ValidationError

from bitforge_pool.config import Settings


def base():
    return {
        "bitforge_api_token": SecretStr("x" * 40),
        "bitcoin_rpc_user": "rpcuser",
        "bitcoin_rpc_password": SecretStr("rpcpassword"),
    }


def test_settings_require_exactly_one_rpc_auth_method():
    values = base()
    values["bitcoin_cookie_file"] = "/tmp/.cookie"
    with pytest.raises(ValidationError):
        Settings(**values)


def test_settings_default_to_safe_disabled_features():
    settings = Settings(**base())
    assert settings.bitforge_enable_block_submission is False
    assert settings.bitforge_enable_payouts is False
    assert settings.bitcoin_network == "main"


@pytest.mark.parametrize(
    "feature",
    ["bitforge_enable_block_submission", "bitforge_enable_payouts"],
)
def test_unimplemented_money_moving_features_cannot_be_enabled(feature):
    values = base()
    values[feature] = True
    with pytest.raises(ValidationError):
        Settings(**values)


def test_short_api_token_is_rejected():
    values = base()
    values["bitforge_api_token"] = SecretStr("short")
    with pytest.raises(ValidationError):
        Settings(**values)


def test_empty_optional_cookie_env_is_ignored(monkeypatch):
    monkeypatch.setenv("BITFORGE_API_TOKEN", "x" * 40)
    monkeypatch.setenv("BITCOIN_RPC_USER", "rpcuser")
    monkeypatch.setenv("BITCOIN_RPC_PASSWORD", "rpcpassword")
    monkeypatch.setenv("BITCOIN_COOKIE_FILE", "")

    settings = Settings(_env_file=None)

    assert settings.bitcoin_cookie_file is None
    assert settings.bitcoin_rpc_user == "rpcuser"

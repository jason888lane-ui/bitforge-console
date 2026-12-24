from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="",
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )

    bitforge_env: str = "development"
    bitforge_api_token: SecretStr
    bitcoin_rpc_url: str = "http://127.0.0.1:8332/"
    pool_engine_api_url: str = "http://127.0.0.1:3334"
    pool_engine_api_timeout_seconds: float = 5.0
    bitcoin_rpc_user: str | None = None
    bitcoin_rpc_password: SecretStr | None = None
    bitcoin_cookie_file: Path | None = None
    bitcoin_network: Literal["main", "test", "signet", "regtest"] = "main"
    bitforge_enable_block_submission: bool = False
    bitforge_enable_payouts: bool = False

    @model_validator(mode="after")
    def validate_credentials(self):
        has_userpass = bool(self.bitcoin_rpc_user and self.bitcoin_rpc_password)
        has_cookie = self.bitcoin_cookie_file is not None
        if has_userpass == has_cookie:
            raise ValueError("Configure exactly one Bitcoin RPC auth method: user/password or cookie")
        if len(self.bitforge_api_token.get_secret_value()) < 32:
            raise ValueError("BITFORGE_API_TOKEN must contain at least 32 characters")
        if self.bitforge_enable_block_submission:
            raise ValueError("Block submission is not implemented; keep BITFORGE_ENABLE_BLOCK_SUBMISSION=false")
        if self.bitforge_enable_payouts:
            raise ValueError("Payout execution is not implemented; keep BITFORGE_ENABLE_PAYOUTS=false")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

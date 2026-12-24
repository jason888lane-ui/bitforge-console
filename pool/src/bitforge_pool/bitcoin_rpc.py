import itertools
from pathlib import Path
from typing import Any

import httpx


class BitcoinRPCError(RuntimeError):
    pass


class BitcoinRPC:
    def __init__(
        self,
        url: str,
        username: str | None = None,
        password: str | None = None,
        cookie_file: Path | None = None,
        timeout: float = 10.0,
    ):
        self.url = url
        self.username = username
        self.password = password
        self.cookie_file = cookie_file
        self.timeout = timeout
        self._ids = itertools.count(1)

    def _auth(self):
        if self.cookie_file:
            try:
                raw = self.cookie_file.read_text(encoding="utf-8").strip()
                username, password = raw.split(":", 1)
                return username, password
            except (OSError, ValueError) as exc:
                raise BitcoinRPCError("Unable to read Bitcoin Core RPC cookie") from exc
        if self.username and self.password:
            return self.username, self.password
        raise BitcoinRPCError("Bitcoin Core RPC authentication is not configured")

    async def call(self, method: str, params: list[Any] | None = None) -> Any:
        request = {
            "jsonrpc": "2.0",
            "id": next(self._ids),
            "method": method,
            "params": params or [],
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.url,
                    json=request,
                    auth=self._auth(),
                    headers={"content-type": "application/json"},
                )
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise BitcoinRPCError(f"Bitcoin Core RPC call failed: {method}") from exc
        if payload.get("error") is not None:
            raise BitcoinRPCError(f"Bitcoin Core RPC returned an error for {method}")
        return payload.get("result")

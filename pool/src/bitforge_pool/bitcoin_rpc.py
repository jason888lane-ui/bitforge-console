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
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.url = url
        self.username = username
        self.password = password
        self.cookie_file = cookie_file
        self.timeout = timeout
        self.transport = transport
        self._ids = itertools.count(1)

    def _auth(self) -> tuple[str, str]:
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
        request_id = next(self._ids)
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params if params is not None else [],
        }
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout, transport=self.transport
            ) as client:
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
        if not isinstance(payload, dict):
            raise BitcoinRPCError("Bitcoin Core RPC returned an invalid response")
        if payload.get("id") != request_id:
            raise BitcoinRPCError("Bitcoin Core RPC response ID did not match request")
        if payload.get("error") is not None:
            raise BitcoinRPCError(f"Bitcoin Core RPC returned an error for {method}")
        if "result" not in payload:
            raise BitcoinRPCError("Bitcoin Core RPC response did not contain a result")
        return payload["result"]

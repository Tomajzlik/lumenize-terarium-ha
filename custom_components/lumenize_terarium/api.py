"""Local tablet HTTP API. GET requests never initiate Bluetooth communication."""
from __future__ import annotations

import asyncio
import base64
import copy
import ipaddress
from typing import Any

import aiohttp


class ApiError(Exception):
    """Controller reported an error or was unreachable."""


class AuthError(ApiError):
    """Invalid web credentials."""


def endpoint(host: str, port: int) -> str:
    """The tablet server requires its literal local IPv4 address in Host."""
    try:
        addr = ipaddress.IPv4Address(host.strip())
        if not any(addr in ipaddress.IPv4Network(net) for net in
                   ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
            raise ValueError
        if not 1024 <= int(port) <= 65535:
            raise ValueError
    except (ValueError, TypeError) as err:
        raise ApiError("Zadej místní IPv4 adresu tabletu a platný port.") from err
    return f"http://{addr}:{int(port)}"


class Api:
    def __init__(self, session: aiohttp.ClientSession, host: str, port: int,
                 username: str, password: str) -> None:
        self.session = session
        self.base = endpoint(host, port)
        self.auth = "Basic " + base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        self.lock = asyncio.Lock()

    async def request(self, method: str, path: str, **kwargs: Any) -> dict:
        try:
            async with self.session.request(
                method, self.base + path, headers={"Authorization": self.auth, **kwargs.pop("headers", {})},
                timeout=aiohttp.ClientTimeout(total=10), allow_redirects=False,
                **kwargs
            ) as response:
                if response.status in (401, 403):
                    raise AuthError("Tablet odmítl přístup. Zkontroluj přihlašovací údaje a místní síť.")
                try:
                    data = await response.json(content_type=None)
                except (ValueError, aiohttp.ContentTypeError) as err:
                    raise ApiError(f"Tablet vrátil neplatnou odpověď (HTTP {response.status}).") from err
                if response.status != 200:
                    raise ApiError(str(data.get("error", "Požadavek tablet odmítl.")) if isinstance(data, dict) else "Požadavek odmítnut.")
                if not isinstance(data, dict) or data.get("apiVersion") != 2 or not isinstance(data.get("config"), dict):
                    raise ApiError("Je vyžadována aplikace LumenIZE Terárium 1.9 nebo novější s kompatibilním API.")
                return data
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise ApiError("Řídicí tablet je nedostupný.") from err

    async def state(self) -> dict:
        return await self.request("GET", "/api/state")

    async def _command(self, action: str, **data: Any) -> dict:
        return await self.request("POST", "/api/command", json={"action": action, **data},
                                  headers={"X-Lumenize-Request": "1"})

    async def command(self, action: str, **data: Any) -> dict:
        async with self.lock:
            return await self._command(action, **data)

    async def _edit(self, apply) -> dict:
        """Merge a single setting into fresh config, with optimistic revision."""
        async with self.lock:
            for attempt in range(2):
                state = await self.state()
                config = copy.deepcopy(state["config"])
                apply(config, state)
                try:
                    return await self._command("save", config=config, revision=state["revision"])
                except ApiError as err:
                    if attempt or "mezitím změněna" not in str(err):
                        raise
        raise ApiError("Nastavení se nepodařilo uložit.")

    async def set_max(self, value: int) -> dict:
        if not 0 <= value <= 100:
            raise ApiError("Maximální jas musí být 0–100 %.")
        return await self._edit(lambda config, _: config.update(max=value))

    async def set_option(self, key: str, value) -> dict:
        allowed = {"climate": ("temperate", "tropical"), "season": (-1, 0, 1, 2, 3),
                   "tropicalPreset": ("seasonal", "humid"), "weatherOverride": (-1, 0, 1, 2, 3, 4)}
        if key not in allowed or value not in allowed[key]:
            raise ApiError("Neplatná volba.")
        def change(config, state):
            if key == "weatherOverride":
                day = state["date"]
                overrides = config.setdefault("overrides", {})
                if value == -1:
                    overrides.pop(day, None)
                else:
                    overrides[day] = value
            else:
                config[key] = value
        return await self._edit(change)

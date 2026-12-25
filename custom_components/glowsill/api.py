"""Small client for the Glowsill frame's HTTP API."""

from __future__ import annotations

from typing import Any

import aiohttp

from .const import PAIR_NAME

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=15)
SCREEN_TIMEOUT = aiohttp.ClientTimeout(total=20)
# The frame waits up to 90 s for someone to tap Allow.
PAIR_TIMEOUT = aiohttp.ClientTimeout(total=100)


class GlowsillError(Exception):
    """The frame could not be reached or gave an unexpected answer."""


class GlowsillBusy(Exception):
    """The frame turned the action down for now (someone is using it)."""


class GlowsillAuthError(GlowsillError):
    """The frame no longer accepts our key (HTTP 401)."""


class GlowsillPairDeclined(GlowsillError):
    """Someone tapped Not now on the frame."""


class GlowsillPairTimeout(GlowsillError):
    """Nobody answered on the frame in time."""


class GlowsillPairBusy(GlowsillError):
    """The frame is busy with another pairing request."""


class GlowsillNoImage(GlowsillError):
    """The frame cannot draw a picture of its screen right now (HTTP 503)."""


async def async_pair(
    session: aiohttp.ClientSession, host: str, port: int
) -> dict[str, Any]:
    """Ask the frame for a key. Waits for someone to tap Allow on the frame."""
    try:
        async with session.post(
            f"http://{host}:{port}/api/pair",
            json={"name": PAIR_NAME},
            timeout=PAIR_TIMEOUT,
        ) as resp:
            if resp.status == 403:
                raise GlowsillPairDeclined
            if resp.status == 408:
                raise GlowsillPairTimeout
            if resp.status == 429:
                raise GlowsillPairBusy
            if resp.status != 200:
                raise GlowsillError(f"Unexpected answer {resp.status}")
            data = await resp.json(content_type=None)
    except TimeoutError as err:
        raise GlowsillPairTimeout from err
    except (aiohttp.ClientError, ValueError) as err:
        raise GlowsillError(str(err)) from err
    if not isinstance(data, dict) or not data.get("key") or not data.get("id"):
        raise GlowsillError("Pairing answer had no key")
    return data


class GlowsillClient:
    """Talks to one frame."""

    def __init__(
        self, session: aiohttp.ClientSession, host: str, port: int, key: str
    ) -> None:
        self._session = session
        self._base = f"http://{host}:{port}"
        self._headers = {"Authorization": f"Bearer {key}"}

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        timeout: aiohttp.ClientTimeout = REQUEST_TIMEOUT,
        params: dict[str, Any] | None = None,
        raw: bool = False,
    ) -> Any:
        try:
            async with self._session.request(
                method,
                f"{self._base}{path}",
                json=json,
                params=params,
                headers=self._headers,
                timeout=timeout,
            ) as resp:
                if resp.status == 401:
                    raise GlowsillAuthError
                if resp.status == 503 and raw:
                    raise GlowsillNoImage
                if resp.status == 409:   # the frame's own words, e.g. someone is using it right now
                    body = await resp.json(content_type=None)
                    raise GlowsillBusy(body.get("error") if isinstance(body, dict) else None)
                if resp.status >= 400:
                    raise GlowsillError(f"Unexpected answer {resp.status}")
                if raw:
                    return await resp.read()
                return await resp.json(content_type=None)
        except TimeoutError as err:
            raise GlowsillError("Timed out talking to the frame") from err
        except (aiohttp.ClientError, ValueError) as err:
            raise GlowsillError(str(err)) from err

    async def async_get_info(self) -> dict[str, Any]:
        """Fetch what the frame is doing."""
        data = await self._request("GET", "/api/info")
        if not isinstance(data, dict):
            raise GlowsillError("Unexpected info answer")
        return data

    async def async_do(self, action: str) -> None:
        """Run an action such as next, pause or restart."""
        await self._request("POST", "/api/do", json={"action": action})

    async def async_set_settings(self, **settings: Any) -> dict[str, Any]:
        """Change one or more settings; returns the settings as they now are."""
        data = await self._request("POST", "/api/settings", json=settings)
        return data if isinstance(data, dict) else {}

    async def async_get_screen(self) -> bytes:
        """Fetch a JPEG of the screen."""
        return await self._request(
            "GET",
            "/api/screen.jpg",
            params={"q": 70},
            timeout=SCREEN_TIMEOUT,
            raw=True,
        )

"""Coordinators for Glowsill."""

from __future__ import annotations

import logging
from collections.abc import Coroutine
from typing import Any

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import GlowsillBusy, GlowsillAuthError, GlowsillClient, GlowsillError
from .const import DOMAIN, MANIFEST_URL, SCAN_INTERVAL, UPDATE_CHECK_INTERVAL

_LOGGER = logging.getLogger(__name__)

type GlowsillConfigEntry = ConfigEntry[GlowsillData]


# what an action is known to change in the frame's info, shown before the next poll confirms it
_ACTION_RESULTS: dict[str, dict[str, Any]] = {
    "pause": {"paused": True},
    "resume": {"paused": False},
    "sleep": {"asleep": True},
    "wake": {"asleep": False},
}


class GlowsillCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls the frame's /api/info."""

    config_entry: GlowsillConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: GlowsillConfigEntry,
        client: GlowsillClient,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.client.async_get_info()
        except GlowsillAuthError as err:
            raise ConfigEntryAuthFailed(
                "The frame no longer recognises Home Assistant"
            ) from err
        except GlowsillError as err:
            raise UpdateFailed(f"Could not reach the frame: {err}") from err

    async def async_do(self, action: str) -> None:
        """Run an action, show what it's known to change straight away, then refresh.

        (The refresh is debounced: a resume just after a pause would otherwise show for up to 10 s as still paused.)
        """
        await self._guard(self.client.async_do(action))
        known = _ACTION_RESULTS.get(action)
        if known and self.data is not None:
            self.async_set_updated_data({**self.data, **known})
        await self.async_request_refresh()

    async def async_set_settings(self, **settings: Any) -> None:
        """Change settings, show them straight away, then refresh."""
        result = await self._guard(self.client.async_set_settings(**settings))
        if self.data is not None:
            new = dict(self.data)
            new["settings"] = {**self.data.get("settings", {}), **settings, **result}
            self.async_set_updated_data(new)
        await self.async_request_refresh()

    async def _guard[T](self, coro: Coroutine[Any, Any, T]) -> T:
        try:
            return await coro
        except GlowsillAuthError as err:
            self.config_entry.async_start_reauth(self.hass)
            raise HomeAssistantError(
                "The frame no longer recognises Home Assistant"
            ) from err
        except GlowsillBusy as err:
            raise HomeAssistantError(str(err) or "The frame is busy right now") from err
        except GlowsillError as err:
            raise HomeAssistantError(f"The frame did not answer: {err}") from err


class GlowsillLatestVersionCoordinator(DataUpdateCoordinator[str | None]):
    """Looks up the newest published software version, hourly."""

    def __init__(self, hass: HomeAssistant, entry: GlowsillConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} software",
            update_interval=UPDATE_CHECK_INTERVAL,
        )

    async def _async_update_data(self) -> str | None:
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(
                MANIFEST_URL, timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                resp.raise_for_status()
                data = await resp.json(content_type=None)
            version = data.get("version")
            return str(version) if version else None
        except (aiohttp.ClientError, TimeoutError, ValueError, AttributeError) as err:
            raise UpdateFailed(f"Could not check for new software: {err}") from err


class GlowsillData:
    """What lives in entry.runtime_data."""

    def __init__(
        self,
        coordinator: GlowsillCoordinator,
        latest: GlowsillLatestVersionCoordinator,
    ) -> None:
        self.coordinator = coordinator
        self.latest = latest

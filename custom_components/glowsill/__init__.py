"""The Glowsill photo frame integration."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import GlowsillClient
from .const import CONF_KEY, DOMAIN
from .coordinator import (
    GlowsillConfigEntry,
    GlowsillCoordinator,
    GlowsillData,
    GlowsillLatestVersionCoordinator,
)

PLATFORMS: list[Platform] = [
    Platform.BUTTON,
    Platform.CAMERA,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TIME,
    Platform.UPDATE,
]


async def async_setup_entry(hass: HomeAssistant, entry: GlowsillConfigEntry) -> bool:
    """Set up a frame."""
    client = GlowsillClient(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data[CONF_PORT],
        entry.data[CONF_KEY],
    )
    coordinator = GlowsillCoordinator(hass, entry, client)
    # Raises ConfigEntryAuthFailed / ConfigEntryNotReady as needed.
    await coordinator.async_config_entry_first_refresh()

    latest = GlowsillLatestVersionCoordinator(hass, entry)
    await latest.async_refresh()

    entry.runtime_data = GlowsillData(coordinator, latest)

    @callback
    def _keep_device_current() -> None:
        """Follow name and software version changes on the device card."""
        registry = dr.async_get(hass)
        ident = (DOMAIN, entry.unique_id)
        if hasattr(registry, "async_get_device_by_identifier"):   # (HA 2026.12 on; the older lookup goes in 2027.8)
            device = registry.async_get_device_by_identifier(ident, entry.entry_id)
        else:
            device = registry.async_get_device(identifiers={ident})
        if device is None:
            return
        data = coordinator.data
        if (
            device.sw_version != data.get("version")
            or (device.name_by_user is None and device.name != data.get("name"))
        ):
            registry.async_update_device(
                device.id,
                sw_version=data.get("version"),
                name=data.get("name") or device.name,
            )

    entry.async_on_unload(coordinator.async_add_listener(_keep_device_current))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: GlowsillConfigEntry) -> bool:
    """Unload a frame."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

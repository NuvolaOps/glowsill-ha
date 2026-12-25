"""Diagnostics for Glowsill."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import CONF_KEY
from .coordinator import GlowsillConfigEntry

TO_REDACT = {CONF_KEY, "ssid", "ip", "host"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: GlowsillConfigEntry
) -> dict[str, Any]:
    """Return diagnostics with the key (and network details) hidden."""
    coordinator = entry.runtime_data.coordinator
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "info": async_redact_data(coordinator.data, TO_REDACT),
        "latest_version": entry.runtime_data.latest.data,
    }

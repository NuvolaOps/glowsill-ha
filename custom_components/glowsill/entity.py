"""Base entity."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import GlowsillCoordinator


class GlowsillEntity(CoordinatorEntity[GlowsillCoordinator]):
    """Common bits: one device per frame."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: GlowsillCoordinator, key: str) -> None:
        super().__init__(coordinator)
        frame_id = coordinator.config_entry.unique_id
        self._attr_unique_id = f"{frame_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, frame_id)},
            name=coordinator.data.get("name") or "Glowsill",
            manufacturer="NuvolaOps",
            model="Glowsill",
            sw_version=coordinator.data.get("version"),
        )

    @property
    def info(self) -> dict[str, Any]:
        """The latest /api/info."""
        return self.coordinator.data

    @property
    def settings(self) -> dict[str, Any]:
        """The settings part of the info."""
        return self.coordinator.data.get("settings", {})

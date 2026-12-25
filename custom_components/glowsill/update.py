"""Software update."""

from __future__ import annotations

from typing import Any

from homeassistant.components.update import (
    UpdateDeviceClass,
    UpdateEntity,
    UpdateEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import GlowsillConfigEntry, GlowsillCoordinator
from .entity import GlowsillEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GlowsillConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the update entity."""
    data = entry.runtime_data
    async_add_entities([GlowsillUpdate(data.coordinator, data.latest)])


class GlowsillUpdate(GlowsillEntity, UpdateEntity):
    """New software for the frame."""

    _attr_device_class = UpdateDeviceClass.FIRMWARE
    _attr_supported_features = (
        UpdateEntityFeature.INSTALL | UpdateEntityFeature.PROGRESS
    )

    def __init__(self, coordinator: GlowsillCoordinator, latest) -> None:
        super().__init__(coordinator, "software")
        self._latest = latest

    async def async_added_to_hass(self) -> None:
        """Also follow the hourly look at the newest version."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self._latest.async_add_listener(self._handle_coordinator_update)
        )

    @property
    def _update(self) -> dict[str, Any]:
        return self.info.get("update") or {}

    @property
    def installed_version(self) -> str | None:
        """What the frame runs."""
        return self.info.get("version")

    @property
    def latest_version(self) -> str | None:
        """Newest published, or the installed one if we couldn't find out."""
        return self._latest.data or self.installed_version

    @property
    def in_progress(self) -> bool:
        """Installing now?"""
        return bool(self._update.get("busy"))

    @property
    def update_percentage(self) -> int | None:
        """How far along."""
        progress = self._update.get("progress", -1)
        if self.in_progress and isinstance(progress, int) and progress >= 0:
            return progress
        return None

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        """Look for and install new software; the frame restarts."""
        await self.coordinator.async_do("update")

"""Brightness."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import GlowsillConfigEntry, GlowsillCoordinator
from .entity import GlowsillEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GlowsillConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the brightness slider."""
    async_add_entities([GlowsillBrightness(entry.runtime_data.coordinator)])


class GlowsillBrightness(GlowsillEntity, NumberEntity):
    """Screen brightness, 5 to 100 percent."""

    _attr_native_min_value = 5
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator: GlowsillCoordinator) -> None:
        super().__init__(coordinator, "brightness")

    @property
    def native_value(self) -> float | None:
        """Current brightness."""
        return self.settings.get("brightness")

    async def async_set_native_value(self, value: float) -> None:
        """Change it."""
        await self.coordinator.async_set_settings(brightness=int(value))

"""When the frame sleeps at night."""

from __future__ import annotations

from datetime import time

from homeassistant.components.time import TimeEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import GlowsillConfigEntry, GlowsillCoordinator
from .entity import GlowsillEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GlowsillConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the two times."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [
            GlowsillNightTime(coordinator, "night_starts", "sleep_from"),
            GlowsillNightTime(coordinator, "night_ends", "sleep_to"),
        ]
    )


class GlowsillNightTime(GlowsillEntity, TimeEntity):
    """A time of day, kept by the frame as minutes after midnight."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self, coordinator: GlowsillCoordinator, key: str, setting: str
    ) -> None:
        super().__init__(coordinator, key)
        self._setting = setting

    @property
    def native_value(self) -> time | None:
        """The time, or None if the frame did not say."""
        minutes = self.settings.get(self._setting)
        if not isinstance(minutes, int):
            return None
        minutes %= 24 * 60
        return time(minutes // 60, minutes % 60)

    async def async_set_value(self, value: time) -> None:
        """Change it."""
        await self.coordinator.async_set_settings(
            **{self._setting: value.hour * 60 + value.minute}
        )

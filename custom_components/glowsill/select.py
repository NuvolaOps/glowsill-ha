"""Selects: photo time, clock, fit."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import GlowsillConfigEntry, GlowsillCoordinator
from .entity import GlowsillEntity

# seconds -> option key (translated in strings.json): the same choices as the frame's own Settings
PHOTO_TIMES: dict[int, str] = {
    30: "30_seconds",
    60: "1_minute",
    300: "5_minutes",
    900: "15_minutes",
    1800: "30_minutes",
    3600: "1_hour",
}
OPTION_TO_SECONDS = {v: k for k, v in PHOTO_TIMES.items()}


def describe_seconds(seconds: int) -> str:
    """Plain words for a time the list doesn't know."""
    if seconds % 3600 == 0:
        n, unit = seconds // 3600, "hour"
    elif seconds % 60 == 0:
        n, unit = seconds // 60, "minute"
    else:
        n, unit = seconds, "second"
    return f"{n} {unit}{'' if n == 1 else 's'}"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GlowsillConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the selects."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [
            GlowsillPhotoTime(coordinator),
            GlowsillChoice(coordinator, "clock", "clock", ["large", "small", "off"]),
            GlowsillChoice(coordinator, "fit", "fit", ["fill", "whole"]),
        ]
    )


class GlowsillPhotoTime(GlowsillEntity, SelectEntity):
    """How long each photo stays."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: GlowsillCoordinator) -> None:
        super().__init__(coordinator, "photo_time")

    @property
    def _current_seconds(self) -> int | None:
        value = self.settings.get("every_s")
        return value if isinstance(value, int) else None

    @property
    def options(self) -> list[str]:
        """The usual choices, plus whatever the frame is set to now."""
        options = list(OPTION_TO_SECONDS)
        current = self._current_seconds
        if current is not None and current not in PHOTO_TIMES:
            options.append(describe_seconds(current))
        return options

    @property
    def current_option(self) -> str | None:
        """What's chosen now."""
        current = self._current_seconds
        if current is None:
            return None
        return PHOTO_TIMES.get(current) or describe_seconds(current)

    async def async_select_option(self, option: str) -> None:
        """Change it."""
        seconds = OPTION_TO_SECONDS.get(option)
        if seconds is None:  # the custom entry: nothing to change
            return
        await self.coordinator.async_set_settings(every_s=seconds)


class GlowsillChoice(GlowsillEntity, SelectEntity):
    """A setting with a few fixed choices."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: GlowsillCoordinator,
        key: str,
        setting: str,
        options: list[str],
    ) -> None:
        super().__init__(coordinator, key)
        self._setting = setting
        self._attr_options = options

    @property
    def current_option(self) -> str | None:
        """What's chosen now."""
        value = self.settings.get(self._setting)
        return value if value in self._attr_options else None

    async def async_select_option(self, option: str) -> None:
        """Change it."""
        await self.coordinator.async_set_settings(**{self._setting: option})

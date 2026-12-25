"""Switches."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import GlowsillConfigEntry, GlowsillCoordinator
from .entity import GlowsillEntity


@dataclass(frozen=True, kw_only=True)
class GlowsillSwitchDescription(SwitchEntityDescription):
    """How to read and change one on/off thing."""

    is_on_fn: Callable[[dict[str, Any]], bool]
    on_action: str | None = None
    off_action: str | None = None
    setting: str | None = None


def _setting(name: str, default: bool = False) -> Callable[[dict[str, Any]], bool]:
    return lambda info: bool(info.get("settings", {}).get(name, default))


SWITCHES = (
    GlowsillSwitchDescription(
        key="playing",
        translation_key="playing",
        is_on_fn=lambda info: not info.get("paused", False),
        on_action="resume",
        off_action="pause",
    ),
    GlowsillSwitchDescription(
        key="screen_on",
        translation_key="screen_on",
        is_on_fn=lambda info: not info.get("asleep", False),
        on_action="wake",
        off_action="sleep",
    ),
    *(
        GlowsillSwitchDescription(
            key=key,
            translation_key=key,
            is_on_fn=_setting(setting),
            setting=setting,
            entity_category=EntityCategory.CONFIG,
        )
        for key, setting in (
            ("caption", "caption"),
            ("sleep_at_night", "sleep"),
            ("pairs", "pairs"),
            ("skip_junk", "skip_junk"),
            ("season", "season"),
            ("auto_update", "auto_update"),
        )
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GlowsillConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the switches."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(GlowsillSwitch(coordinator, d) for d in SWITCHES)


class GlowsillSwitch(GlowsillEntity, SwitchEntity):
    """An on/off thing on the frame."""

    entity_description: GlowsillSwitchDescription

    def __init__(
        self, coordinator: GlowsillCoordinator, description: GlowsillSwitchDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        """Whether it is on."""
        return self.entity_description.is_on_fn(self.info)

    async def _set(self, on: bool) -> None:
        d = self.entity_description
        if d.setting is not None:
            await self.coordinator.async_set_settings(**{d.setting: on})
            return
        action = d.on_action if on else d.off_action
        assert action is not None
        await self.coordinator.async_do(action)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on."""
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off."""
        await self._set(False)

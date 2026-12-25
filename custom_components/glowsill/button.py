"""Buttons: next, previous, restart."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.button import (
    ButtonDeviceClass,
    ButtonEntity,
    ButtonEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import GlowsillConfigEntry
from .entity import GlowsillEntity


@dataclass(frozen=True, kw_only=True)
class GlowsillButtonDescription(ButtonEntityDescription):
    """A button that runs one frame action."""

    action: str


BUTTONS = (
    GlowsillButtonDescription(key="next", translation_key="next", action="next"),
    GlowsillButtonDescription(
        key="previous", translation_key="previous", action="previous"
    ),
    GlowsillButtonDescription(
        key="restart",
        translation_key="restart",
        action="restart",
        device_class=ButtonDeviceClass.RESTART,
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GlowsillConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the buttons."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(GlowsillButton(coordinator, d) for d in BUTTONS)


class GlowsillButton(GlowsillEntity, ButtonEntity):
    """Runs an action on the frame."""

    entity_description: GlowsillButtonDescription

    def __init__(self, coordinator, description: GlowsillButtonDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        """Do it."""
        await self.coordinator.async_do(self.entity_description.action)

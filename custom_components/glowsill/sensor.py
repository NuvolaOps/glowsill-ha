"""Sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import GlowsillConfigEntry, GlowsillCoordinator
from .entity import GlowsillEntity


@dataclass(frozen=True, kw_only=True)
class GlowsillSensorDescription(SensorEntityDescription):
    """How to read one value from the info."""

    value_fn: Callable[[dict[str, Any]], Any]


SENSORS = (
    GlowsillSensorDescription(
        key="photos",
        translation_key="photos",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda i: i.get("photos"),
    ),
    GlowsillSensorDescription(
        key="wifi_signal",
        translation_key="wifi_signal",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda i: (i.get("wifi") or {}).get("rssi"),
    ),
    GlowsillSensorDescription(
        key="uptime",
        translation_key="uptime",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.HOURS,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda i: i.get("uptime"),
    ),
    GlowsillSensorDescription(
        key="started_by",
        translation_key="started_by",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda i: i.get("started_by"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GlowsillConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(GlowsillSensor(coordinator, d) for d in SENSORS)


class GlowsillSensor(GlowsillEntity, SensorEntity):
    """A number or word read from the frame."""

    entity_description: GlowsillSensorDescription

    def __init__(
        self, coordinator: GlowsillCoordinator, description: GlowsillSensorDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """The value."""
        return self.entity_description.value_fn(self.info)

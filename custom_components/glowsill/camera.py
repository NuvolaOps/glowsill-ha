"""Camera: a picture of what the screen shows now."""

from __future__ import annotations

import time

from homeassistant.components.camera import Camera
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import GlowsillError, GlowsillNoImage
from .coordinator import GlowsillConfigEntry, GlowsillCoordinator
from .entity import GlowsillEntity

# Drawing the picture costs the frame about two seconds, so reuse a recent one.
MIN_SECONDS_BETWEEN_PICTURES = 5


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GlowsillConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the screen camera."""
    async_add_entities([GlowsillScreen(entry.runtime_data.coordinator)])


class GlowsillScreen(GlowsillEntity, Camera):
    """Still picture of the screen. No stream."""

    def __init__(self, coordinator: GlowsillCoordinator) -> None:
        GlowsillEntity.__init__(self, coordinator, "screen")
        Camera.__init__(self)
        self._last_image: bytes | None = None
        self._last_fetch = 0.0

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return the screen picture; the last one if the frame can't draw now."""
        now = time.monotonic()
        if (
            self._last_image is not None
            and now - self._last_fetch < MIN_SECONDS_BETWEEN_PICTURES
        ):
            return self._last_image
        try:
            self._last_image = await self.coordinator.client.async_get_screen()
        except (GlowsillNoImage, GlowsillError):
            pass
        self._last_fetch = now
        return self._last_image

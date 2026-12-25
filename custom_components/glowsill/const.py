"""Constants for the Glowsill integration."""

from datetime import timedelta
from typing import Final

DOMAIN: Final = "glowsill"
DEFAULT_PORT: Final = 8080
PAIR_NAME: Final = "Home Assistant"

CONF_KEY: Final = "key"
CONF_FRAME_ID: Final = "id"

SCAN_INTERVAL: Final = timedelta(seconds=30)
UPDATE_CHECK_INTERVAL: Final = timedelta(hours=1)
MANIFEST_URL: Final = "https://static.nuvolaops.com/glowsill/manifest.json"

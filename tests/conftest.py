"""Fixtures: a fake frame served by aioclient_mock."""

from __future__ import annotations

import copy

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.glowsill.const import DOMAIN, MANIFEST_URL

HOST = "192.168.1.50"
BASE = f"http://{HOST}:8080"
FRAME_ID = "14c19feba678"
KEY = "k" * 64

INFO = {
    "id": FRAME_ID,
    "name": "Glowsill BD6D",
    "version": "0.2.1",
    "uptime": 205,
    "started_by": "restart",
    "photos": 249,
    "showing": ["/sdcard/From phones/18c596b23a4c.jpg"],
    "paused": False,
    "asleep": False,
    "portrait": True,
    "wifi": {"ssid": "HomeWiFi", "rssi": -58, "ip": HOST},
    "update": {"busy": False, "progress": -1, "result": "Up to date"},
    "settings": {
        "brightness": 80,
        "every_s": 60,
        "caption": True,
        "clock": "off",
        "sleep": True,
        "sleep_from": 1320,
        "sleep_to": 420,
        "pairs": True,
        "skip_junk": True,
        "season": True,
        "auto_update": True,
        "fit": "fill",
        "faces": True,
    },
}


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations):
    """Let HA see custom_components/glowsill."""


@pytest.fixture
def info() -> dict:
    return copy.deepcopy(INFO)


@pytest.fixture
def frame(aioclient_mock: AiohttpClientMocker, info: dict) -> AiohttpClientMocker:
    """A working frame."""
    aioclient_mock.get(f"{BASE}/api/info", json=info)
    aioclient_mock.get(f"{BASE}/api/screen.jpg", content=b"\xff\xd8jpeg")
    aioclient_mock.post(f"{BASE}/api/do", json={"ok": True})
    aioclient_mock.post(f"{BASE}/api/settings", json=info["settings"])
    aioclient_mock.get(MANIFEST_URL, json={"version": "0.3.0", "url": "x"})
    return aioclient_mock


@pytest.fixture
def entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Glowsill BD6D",
        unique_id=FRAME_ID,
        data={"host": HOST, "port": 8080, "key": KEY, "id": FRAME_ID},
    )


@pytest.fixture
async def setup(hass, frame, entry):
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry

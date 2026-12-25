"""Setup, coordinator and entity tests."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import aiohttp
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er
from homeassistant.core import HomeAssistant
from homeassistant.components.diagnostics import REDACTED
from homeassistant.exceptions import HomeAssistantError
import pytest

from custom_components.glowsill.diagnostics import async_get_config_entry_diagnostics

from .conftest import BASE, KEY


def _eid(hass, platform: str, key: str) -> str:
    reg = er.async_get(hass)
    eid = reg.async_get_entity_id(platform, "glowsill", f"14c19feba678_{key}")
    assert eid, key
    return eid


async def test_auth_failure_starts_reauth(hass: HomeAssistant, aioclient_mock, entry) -> None:
    aioclient_mock.get(f"{BASE}/api/info", status=401)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress_by_handler("glowsill")
    assert [f["context"]["source"] for f in flows] == ["reauth"]


async def test_network_error_retries(hass: HomeAssistant, aioclient_mock, entry) -> None:
    aioclient_mock.get(f"{BASE}/api/info", exc=aiohttp.ClientError)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_entities(hass: HomeAssistant, setup) -> None:
    assert hass.states.get(_eid(hass, "sensor", "photos")).state == "249"
    assert hass.states.get(_eid(hass, "sensor", "wifi_signal")).state == "-58"
    assert hass.states.get(_eid(hass, "switch", "playing")).state == "on"
    assert hass.states.get(_eid(hass, "switch", "screen_on")).state == "on"
    assert hass.states.get(_eid(hass, "number", "brightness")).state == "80"
    assert hass.states.get(_eid(hass, "select", "photo_time")).state == "1_minute"
    assert hass.states.get(_eid(hass, "select", "clock")).state == "off"
    assert hass.states.get(_eid(hass, "time", "night_starts")).state == "22:00:00"
    assert hass.states.get(_eid(hass, "time", "night_ends")).state == "07:00:00"
    update = hass.states.get(_eid(hass, "update", "software"))
    assert update.state == "on"
    assert update.attributes["installed_version"] == "0.2.1"
    assert update.attributes["latest_version"] == "0.3.0"
    reg = er.async_get(hass)
    assert reg.async_get(_eid(hass, "button", "restart")).entity_category == "config"


async def test_actions_and_settings(hass: HomeAssistant, setup, frame) -> None:
    await hass.services.async_call(
        "button", "press", {"entity_id": _eid(hass, "button", "next")}, blocking=True
    )
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": _eid(hass, "switch", "playing")}, blocking=True
    )
    await hass.services.async_call(
        "number", "set_value",
        {"entity_id": _eid(hass, "number", "brightness"), "value": 40}, blocking=True,
    )
    await hass.services.async_call(
        "time", "set_value",
        {"entity_id": _eid(hass, "time", "night_starts"), "time": "21:30:00"}, blocking=True,
    )
    await hass.services.async_call(
        "select", "select_option",
        {"entity_id": _eid(hass, "select", "photo_time"), "option": "5_minutes"}, blocking=True,
    )
    posts = [(c[1].path, c[2]) for c in frame.mock_calls if c[0] == "POST"]
    assert ("/api/do", {"action": "next"}) in posts
    assert ("/api/do", {"action": "pause"}) in posts
    assert ("/api/settings", {"brightness": 40}) in posts
    assert ("/api/settings", {"sleep_from": 1290}) in posts
    assert ("/api/settings", {"every_s": 300}) in posts


async def test_custom_photo_time_is_shown(hass: HomeAssistant, frame, info, entry) -> None:
    info["settings"]["every_s"] = 45
    frame.clear_requests()
    frame.get(f"{BASE}/api/info", json=info)
    frame.get("https://static.nuvolaops.com/glowsill/manifest.json", json={"version": "0.2.1"})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get(_eid(hass, "select", "photo_time"))
    assert state.state == "45 seconds"
    assert "45 seconds" in state.attributes["options"]


async def test_action_failure_raises(hass: HomeAssistant, setup, frame) -> None:
    frame.clear_requests()
    frame.post(f"{BASE}/api/do", exc=aiohttp.ClientError)
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            "button", "press", {"entity_id": _eid(hass, "button", "next")}, blocking=True
        )


async def test_update_install(hass: HomeAssistant, setup, frame) -> None:
    await hass.services.async_call(
        "update", "install", {"entity_id": _eid(hass, "update", "software")}, blocking=True
    )
    assert ("/api/do", {"action": "update"}) in [
        (c[1].path, c[2]) for c in frame.mock_calls if c[0] == "POST"
    ]


async def test_camera_returns_last_image_on_503(hass: HomeAssistant, setup, frame) -> None:
    from homeassistant.components.camera import async_get_image
    import custom_components.glowsill.camera as cam

    cam.MIN_SECONDS_BETWEEN_PICTURES = 0
    eid = _eid(hass, "camera", "screen")
    image = await async_get_image(hass, eid)
    assert image.content == b"\xff\xd8jpeg"
    frame.clear_requests()
    frame.get(f"{BASE}/api/screen.jpg", status=503)
    image = await async_get_image(hass, eid)
    assert image.content == b"\xff\xd8jpeg"


async def test_diagnostics_redacts_key(hass: HomeAssistant, setup) -> None:
    diag = await async_get_config_entry_diagnostics(hass, setup)
    assert diag["entry"]["key"] == REDACTED
    assert KEY not in str(diag)


async def test_resume_shows_at_once(hass: HomeAssistant, setup, entry) -> None:
    # Paused, then resumed straight after: the refresh after the resume is held back (debounced), so the switch must
    # show "on" without waiting for it (it used to sit at "off" for ~8 s). The held-back refresh is stood in for here.
    coordinator = entry.runtime_data.coordinator
    eid = _eid(hass, "switch", "playing")
    with patch.object(coordinator, "async_request_refresh", AsyncMock()):
        await hass.services.async_call("switch", "turn_off", {"entity_id": eid}, blocking=True)
        assert hass.states.get(eid).state == "off"
        await hass.services.async_call("switch", "turn_on", {"entity_id": eid}, blocking=True)
        assert hass.states.get(eid).state == "on"


async def test_next_while_someone_uses_the_frame(hass: HomeAssistant, setup, frame, info) -> None:
    frame.clear_requests()
    frame.get(f"{BASE}/api/info", json=info)
    frame.post(f"{BASE}/api/do", status=409, json={"error": "Someone is using the frame right now"})
    with pytest.raises(HomeAssistantError, match="Someone is using the frame right now"):
        await hass.services.async_call(
            "button", "press", {"entity_id": _eid(hass, "button", "next")}, blocking=True
        )

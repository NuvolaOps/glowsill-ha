"""Against a real frame (not run by default): GLOWSILL_LIVE=192.168.23.250 pytest tests/test_live.py -p no:cacheprovider

Pairing needs someone to tap Allow on the frame; GLOWSILL_ALLOW_CMD names a file that, appended "a", taps it
(the frame's USB test line), else tap it by hand within 90 s.
"""

from __future__ import annotations

import asyncio
import os
import threading
import time

import pytest
import pytest_socket
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.components.camera import async_get_image

HOST = os.environ.get("GLOWSILL_LIVE")
pytestmark = pytest.mark.skipif(not HOST, reason="no live frame")


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    pass


@pytest.fixture(autouse=True)
def _net():
    pytest_socket.enable_socket()
    pytest_socket.socket_allow_hosts([HOST, "127.0.0.1", "static.nuvolaops.com"], allow_unix_socket=True)


def _tap_allow():
    f = os.environ.get("GLOWSILL_ALLOW_CMD")
    if not f:
        return
    def go():
        time.sleep(4)
        with open(f, "a") as fh:
            fh.write("a\n")
    threading.Thread(target=go, daemon=True).start()


def _eid(hass, platform, key, fid):
    return er.async_get(hass).async_get_entity_id(platform, "glowsill", f"{fid}_{key}")


async def test_live(hass: HomeAssistant) -> None:
    r = await hass.config_entries.flow.async_init("glowsill", context={"source": "user"})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"host": HOST, "port": 8080})
    assert r["step_id"] == "confirm"
    _tap_allow()
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
    assert r["type"] == "create_entry", r
    entry = r["result"]
    fid = entry.unique_id
    await hass.async_block_till_done()
    print("entry:", entry.title, fid)

    photos = hass.states.get(_eid(hass, "sensor", "photos", fid))
    bright = _eid(hass, "number", "brightness", fid)
    print("photos:", photos.state, "brightness:", hass.states.get(bright).state)
    assert int(photos.state) > 0
    was = float(hass.states.get(bright).state)

    await hass.services.async_call("number", "set_value", {"entity_id": bright, "value": 30}, blocking=True)
    await asyncio.sleep(1)
    await entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert float(hass.states.get(bright).state) == 30
    await hass.services.async_call("number", "set_value", {"entity_id": bright, "value": was}, blocking=True)

    for key in ("next", "previous"):
        eid = _eid(hass, "button", key, fid)
        assert eid, key
        await hass.services.async_call("button", "press", {"entity_id": eid}, blocking=True)
        await asyncio.sleep(1.5)

    cam = _eid(hass, "camera", "screen", fid)
    img = await async_get_image(hass, cam)
    print("camera:", len(img.content), "bytes", img.content_type)
    assert img.content[:2] == b"\xff\xd8"

    upd = hass.states.get(_eid(hass, "update", "software", fid))
    print("update:", upd and upd.state, upd and upd.attributes.get("installed_version"),
          upd and upd.attributes.get("latest_version"))

    for st in hass.states.async_all():
        if st.entity_id.split(".")[1].startswith("glowsill"):
            print(f"  {st.entity_id} = {st.state}")
    await hass.config_entries.async_unload(entry.entry_id)

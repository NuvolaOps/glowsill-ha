"""Config flow tests."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from custom_components.glowsill.const import DOMAIN

from .conftest import BASE, FRAME_ID, HOST, KEY

PAIR_OK = {"key": KEY, "id": FRAME_ID, "name": "Glowsill BD6D"}


def _zeroconf(host: str = HOST) -> ZeroconfServiceInfo:
    return ZeroconfServiceInfo(
        ip_address=host,
        ip_addresses=[host],
        hostname="glowsill-bd6d.local.",
        name="glowsill-bd6d._glowsill._tcp.local.",
        port=8080,
        properties={"id": FRAME_ID, "version": "0.2.1"},
        type="_glowsill._tcp.local.",
    )


async def test_zeroconf(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.post(f"{BASE}/api/pair", json=PAIR_OK)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=_zeroconf()
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Glowsill BD6D"
    assert result["data"] == {"host": HOST, "port": 8080, "key": KEY, "id": FRAME_ID}
    assert result["result"].unique_id == FRAME_ID
    assert aioclient_mock.mock_calls[0][2] == {"name": "Home Assistant"}


async def test_manual(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.post(f"{BASE}/api/pair", json=PAIR_OK)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": HOST, "port": 8080}
    )
    assert result["step_id"] == "confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["key"] == KEY


async def test_declined_then_retry(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.post(f"{BASE}/api/pair", status=403, json={"error": "declined"})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=_zeroconf()
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "declined"}

    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{BASE}/api/pair", json=PAIR_OK)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_timeout_and_busy(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.post(f"{BASE}/api/pair", status=408, json={"error": "timeout"})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=_zeroconf()
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {"base": "timeout"}

    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{BASE}/api/pair", status=429, json={"error": "busy"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {"base": "busy"}

    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{BASE}/api/pair", exc=TimeoutError)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {"base": "timeout"}


async def test_cannot_connect(hass: HomeAssistant, aioclient_mock) -> None:
    import aiohttp

    aioclient_mock.post(f"{BASE}/api/pair", exc=aiohttp.ClientError)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": HOST, "port": 8080}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {"base": "cannot_connect"}


async def test_zeroconf_already_configured_updates_host(
    hass: HomeAssistant, setup
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_ZEROCONF},
        data=_zeroconf("192.168.1.99"),
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert setup.data["host"] == "192.168.1.99"


async def test_reauth(hass: HomeAssistant, frame, entry) -> None:
    entry.add_to_hass(hass)
    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    frame.post(f"{BASE}/api/pair", json={**PAIR_OK, "key": "n" * 64})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data["key"] == "n" * 64


async def test_reauth_wrong_frame(hass: HomeAssistant, frame, entry) -> None:
    entry.add_to_hass(hass)
    result = await entry.start_reauth_flow(hass)
    frame.post(f"{BASE}/api/pair", json={**PAIR_OK, "id": "ffffffffffff"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["reason"] == "wrong_frame"

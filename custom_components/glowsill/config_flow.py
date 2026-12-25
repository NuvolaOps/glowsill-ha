"""Config flow for Glowsill."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .api import (
    GlowsillError,
    GlowsillPairBusy,
    GlowsillPairDeclined,
    GlowsillPairTimeout,
    async_pair,
)
from .const import CONF_FRAME_ID, CONF_KEY, DEFAULT_PORT, DOMAIN

_LOGGER = logging.getLogger(__name__)


class GlowsillConfigFlow(ConfigFlow, domain=DOMAIN):
    """Find a frame, ask it to allow us, keep the key."""

    VERSION = 1

    def __init__(self) -> None:
        self._host: str = ""
        self._port: int = DEFAULT_PORT
        self._name: str = "Glowsill"

    # -- finding the frame -------------------------------------------------

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Type in the frame's address."""
        if user_input is not None:
            self._host = user_input[CONF_HOST].strip()
            self._port = user_input[CONF_PORT]
            return await self.async_step_confirm()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOST): str,
                    vol.Required(CONF_PORT, default=DEFAULT_PORT): vol.All(
                        vol.Coerce(int), vol.Range(min=1, max=65535)
                    ),
                }
            ),
        )

    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> ConfigFlowResult:
        """A frame announced itself on the network."""
        frame_id = discovery_info.properties.get("id")
        if not frame_id:
            return self.async_abort(reason="cannot_connect")
        await self.async_set_unique_id(frame_id)
        self._abort_if_unique_id_configured(
            updates={CONF_HOST: discovery_info.host, CONF_PORT: discovery_info.port}
        )
        self._host = discovery_info.host
        self._port = discovery_info.port or DEFAULT_PORT
        # Name shown in the "new device found" card, e.g. "Glowsill BD6D".
        self._name = discovery_info.name.split(".")[0] or "Glowsill"
        self.context["title_placeholders"] = {"name": self._name}
        return await self.async_step_confirm()

    # -- pairing -----------------------------------------------------------

    async def _pair(self) -> tuple[dict[str, Any] | None, str | None]:
        """Pair with the frame; returns (answer, error)."""
        try:
            data = await async_pair(
                async_get_clientsession(self.hass), self._host, self._port
            )
        except GlowsillPairDeclined:
            return None, "declined"
        except GlowsillPairTimeout:
            return None, "timeout"
        except GlowsillPairBusy:
            return None, "busy"
        except GlowsillError as err:
            _LOGGER.debug("Pairing failed: %s", err)
            return None, "cannot_connect"
        return data, None

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask the frame to allow Home Assistant; the person taps Allow."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data, error = await self._pair()
            if data is not None:
                await self.async_set_unique_id(data["id"])
                self._abort_if_unique_id_configured(
                    updates={
                        CONF_HOST: self._host,
                        CONF_PORT: self._port,
                        CONF_KEY: data["key"],
                    }
                )
                return self.async_create_entry(
                    title=data.get("name") or self._name,
                    data={
                        CONF_HOST: self._host,
                        CONF_PORT: self._port,
                        CONF_KEY: data["key"],
                        CONF_FRAME_ID: data["id"],
                    },
                )
            errors["base"] = error or "cannot_connect"
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={"name": self._name},
            errors=errors,
        )

    # -- re-pairing --------------------------------------------------------

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """The frame stopped accepting our key."""
        self._host = entry_data[CONF_HOST]
        self._port = entry_data[CONF_PORT]
        self._name = self._get_reauth_entry().title
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pair again."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            data, error = await self._pair()
            if data is not None:
                if data["id"] != entry.unique_id:
                    return self.async_abort(reason="wrong_frame")
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_KEY: data["key"]}
                )
            errors["base"] = error or "cannot_connect"
        self.context["title_placeholders"] = {"name": self._name}
        return self.async_show_form(
            step_id="reauth_confirm",
            description_placeholders={"name": self._name},
            errors=errors,
        )

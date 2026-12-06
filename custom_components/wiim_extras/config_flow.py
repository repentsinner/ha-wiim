"""Config flow for WiiM Extras."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import WiimApiError, WiimSubClient
from .const import CONF_HOST, CONF_MAINS, DOMAIN

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_MAINS): str,
    }
)


def _parse_mains(raw: str) -> list[str]:
    """Returns the host list from a comma-separated field, blanks dropped."""
    return [host.strip() for host in raw.split(",") if host.strip()]


class WiimExtrasConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for WiiM Extras."""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Collect the subwoofer host and its candidate mains."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            mains = _parse_mains(user_input[CONF_MAINS])
            if not mains:
                errors[CONF_MAINS] = "no_mains"
            else:
                session = async_get_clientsession(self.hass)
                client = WiimSubClient(session)
                try:
                    sub = await client.status_ex(host)
                except WiimApiError:
                    errors["base"] = "cannot_connect"
                else:
                    if not sub["uuid"]:
                        errors["base"] = "cannot_connect"
                    else:
                        await self.async_set_unique_id(sub["uuid"])
                        self._abort_if_unique_id_configured()
                        return self.async_create_entry(
                            title=sub["name"] or "WiiM subwoofer",
                            data={CONF_HOST: host, CONF_MAINS: mains},
                        )

        return self.async_show_form(
            step_id="user",
            # Home Assistant types data_schema as its probatio schema; the
            # integration builds a voluptuous schema, accepted at runtime.
            data_schema=STEP_USER_SCHEMA,  # pyright: ignore[reportArgumentType]
            errors=errors,
        )

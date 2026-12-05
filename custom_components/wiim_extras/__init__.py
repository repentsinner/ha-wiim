"""The WiiM Extras integration.

Adds the WiiM/LinkPlay subwoofer topology the first-party ``wiim``
integration does not expose: which main a wireless sub is paired to, and its
DSP. It drives the local LinkPlay HTTP API directly.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import WiimSubClient
from .const import CONF_HOST, CONF_MAINS, REQUEST_TIMEOUT_SECONDS
from .coordinator import WiimSubCoordinator

type WiimExtrasConfigEntry = ConfigEntry[WiimSubCoordinator]

PLATFORMS: list[Platform] = [
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: WiimExtrasConfigEntry) -> bool:
    """Set up WiiM Extras from a config entry."""
    # WiiM serves the httpapi over HTTPS with a self-signed certificate, so
    # the shared session must skip verification.
    session = async_get_clientsession(hass, verify_ssl=False)
    client = WiimSubClient(session, REQUEST_TIMEOUT_SECONDS)

    coordinator = WiimSubCoordinator(
        hass,
        entry,
        client,
        sub_host=entry.data[CONF_HOST],
        main_hosts=list(entry.data[CONF_MAINS]),
    )
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: WiimExtrasConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

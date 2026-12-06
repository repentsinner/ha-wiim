"""Coordinator that tracks which main owns the subwoofer, and its DSP."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import WiimApiError, WiimSubClient
from .const import DOMAIN, UPDATE_INTERVAL_SECONDS

_LOGGER = logging.getLogger(__name__)

# Whole-poll budget: the per-request timeout guards one call, this guards the
# fan-out across every main plus the sub.
REQUEST_BUDGET_SECONDS = 30


@dataclass
class MainSpeaker:
    """A candidate main the subwoofer can pair to."""

    host: str
    name: str
    uuid: str


@dataclass
class SubState:
    """The subwoofer state one poll produces."""

    owner_host: str | None = None
    owner_name: str | None = None
    lpf: dict[str, int] = field(default_factory=dict)


class WiimSubCoordinator(DataUpdateCoordinator[SubState]):
    """Polls the mains for subwoofer ownership and the sub for its DSP.

    ``getStatusEx`` on each device resolves names and UUIDs once at setup,
    because they change rarely and a per-poll lookup would multiply the
    requests. Each poll then asks every main whether it owns the sub, and
    reads the sub's DSP.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: WiimSubClient,
        sub_host: str,
        main_hosts: list[str],
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=UPDATE_INTERVAL_SECONDS),
        )
        self.client = client
        self.sub_host = sub_host
        self._main_hosts = main_hosts
        self.sub_uuid: str = ""
        self.sub_name: str = "Subwoofer"
        self.mains: list[MainSpeaker] = []

    async def _async_setup(self) -> None:
        """Resolves the sub's and the mains' identities once.

        Raises ConfigEntryNotReady when the sub is unreachable or reports no
        UUID, because every later operation keys off that UUID.
        """
        try:
            sub = await self.client.status_ex(self.sub_host)
        except WiimApiError as err:
            raise ConfigEntryNotReady(
                f"subwoofer at {self.sub_host} unreachable: {err}"
            ) from err
        if not sub["uuid"]:
            raise ConfigEntryNotReady(f"subwoofer at {self.sub_host} reported no UUID")
        self.sub_uuid = sub["uuid"]
        self.sub_name = sub["name"] or self.sub_name

        mains: list[MainSpeaker] = []
        for host in self._main_hosts:
            try:
                info = await self.client.status_ex(host)
            except WiimApiError as err:
                _LOGGER.warning("main at %s unreachable during setup: %s", host, err)
                continue
            if not info["uuid"]:
                _LOGGER.warning("main at %s reported no UUID; skipping", host)
                continue
            mains.append(
                MainSpeaker(host=host, name=info["name"] or host, uuid=info["uuid"])
            )
        self.mains = mains

    def main_by_name(self, name: str) -> MainSpeaker | None:
        """Returns the configured main with this display name, or None."""
        return next((m for m in self.mains if m.name == name), None)

    def main_by_host(self, host: str) -> MainSpeaker | None:
        """Returns the configured main with this host, or None."""
        return next((m for m in self.mains if m.host == host), None)

    async def _async_update_data(self) -> SubState:
        """Finds the current owner and reads the sub's DSP."""
        state = SubState()
        try:
            async with asyncio.timeout(REQUEST_BUDGET_SECONDS):
                for main in self.mains:
                    try:
                        if await self.client.is_pair_owner(main.host, self.sub_uuid):
                            state.owner_host = main.host
                            state.owner_name = main.name
                            break
                    except WiimApiError as err:
                        _LOGGER.debug("pair-info poll of %s failed: %s", main.host, err)
                try:
                    state.lpf = await self.client.get_lpf(self.sub_host)
                except WiimApiError as err:
                    _LOGGER.debug("getSubLPF poll failed: %s", err)
        except TimeoutError as err:
            raise UpdateFailed(f"polling WiiM devices timed out: {err}") from err
        return state

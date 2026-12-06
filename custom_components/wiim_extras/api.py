"""Subwoofer control over the WiiM/LinkPlay HTTP API.

Transport, TLS and JSON decoding belong to the first-party ``wiim`` library's
``WiimApiEndpoint`` — the same client the core ``wiim`` integration runs on.
This client adds the subwoofer commands that library does not expose,
building each one with ``commands`` and reading the decoded reply with
``parse``. WiiM serves the API over HTTPS with a self-signed certificate, so
each endpoint is built with ``verify_ssl=False``.

One client serves a whole config entry, addressing the subwoofer and each
candidate main by host, so it caches one endpoint per host.
"""

from __future__ import annotations

import logging

from aiohttp import ClientSession
from wiim.consts import WiimHttpCommand
from wiim.endpoint import WiimApiEndpoint
from wiim.exceptions import WiimException

from . import commands, parse

_LOGGER = logging.getLogger(__name__)

# WiiM serves the httpapi over TLS on the default HTTPS port.
_HTTPS_PORT = 443


class WiimApiError(Exception):
    """Raised when a request fails to reach the device or it rejects a command."""


class WiimSubClient:
    """Issues subwoofer commands to WiiM speakers over the local HTTP API."""

    def __init__(self, session: ClientSession) -> None:
        self._session = session
        self._endpoints: dict[str, WiimApiEndpoint] = {}

    def _endpoint(self, host: str) -> WiimApiEndpoint:
        """Returns a cached endpoint for one host, building it on first use."""
        endpoint = self._endpoints.get(host)
        if endpoint is None:
            endpoint = WiimApiEndpoint(
                protocol="https",
                port=_HTTPS_PORT,
                endpoint=host,
                session=self._session,
                verify_ssl=False,
            )
            self._endpoints[host] = endpoint
        return endpoint

    async def _json(self, host: str, command: str) -> dict:
        """Returns the decoded JSON reply to one command, or raises WiimApiError."""
        try:
            return await self._endpoint(host).json_request(command)
        except WiimException as err:
            raise WiimApiError(f"request to {host} failed: {err}") from err

    async def _ok(self, host: str, command: str) -> None:
        """Sends a command that must answer OK, raising WiimApiError otherwise."""
        try:
            await self._endpoint(host).request(command)
        except WiimException as err:
            raise WiimApiError(f"command to {host} rejected: {err}") from err

    async def status_ex(self, host: str) -> dict[str, str | None]:
        """Returns the device's UUID and name from getStatusEx."""
        data = await self._json(host, WiimHttpCommand.DEVICE_STATUS)
        return parse.parse_status_ex(data)

    async def is_pair_owner(self, main_host: str, sub_uuid: str) -> bool:
        """Returns whether this main currently owns the given subwoofer."""
        info = await self._json(main_host, commands.get_pair_info_command())
        return parse.is_paired_to(info, sub_uuid)

    async def get_lpf(self, sub_host: str) -> dict[str, int]:
        """Returns the subwoofer's DSP fields from getSubLPF."""
        return parse.parse_lpf(await self._json(sub_host, commands.get_lpf_command()))

    async def set_lpf(self, sub_host: str, field: str, value: int) -> None:
        """Writes one DSP field to the subwoofer, raising on a failure reply."""
        await self._ok(sub_host, commands.set_lpf_command(field, value))

    async def pair(
        self, sub_host: str, main_ip: str, main_name: str, main_uuid: str
    ) -> None:
        """Pairs the subwoofer to a main, raising on a failure reply.

        The command goes to the subwoofer; its payload describes the main.
        """
        await self._ok(sub_host, commands.pair_command(main_ip, main_name, main_uuid))

    async def forget(self, main_host: str, sub_uuid: str) -> None:
        """Unpairs the subwoofer, sending the forget command to its main.

        A device that no longer owns the sub may answer non-OK; that is
        logged, not raised, so an unpair of an already-unpaired sub is a
        no-op rather than an error.
        """
        try:
            await self._endpoint(main_host).request(commands.forget_command(sub_uuid))
        except WiimException as err:
            _LOGGER.debug("subwooferForget on %s returned non-OK: %s", main_host, err)

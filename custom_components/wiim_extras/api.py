"""Async LinkPlay HTTP API client for the subwoofer topology.

Wraps the pure command builders in ``commands`` and the response parsers in
``parse`` with aiohttp calls to ``https://<host>/httpapi.asp``. WiiM speakers
serve this over HTTPS with a self-signed certificate, so the caller passes a
session created with ``verify_ssl=False``.

The client holds no Home Assistant types; the coordinator owns that seam.
"""

from __future__ import annotations

import asyncio
import logging

import aiohttp

from . import commands, parse

_LOGGER = logging.getLogger(__name__)


class WiimApiError(Exception):
    """Raised when a LinkPlay request fails to reach the device or returns an error."""


class WiimSubClient:
    """Talks to WiiM speakers over the local LinkPlay HTTP API.

    One client serves a whole config entry: it addresses the subwoofer and
    each candidate main by host, so it takes the target host per call rather
    than binding to one device.
    """

    def __init__(self, session: aiohttp.ClientSession, timeout: float) -> None:
        self._session = session
        self._timeout = timeout

    async def _get(self, host: str, command: str) -> str:
        """Returns the raw body of one httpapi command, or raises WiimApiError."""
        url = commands.command_url(host, command)
        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.get(url) as response:
                    response.raise_for_status()
                    return await response.text()
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise WiimApiError(f"request to {host} failed: {err}") from err

    async def status_ex(self, host: str) -> dict[str, str | None]:
        """Returns the device's UUID and name from getStatusEx."""
        return parse.parse_status_ex(await self._get(host, "getStatusEx"))

    async def is_pair_owner(self, main_host: str, sub_uuid: str) -> bool:
        """Returns whether this main currently owns the given subwoofer."""
        body = await self._get(main_host, commands.get_pair_info_command())
        return parse.is_paired_to(body, sub_uuid)

    async def get_lpf(self, sub_host: str) -> dict[str, int]:
        """Returns the subwoofer's DSP fields from getSubLPF."""
        return parse.parse_lpf(await self._get(sub_host, commands.get_lpf_command()))

    async def set_lpf(self, sub_host: str, field: str, value: int) -> None:
        """Writes one DSP field to the subwoofer, raising on a failure reply."""
        body = await self._get(sub_host, commands.set_lpf_command(field, value))
        if not parse.command_succeeded(body):
            raise WiimApiError(f"setSubLPF {field} rejected by {sub_host}: {body!r}")

    async def pair(
        self, sub_host: str, main_ip: str, main_name: str, main_uuid: str
    ) -> None:
        """Pairs the subwoofer to a main, raising on a failure reply.

        The command goes to the subwoofer; its payload describes the main.
        """
        command = commands.pair_command(main_ip, main_name, main_uuid)
        body = await self._get(sub_host, command)
        if not parse.command_succeeded(body):
            raise WiimApiError(f"subwooferPair rejected by {sub_host}: {body!r}")

    async def forget(self, main_host: str, sub_uuid: str) -> None:
        """Unpairs the subwoofer, sending the forget command to its main.

        A device that no longer owns the sub may answer non-OK; that is
        logged, not raised, so an unpair of an already-unpaired sub is a
        no-op rather than an error.
        """
        body = await self._get(main_host, commands.forget_command(sub_uuid))
        if not parse.command_succeeded(body):
            _LOGGER.debug("subwooferForget on %s returned %r", main_host, body)

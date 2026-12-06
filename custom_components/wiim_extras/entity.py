"""Shared base for WiiM Extras entities."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import WiimSubCoordinator


class WiimSubEntity(CoordinatorEntity[WiimSubCoordinator]):
    """Base entity bound to the subwoofer's coordinator.

    Every entity shares one device, the subwoofer, identified by its UUID so
    it stays stable across a hostname change.
    """

    _attr_has_entity_name = True

    def __init__(self, coordinator: WiimSubCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.sub_uuid}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.sub_uuid)},
            name=coordinator.sub_name,
            manufacturer="WiiM",
            model="Wireless subwoofer",
        )

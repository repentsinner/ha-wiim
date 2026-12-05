"""Sensor reporting the main the subwoofer is paired to."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import WiimExtrasConfigEntry
from .entity import WiimSubEntity
from .select import UNPAIRED_LABEL


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WiimExtrasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the paired-main sensor."""
    async_add_entities([SubPairedMainSensor(entry.runtime_data)])


class SubPairedMainSensor(WiimSubEntity, SensorEntity):
    """Reports the subwoofer's current main as plain text."""

    _attr_translation_key = "paired_main"
    _attr_icon = "mdi:speaker"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "paired_main_sensor")

    @property
    def native_value(self) -> str:
        return self.coordinator.data.owner_name or UNPAIRED_LABEL

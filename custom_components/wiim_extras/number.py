"""Number entities for the subwoofer's DSP (crossover, level, phase, delay)."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import WiimExtrasConfigEntry
from .const import DSP_FIELDS, DspField
from .coordinator import WiimSubCoordinator
from .entity import WiimSubEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WiimExtrasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one number per DSP field."""
    coordinator = entry.runtime_data
    async_add_entities(SubDspNumber(coordinator, dsp) for dsp in DSP_FIELDS)


class SubDspNumber(WiimSubEntity, NumberEntity):
    """Reads and writes one getSubLPF/setSubLPF DSP field."""

    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: WiimSubCoordinator, dsp: DspField) -> None:
        super().__init__(coordinator, f"dsp_{dsp.key}")
        self._dsp = dsp
        self._attr_translation_key = f"dsp_{dsp.key}"
        self._attr_native_min_value = dsp.min_value
        self._attr_native_max_value = dsp.max_value
        self._attr_native_step = dsp.step
        self._attr_native_unit_of_measurement = dsp.unit

    @property
    def native_value(self) -> float | None:
        value = self.coordinator.data.lpf.get(self._dsp.key)
        return float(value) if value is not None else None

    async def async_set_native_value(self, value: float) -> None:
        """Writes the field to the subwoofer and refreshes."""
        await self.coordinator.client.set_lpf(
            self.coordinator.sub_host, self._dsp.key, int(value)
        )
        await self.coordinator.async_request_refresh()

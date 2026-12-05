"""Select entity for the main the subwoofer is paired to."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import WiimExtrasConfigEntry
from .entity import WiimSubEntity

# Shown when the sub is paired to no main; selecting it unpairs the sub.
UNPAIRED_LABEL = "Unpaired"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WiimExtrasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the paired-main select."""
    async_add_entities([SubPairedMainSelect(entry.runtime_data)])


class SubPairedMainSelect(WiimSubEntity, SelectEntity):
    """Selects which main owns the subwoofer, and moves it on change."""

    _attr_translation_key = "paired_main"
    _attr_icon = "mdi:speaker-multiple"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "paired_main")

    @property
    def options(self) -> list[str]:
        return [main.name for main in self.coordinator.mains] + [UNPAIRED_LABEL]

    @property
    def current_option(self) -> str:
        return self.coordinator.data.owner_name or UNPAIRED_LABEL

    async def async_select_option(self, option: str) -> None:
        """Pairs the sub to the chosen main, or unpairs it."""
        coordinator = self.coordinator
        if option == UNPAIRED_LABEL:
            owner_host = coordinator.data.owner_host
            if owner_host:
                await coordinator.client.forget(owner_host, coordinator.sub_uuid)
        else:
            main = coordinator.main_by_name(option)
            if main is None:
                return
            await coordinator.client.pair(
                coordinator.sub_host, main.host, main.name, main.uuid
            )
        await coordinator.async_request_refresh()

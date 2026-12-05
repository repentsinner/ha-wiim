"""Button that unpairs the subwoofer from its current main."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import WiimExtrasConfigEntry
from .entity import WiimSubEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WiimExtrasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the unpair button."""
    async_add_entities([SubUnpairButton(entry.runtime_data)])


class SubUnpairButton(WiimSubEntity, ButtonEntity):
    """Unpairs the subwoofer, leaving it owned by no main."""

    _attr_translation_key = "unpair"
    _attr_icon = "mdi:speaker-off"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "unpair")

    async def async_press(self) -> None:
        """Sends the forget command to the current owner, if any."""
        coordinator = self.coordinator
        owner_host = coordinator.data.owner_host
        if owner_host:
            await coordinator.client.forget(owner_host, coordinator.sub_uuid)
            await coordinator.async_request_refresh()

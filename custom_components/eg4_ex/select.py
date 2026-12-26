"""Write-only select controls for documented EG4 EX settings."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_ENABLE_WRITES, DEFAULT_ENABLE_WRITES, DOMAIN, SAFE_SELECT_CONTROLS
from .coordinator import Eg4ExCoordinator
from .entity import Eg4ExEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up write selects when the user enabled writes and the inverter lists them."""
    if not entry.options.get(CONF_ENABLE_WRITES, DEFAULT_ENABLE_WRITES):
        return
    coordinator: Eg4ExCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = []
    for field_id, name in SAFE_SELECT_CONTROLS.items():
        control = coordinator.data.controls.get(field_id) if coordinator.data else None
        if control and control.options:
            entities.append(Eg4ExSelect(coordinator, field_id, name))
    async_add_entities(entities)


class Eg4ExSelect(Eg4ExEntity, SelectEntity):
    """A documented inverter setting that writes through the cloud."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: Eg4ExCoordinator, field_id: str, name: str) -> None:
        super().__init__(coordinator, f"write_{field_id}")
        self._field_id = field_id
        self._attr_name = name

    @property
    def options(self) -> list[str]:
        control = self._control
        if control is None:
            return []
        return list(control.options.values())

    @property
    def current_option(self) -> str | None:
        control = self._control
        if control is None or control.value is None:
            return None
        if control.value in control.options:
            return control.options[control.value]
        for label in control.options.values():
            if label == control.value:
                return label
        return control.value

    async def async_select_option(self, option: str) -> None:
        control = self._control
        if control is None:
            return
        key = next((item for item, label in control.options.items() if label == option), option)
        await self.coordinator.async_write_control(self._field_id, key)

    @property
    def _control(self):
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.controls.get(self._field_id)

"""Write-only number controls for documented EG4 EX charge limits."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfElectricCurrent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_ENABLE_WRITES, DEFAULT_ENABLE_WRITES, DOMAIN, SAFE_NUMBER_CONTROLS
from .coordinator import Eg4ExCoordinator
from .entity import Eg4ExEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up write numbers when enabled and advertised by the inverter."""
    if not entry.options.get(CONF_ENABLE_WRITES, DEFAULT_ENABLE_WRITES):
        return
    coordinator: Eg4ExCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = []
    for field_id, meta in SAFE_NUMBER_CONTROLS.items():
        control = coordinator.data.controls.get(field_id) if coordinator.data else None
        if control:
            entities.append(Eg4ExNumber(coordinator, field_id, meta))
    async_add_entities(entities)


class Eg4ExNumber(Eg4ExEntity, NumberEntity):
    """A documented charging-current write."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX
    _attr_native_unit_of_measurement = UnitOfElectricCurrent.AMPERE

    def __init__(self, coordinator: Eg4ExCoordinator, field_id: str, meta: dict) -> None:
        super().__init__(coordinator, f"write_{field_id}")
        self._field_id = field_id
        self._attr_name = meta["name"]
        self._attr_native_min_value = float(meta["min"])
        self._attr_native_max_value = float(meta["max"])
        self._attr_native_step = float(meta["step"])

    @property
    def native_value(self) -> float | None:
        if self.coordinator.data is None:
            return None
        control = self.coordinator.data.controls.get(self._field_id)
        if control is None or control.value in {None, ""}:
            return None
        try:
            return float(control.value)
        except ValueError:
            return None

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_write_control(self._field_id, str(int(value)))

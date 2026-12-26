"""Binary sensors for the EG4 EX integration."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import Eg4ExCoordinator
from .entity import Eg4ExEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up EG4 EX binary sensors."""
    coordinator: Eg4ExCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            Eg4ExProblemSensor(coordinator),
            Eg4ExOnlineSensor(coordinator),
        ]
    )


class Eg4ExProblemSensor(Eg4ExEntity, BinarySensorEntity):
    """True when the cloud reports an active fault or warning."""

    _attr_translation_key = "problem"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: Eg4ExCoordinator) -> None:
        super().__init__(coordinator, "problem")

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None:
            return None
        fault = (self.coordinator.data.snapshot.fault or "").strip()
        return bool(fault) and fault.upper() not in {"OK", "NONE", "0"}


class Eg4ExOnlineSensor(Eg4ExEntity, BinarySensorEntity):
    """True when the inverter/collector is not reported offline."""

    _attr_translation_key = "online"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: Eg4ExCoordinator) -> None:
        super().__init__(coordinator, "online")

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None:
            return None
        status = (self.coordinator.data.snapshot.status or "").lower()
        return status not in {"offline", "1"}

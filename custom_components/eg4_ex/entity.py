"""Base entity for EG4 EX."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import Eg4ExCoordinator


class Eg4ExEntity(CoordinatorEntity[Eg4ExCoordinator]):
    """Common device info for every EG4 EX entity."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: Eg4ExCoordinator, key: str) -> None:
        super().__init__(coordinator)
        device = coordinator.device
        self._attr_unique_id = f"{device.pn}_{device.sn}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{device.pn}_{device.sn}")},
            manufacturer="EG4 Electronics",
            model="6000EX",
            name=device.alias or f"EG4 6000EX {device.sn}",
            serial_number=device.sn,
        )

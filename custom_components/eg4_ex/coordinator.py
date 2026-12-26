"""Data update coordinator for EG4 EX."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import DeviceRef, ShineMonitorAuthError, ShineMonitorClient, ShineMonitorError
from .const import CONF_ENABLE_WRITES, DEFAULT_ENABLE_WRITES, DOMAIN
from .parser import (
    InverterSnapshot,
    apply_energy,
    apply_status,
    apply_warnings,
    parse_last_data,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class ControlState:
    """One advertised inverter setting."""

    field_id: str
    name: str
    unit: str | None = None
    options: dict[str, str] = field(default_factory=dict)
    value: str | None = None


@dataclass
class Eg4ExData:
    """Coordinator payload."""

    snapshot: InverterSnapshot
    controls: dict[str, ControlState] = field(default_factory=dict)


class Eg4ExCoordinator(DataUpdateCoordinator[Eg4ExData]):
    """Poll the ShineMonitor cloud for one 6000EX."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: ShineMonitorClient,
        device: DeviceRef,
        update_interval: timedelta,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=update_interval,
            config_entry=entry,
        )
        self.client = client
        self.device = device

    async def _async_update_data(self) -> Eg4ExData:
        try:
            last = await self.client.async_last_data(self.device)
            snapshot = parse_last_data(last)
            energy = await self.client.async_energy(
                self.device, dt_util.now().date().isoformat()
            )
            apply_energy(snapshot, energy)
            if snapshot.pv_energy_today is None and self.device.energy_today is not None:
                snapshot.pv_energy_today = self.device.energy_today
            if snapshot.pv_energy_total is None and self.device.energy_total is not None:
                snapshot.pv_energy_total = self.device.energy_total
            warnings = await self.client.async_warnings(self.device)
            apply_warnings(snapshot, warnings)
            status = await self.client.async_device_status(self.device)
            apply_status(snapshot, status, self.device.status)
            controls = {}
            if self.config_entry and self.config_entry.options.get(
                CONF_ENABLE_WRITES, DEFAULT_ENABLE_WRITES
            ):
                controls = await self._async_controls()
        except ShineMonitorAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ShineMonitorError as err:
            raise UpdateFailed(str(err)) from err
        except Exception as err:  # noqa: BLE001 - coordinator boundary
            raise UpdateFailed(str(err)) from err
        return Eg4ExData(snapshot=snapshot, controls=controls)

    async def _async_controls(self) -> dict[str, ControlState]:
        fields = await self.client.async_control_fields(self.device)
        controls: dict[str, ControlState] = {}
        for item in fields:
            field_id = str(item.get("id") or "")
            if not field_id:
                continue
            options = {}
            for option in item.get("item") or []:
                if isinstance(option, dict) and option.get("key") is not None:
                    options[str(option["key"])] = str(option.get("val") or option["key"])
            value = await self.client.async_control_value(self.device, field_id)
            controls[field_id] = ControlState(
                field_id=field_id,
                name=str(item.get("name") or field_id),
                unit=item.get("unit"),
                options=options,
                value=value,
            )
        return controls

    async def async_write_control(self, field_id: str, value: str) -> None:
        """Write a setting and refresh."""
        await self.client.async_write_control(self.device, field_id, value)
        await self.async_request_refresh()

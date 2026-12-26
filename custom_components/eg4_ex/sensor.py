"""Sensors for the EG4 EX integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfApparentPower,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import Eg4ExCoordinator
from .entity import Eg4ExEntity
from .parser import InverterSnapshot


@dataclass(frozen=True, kw_only=True)
class Eg4ExSensorDescription(SensorEntityDescription):
    """Sensor description with a snapshot getter."""

    value_fn: Callable[[InverterSnapshot], float | str | None]


SENSORS: tuple[Eg4ExSensorDescription, ...] = (
    Eg4ExSensorDescription(
        key="pv1_power",
        translation_key="pv1_power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.pv1_power,
    ),
    Eg4ExSensorDescription(
        key="pv2_power",
        translation_key="pv2_power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.pv2_power,
    ),
    Eg4ExSensorDescription(
        key="pv_power",
        translation_key="pv_power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.pv_power,
    ),
    Eg4ExSensorDescription(
        key="pv1_voltage",
        translation_key="pv1_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.pv1_voltage,
    ),
    Eg4ExSensorDescription(
        key="pv2_voltage",
        translation_key="pv2_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.pv2_voltage,
    ),
    Eg4ExSensorDescription(
        key="battery_soc",
        translation_key="battery_soc",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.battery_soc,
    ),
    Eg4ExSensorDescription(
        key="battery_voltage",
        translation_key="battery_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.battery_voltage,
    ),
    Eg4ExSensorDescription(
        key="battery_current",
        translation_key="battery_current",
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.battery_current,
    ),
    Eg4ExSensorDescription(
        key="battery_power",
        translation_key="battery_power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.battery_power,
    ),
    Eg4ExSensorDescription(
        key="ac_input_voltage",
        translation_key="ac_input_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.ac_input_voltage,
    ),
    Eg4ExSensorDescription(
        key="ac_input_frequency",
        translation_key="ac_input_frequency",
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        device_class=SensorDeviceClass.FREQUENCY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.ac_input_frequency,
    ),
    Eg4ExSensorDescription(
        key="output_power",
        translation_key="output_power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.output_power,
    ),
    Eg4ExSensorDescription(
        key="output_apparent_power",
        translation_key="output_apparent_power",
        native_unit_of_measurement=UnitOfApparentPower.VOLT_AMPERE,
        device_class=SensorDeviceClass.APPARENT_POWER,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.output_apparent_power,
    ),
    Eg4ExSensorDescription(
        key="output_voltage",
        translation_key="output_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.output_voltage,
    ),
    Eg4ExSensorDescription(
        key="output_frequency",
        translation_key="output_frequency",
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        device_class=SensorDeviceClass.FREQUENCY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.output_frequency,
    ),
    Eg4ExSensorDescription(
        key="load_percent",
        translation_key="load_percent",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.load_percent,
    ),
    Eg4ExSensorDescription(
        key="pv_energy_today",
        translation_key="pv_energy_today",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.pv_energy_today,
    ),
    Eg4ExSensorDescription(
        key="pv_energy_total",
        translation_key="pv_energy_total",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.pv_energy_total,
    ),
    Eg4ExSensorDescription(
        key="status",
        translation_key="status",
        value_fn=lambda data: data.status,
    ),
    Eg4ExSensorDescription(
        key="fault",
        translation_key="fault",
        value_fn=lambda data: data.fault,
    ),
    Eg4ExSensorDescription(
        key="last_report",
        translation_key="last_report",
        value_fn=lambda data: data.timestamp,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up EG4 EX sensors."""
    coordinator: Eg4ExCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(Eg4ExSensor(coordinator, description) for description in SENSORS)


class Eg4ExSensor(Eg4ExEntity, SensorEntity):
    """A single EG4 EX sensor."""

    entity_description: Eg4ExSensorDescription

    def __init__(
        self, coordinator: Eg4ExCoordinator, description: Eg4ExSensorDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | str | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data.snapshot)

    @property
    def available(self) -> bool:
        if not super().available or self.coordinator.data is None:
            return False
        # Hide optional sensors the cloud did not report, except status/fault.
        if self.entity_description.key in {"status", "fault", "last_report"}:
            return True
        return self.native_value is not None

"""Parse ShineMonitor last-data payloads into a 6000EX snapshot."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class InverterSnapshot:
    """Normalized readings used by Home Assistant entities."""

    timestamp: str | None = None
    pv1_power: float | None = None
    pv2_power: float | None = None
    pv_power: float | None = None
    pv1_voltage: float | None = None
    pv2_voltage: float | None = None
    pv1_current: float | None = None
    battery_soc: float | None = None
    battery_voltage: float | None = None
    battery_charge_current: float | None = None
    battery_discharge_current: float | None = None
    battery_current: float | None = None
    battery_power: float | None = None
    ac_input_voltage: float | None = None
    ac_input_frequency: float | None = None
    ac_input_power: float | None = None
    output_voltage: float | None = None
    output_frequency: float | None = None
    output_power: float | None = None
    output_apparent_power: float | None = None
    load_percent: float | None = None
    pv_energy_today: float | None = None
    pv_energy_total: float | None = None
    status: str | None = None
    fault: str | None = None
    model: str | None = None
    raw_titles: dict[str, str] = field(default_factory=dict)


# Title aliases observed on ShineMonitor / DessMonitor reports for Voltronic-family units.
_TITLE_MAP: dict[str, str] = {
    "pv1 input power": "pv1_power",
    "pv1 charging power": "pv1_power",
    "pv input power": "pv1_power",
    "pv2 input power": "pv2_power",
    "pv2 charging power": "pv2_power",
    "pv1 input voltage": "pv1_voltage",
    "pv input voltage": "pv1_voltage",
    "pv2 input voltage": "pv2_voltage",
    "pv1 input current": "pv1_current",
    "battery capacity": "battery_soc",
    "battery soc": "battery_soc",
    "battery voltage": "battery_voltage",
    "battery charging current": "battery_charge_current",
    "battery charge current": "battery_charge_current",
    "battery discharging current": "battery_discharge_current",
    "battery discharge current": "battery_discharge_current",
    "grid voltage": "ac_input_voltage",
    "ac input voltage": "ac_input_voltage",
    "grid frequency": "ac_input_frequency",
    "ac input frequency": "ac_input_frequency",
    "ac output voltage": "output_voltage",
    "ac output frequency": "output_frequency",
    "ac output active power": "output_power",
    "output active power": "output_power",
    "ac output apparent power": "output_apparent_power",
    "output load percent": "load_percent",
    "load percent": "load_percent",
    "today generation": "pv_energy_today",
    "today energy": "pv_energy_today",
    "energy today": "pv_energy_today",
    "total generation": "pv_energy_total",
    "total energy": "pv_energy_total",
    "energy total": "pv_energy_total",
    "work mode": "status",
    "working mode": "status",
    "machine type": "model",
    "fault code": "fault",
    "warning code": "fault",
}

_ID_MAP: dict[str, str] = {
    "pv_output_power": "pv1_power",
    "pv_power": "pv1_power",
    "pv_voltage": "pv1_voltage",
    "pv_input_current": "pv1_current",
    "bt_battery_capacity": "battery_soc",
    "bt_battery_voltage": "battery_voltage",
    "bt_charging_current": "battery_charge_current",
    "bt_battery_charging_current": "battery_charge_current",
    "bt_discharge_current": "battery_discharge_current",
    "bt_battery_discharge_current": "battery_discharge_current",
    "gd_grid_voltage": "ac_input_voltage",
    "bt_grid_voltage": "ac_input_voltage",
    "gd_grid_frequency": "ac_input_frequency",
    "bt_grid_frequency": "ac_input_frequency",
    "bc_output_voltage": "output_voltage",
    "bt_ac_output_voltage": "output_voltage",
    "bc_output_frequency": "output_frequency",
    "bt_load_active_power_sole": "output_power",
    "load_active_power": "output_power",
    "bt_ac_output_apparent_power": "output_apparent_power",
    "bc_load_percent": "load_percent",
    "bt_output_load_percent": "load_percent",
    "sy_model": "model",
}


def parse_last_data(payload: dict[str, Any]) -> InverterSnapshot:
    """Parse either queryDeviceLastData rows or querySPDeviceLastData groups."""
    kind = payload.get("kind")
    data = payload.get("dat", payload)
    snapshot = InverterSnapshot()
    if kind == "sp" or (isinstance(data, dict) and "pars" in data):
        _parse_sp(data if isinstance(data, dict) else {}, snapshot)
    else:
        _parse_rows(data, snapshot)
    _finalize(snapshot)
    return snapshot


def apply_energy(snapshot: InverterSnapshot, energy: dict[str, Any]) -> None:
    """Fill missing daily/total PV energy from the generation endpoints."""
    if snapshot.pv_energy_today is None:
        snapshot.pv_energy_today = _energy_to_kwh(energy.get("day"))
    if snapshot.pv_energy_total is None:
        snapshot.pv_energy_total = _energy_to_kwh(energy.get("total"))


def apply_warnings(snapshot: InverterSnapshot, warnings: list[dict[str, Any]]) -> None:
    """Use the newest active warning as the fault text."""
    active = [
        item
        for item in warnings
        if item.get("status") not in {False, "false", 0, "0"}
        and not item.get("handle")
    ]
    if not active:
        if snapshot.fault is None:
            snapshot.fault = "OK"
        return
    first = active[0]
    snapshot.fault = str(first.get("desc") or first.get("title") or first.get("code") or "Fault")


def apply_status(snapshot: InverterSnapshot, status: dict[str, Any], device_status: int | None) -> None:
    """Fill inverter status from the cloud status payload when needed."""
    if snapshot.status:
        return
    code = status.get("status", device_status)
    snapshot.status = _status_label(code)


def _parse_rows(data: Any, snapshot: InverterSnapshot) -> None:
    rows = data if isinstance(data, list) else []
    for row in rows:
        if not isinstance(row, dict):
            continue
        title = str(row.get("title") or "").strip()
        value = row.get("val")
        unit = str(row.get("unit") or "")
        if not title:
            continue
        snapshot.raw_titles[title] = "" if value is None else str(value)
        lowered = title.lower()
        if lowered in {"timestamp", "时间戳"}:
            snapshot.timestamp = None if value in {None, ""} else str(value)
            continue
        if "rating" in lowered or "rated" in lowered or lowered.startswith("second "):
            continue
        key = _TITLE_MAP.get(lowered)
        if key is None:
            continue
        _assign(snapshot, key, value, unit)


def _parse_sp(data: dict[str, Any], snapshot: InverterSnapshot) -> None:
    snapshot.timestamp = None if data.get("gts") in {None, ""} else str(data.get("gts"))
    pars = data.get("pars") or {}
    if not isinstance(pars, dict):
        return
    for group in pars.values():
        if not isinstance(group, list):
            continue
        for row in group:
            if not isinstance(row, dict):
                continue
            ident = str(row.get("id") or row.get("par") or "")
            title = str(row.get("par") or ident)
            value = row.get("val")
            unit = str(row.get("unit") or "")
            snapshot.raw_titles[title] = "" if value is None else str(value)
            key = _ID_MAP.get(ident) or _TITLE_MAP.get(title.lower())
            if key:
                _assign(snapshot, key, value, unit)


def _assign(snapshot: InverterSnapshot, key: str, value: Any, unit: str) -> None:
    if value is None or value == "":
        return
    if key in {"status", "fault", "model"}:
        setattr(snapshot, key, str(value))
        return
    number = _to_float(value)
    if number is None:
        return
    if key in {"pv_energy_today", "pv_energy_total"}:
        number = _scale_energy(number, unit, key)
    setattr(snapshot, key, number)


def _finalize(snapshot: InverterSnapshot) -> None:
    powers = [value for value in (snapshot.pv1_power, snapshot.pv2_power) if value is not None]
    if powers:
        snapshot.pv_power = sum(powers)
    charge = snapshot.battery_charge_current or 0.0
    discharge = snapshot.battery_discharge_current or 0.0
    if snapshot.battery_charge_current is not None or snapshot.battery_discharge_current is not None:
        snapshot.battery_current = charge - discharge
        if snapshot.battery_voltage is not None:
            snapshot.battery_power = snapshot.battery_current * snapshot.battery_voltage
    if snapshot.ac_input_power is None and snapshot.output_power is not None:
        # 6000EX cloud reports often omit a measured AC-input wattage.
        # Leave it unset rather than inventing a grid-power estimate.
        pass


def _energy_to_kwh(block: Any) -> float | None:
    if not isinstance(block, dict):
        return None
    value = _to_float(block.get("energy"))
    if value is None:
        return None
    unit = str(block.get("unit") or "kWh")
    return _scale_energy(value, unit, "pv_energy_total")


def _scale_energy(value: float, unit: str, key: str) -> float:
    lowered = unit.lower()
    if lowered in {"wh", "w/h"}:
        return value / 1000.0
    if lowered in {"kwh", "kw/h", ""}:
        if key == "pv_energy_today" and unit == "" and value > 200:
            # Last-data "Today generation" is documented as Wh when the unit is omitted.
            return value / 1000.0
        return value
    return value


def _to_float(value: Any) -> float | None:
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def _status_label(code: Any) -> str:
    mapping = {
        0: "online",
        1: "offline",
        2: "fault",
        3: "standby",
        4: "warning",
        5: "error",
        6: "protocol_error",
    }
    try:
        return mapping.get(int(code), str(code))
    except (TypeError, ValueError):
        return "unknown"

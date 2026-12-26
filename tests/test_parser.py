"""Parser tests against sample ShineMonitor responses."""

from custom_components.eg4_ex.parser import (
    apply_energy,
    apply_warnings,
    parse_last_data,
)


def test_parse_title_rows(last_data_rows) -> None:
    snapshot = parse_last_data({"kind": "rows", "dat": last_data_rows})
    assert snapshot.timestamp == "2026-10-13 17:22:30"
    assert snapshot.pv1_power == 1420
    assert snapshot.pv2_power == 980
    assert snapshot.pv_power == 2400
    assert snapshot.pv1_voltage == 312.5
    assert snapshot.battery_soc == 86
    assert snapshot.battery_voltage == 53.4
    assert snapshot.battery_charge_current == 12
    assert snapshot.battery_discharge_current == 0
    assert snapshot.battery_current == 12
    assert snapshot.battery_power == 12 * 53.4
    assert snapshot.ac_input_voltage == 241.2
    assert snapshot.output_power == 1154
    assert snapshot.pv_energy_today == 8.45
    assert snapshot.pv_energy_total == 9984.879
    assert snapshot.status == "Battery"
    # Nameplate rows must not overwrite live output voltage.
    assert snapshot.output_voltage == 240.8


def test_parse_inverterly_sample_titles() -> None:
    snapshot = parse_last_data(
        {
            "kind": "rows",
            "dat": [
                {"title": "Timestamp", "val": "2026-10-13 17:22:30"},
                {"title": "Grid voltage", "unit": "V", "val": "233.3"},
                {"title": "PV1 Input Power", "unit": "W", "val": "19"},
                {"title": "Battery Capacity", "unit": "%", "val": "86"},
                {"title": "Battery Discharging Current", "unit": "A", "val": "21"},
                {"title": "AC output active power", "unit": "W", "val": "1154"},
                {"title": "Today generation", "unit": "Wh", "val": "22985"},
                {"title": "Total generation", "unit": "kWh", "val": "9984.879"},
                {"title": "AC Output Rating Voltage", "unit": "V", "val": "120.0"},
            ],
        }
    )
    assert snapshot.pv1_power == 19
    assert snapshot.battery_soc == 86
    assert snapshot.battery_discharge_current == 21
    assert snapshot.battery_current == -21
    assert snapshot.output_power == 1154
    assert snapshot.pv_energy_today == 22.985
    assert snapshot.pv_energy_total == 9984.879
    assert snapshot.output_voltage is None


def test_parse_sp_payload(last_data_sp) -> None:
    snapshot = parse_last_data({"kind": "sp", "dat": last_data_sp})
    assert snapshot.pv1_power == 1420
    assert snapshot.battery_soc == 86
    assert snapshot.battery_voltage == 53.4
    assert snapshot.ac_input_voltage == 241.10
    assert snapshot.output_power == 1154
    assert snapshot.load_percent == 19


def test_missing_values_stay_none() -> None:
    snapshot = parse_last_data(
        {
            "kind": "rows",
            "dat": [
                {"title": "Timestamp", "val": "2026-10-13 17:22:30"},
                {"title": "Battery capacity", "unit": "%", "val": ""},
            ],
        }
    )
    assert snapshot.battery_soc is None
    assert snapshot.pv1_power is None


def test_energy_endpoint_fills_missing_counters() -> None:
    snapshot = parse_last_data({"kind": "rows", "dat": []})
    apply_energy(
        snapshot,
        {"day": {"energy": "8.4500"}, "total": {"energy": "9984.879", "unit": "kWh"}},
    )
    assert snapshot.pv_energy_today == 8.45
    assert snapshot.pv_energy_total == 9984.879


def test_active_warning_becomes_fault() -> None:
    snapshot = parse_last_data({"kind": "rows", "dat": []})
    apply_warnings(
        snapshot,
        [
            {
                "desc": "Line fail",
                "status": True,
                "handle": False,
            }
        ],
    )
    assert snapshot.fault == "Line fail"


def test_cleared_warnings_are_ok() -> None:
    snapshot = parse_last_data({"kind": "rows", "dat": []})
    apply_warnings(
        snapshot,
        [{"desc": "Line fail", "status": False, "handle": True}],
    )
    assert snapshot.fault == "OK"

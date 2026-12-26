"""Load the integration against mocked cloud data."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.eg4_ex.const import DOMAIN
from custom_components.eg4_ex.coordinator import Eg4ExData
from custom_components.eg4_ex.parser import parse_last_data


def _entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id="W0000000000001_6000EX00000001",
        data={
            CONF_USERNAME: "owner",
            CONF_PASSWORD: "secret",
            "company_key": "bnrl_frRFjEz8Mkn",
            "pn": "W0000000000001",
            "sn": "6000EX00000001",
            "devcode": 2452,
            "devaddr": 1,
            "alias": "Barn 6000EX",
            "base_url": "https://android.shinemonitor.com/public/",
            "app_id": "com.eybond.smartclient.EG4",
            "app_version": "1.2.3.1",
            "auth_action": "authSource",
        },
    )


def _state(hass: HomeAssistant, key: str):
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"W0000000000001_6000EX00000001_{key}"
    )
    assert entity_id is not None
    return hass.states.get(entity_id)


async def test_setup_creates_energy_sensors(
    hass: HomeAssistant, enable_custom_integrations, last_data_rows
) -> None:
    """The integration loads and exposes Energy-dashboard sensors."""
    snapshot = parse_last_data({"kind": "rows", "dat": last_data_rows})
    entry = _entry()
    entry.add_to_hass(hass)

    with (
        patch(
            "custom_components.eg4_ex.coordinator.Eg4ExCoordinator._async_update_data",
            new=AsyncMock(return_value=Eg4ExData(snapshot=snapshot)),
        ),
        patch(
            "custom_components.eg4_ex.ShineMonitorClient.async_login",
            new=AsyncMock(),
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    pv = _state(hass, "pv1_power")
    soc = _state(hass, "battery_soc")
    energy = _state(hass, "pv_energy_total")
    assert float(pv.state) == 1420
    assert pv.attributes["device_class"] == "power"
    assert pv.attributes["unit_of_measurement"] == "W"
    assert float(soc.state) == 86
    assert float(energy.state) == 9984.879
    assert energy.attributes["device_class"] == "energy"
    assert energy.attributes["state_class"] == "total_increasing"

    registry = er.async_get(hass)
    assert (
        registry.async_get_entity_id(
            "select", DOMAIN, "W0000000000001_6000EX00000001_write_bse_output_source_priority"
        )
        is None
    )

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

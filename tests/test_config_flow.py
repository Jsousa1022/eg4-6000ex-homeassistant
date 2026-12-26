"""Config flow tests against mocked ShineMonitor responses."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.eg4_ex.api import (
    DeviceRef,
    SessionProfile,
    ShineMonitorAuthError,
)
from custom_components.eg4_ex.const import DOMAIN


def _profile() -> SessionProfile:
    return SessionProfile(
        base_url="https://android.shinemonitor.com/public/",
        app_id="com.eybond.smartclient.EG4",
        app_version="1.2.3.1",
        source=1,
        app_client="android",
        auth_action="authSource",
        company_key="bnrl_frRFjEz8Mkn",
    )


def _device() -> DeviceRef:
    return DeviceRef(
        pn="W0000000000001",
        sn="6000EX00000001",
        devcode=2452,
        devaddr=1,
        alias="Barn 6000EX",
    )


async def test_user_flow_creates_entry(
    hass: HomeAssistant, enable_custom_integrations
) -> None:
    """A successful login with one inverter creates a config entry."""
    client = AsyncMock()
    client.async_login = AsyncMock(return_value=_profile())
    client.async_list_devices = AsyncMock(return_value=[_device()])
    client.profile = _profile()

    with (
        patch("custom_components.eg4_ex.config_flow.ShineMonitorClient", return_value=client),
        patch("custom_components.eg4_ex.async_setup_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["type"] is FlowResultType.FORM
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "owner", CONF_PASSWORD: "secret"},
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Barn 6000EX"
    assert result["data"][CONF_USERNAME] == "owner"
    assert result["data"]["sn"] == "6000EX00000001"
    assert result["data"]["pn"] == "W0000000000001"


async def test_user_flow_invalid_auth(
    hass: HomeAssistant, enable_custom_integrations
) -> None:
    """A rejected password stays on the form."""
    client = AsyncMock()
    client.async_login = AsyncMock(
        side_effect=ShineMonitorAuthError(16, "ERR_PASSWORD_VERIF_FAIL")
    )

    with patch(
        "custom_components.eg4_ex.config_flow.ShineMonitorClient", return_value=client
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "owner", CONF_PASSWORD: "wrong"},
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"]["base"] == "invalid_auth"


async def test_user_flow_no_devices(
    hass: HomeAssistant, enable_custom_integrations
) -> None:
    """Login without an inverter is reported as an error."""
    client = AsyncMock()
    client.async_login = AsyncMock(return_value=_profile())
    client.async_list_devices = AsyncMock(return_value=[])
    client.profile = _profile()

    with patch(
        "custom_components.eg4_ex.config_flow.ShineMonitorClient", return_value=client
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "owner", CONF_PASSWORD: "secret"},
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"]["base"] == "no_devices"

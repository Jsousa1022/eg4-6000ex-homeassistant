"""Config flow for EG4 EX."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import (
    DeviceRef,
    ShineMonitorAuthError,
    ShineMonitorClient,
    ShineMonitorConnectionError,
    ShineMonitorError,
)
from .const import (
    CONF_ALIAS,
    CONF_APP_ID,
    CONF_APP_VERSION,
    CONF_AUTH_ACTION,
    CONF_BASE_URL,
    CONF_COMPANY_KEY,
    CONF_DEVADDR,
    CONF_DEVCODE,
    CONF_ENABLE_WRITES,
    CONF_PN,
    CONF_SCAN_INTERVAL,
    CONF_SN,
    DEFAULT_COMPANY_KEY,
    DEFAULT_ENABLE_WRITES,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)


class Eg4ExConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the EG4 EX config flow."""

    VERSION = 1

    def __init__(self) -> None:
        self._username = ""
        self._password = ""
        self._company_key = DEFAULT_COMPANY_KEY
        self._client: ShineMonitorClient | None = None
        self._devices: list[DeviceRef] = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Collect the EG4 EX account and discover inverters."""
        errors: dict[str, str] = {}
        if user_input is not None:
            self._username = user_input[CONF_USERNAME].strip()
            self._password = user_input[CONF_PASSWORD]
            self._company_key = (
                user_input.get(CONF_COMPANY_KEY) or DEFAULT_COMPANY_KEY
            ).strip()
            self._client = ShineMonitorClient(
                async_get_clientsession(self.hass),
                self._username,
                self._password,
                company_key=self._company_key,
            )
            try:
                await self._client.async_login()
                self._devices = await self._client.async_list_devices()
            except ShineMonitorAuthError:
                errors["base"] = "invalid_auth"
            except ShineMonitorConnectionError:
                errors["base"] = "cannot_connect"
            except ShineMonitorError:
                errors["base"] = "cannot_connect"
            else:
                if not self._devices:
                    errors["base"] = "no_devices"
                elif len(self._devices) == 1:
                    return await self._async_create_device_entry(self._devices[0])
                else:
                    return await self.async_step_device()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_USERNAME): str,
                    vol.Required(CONF_PASSWORD): str,
                    vol.Optional(CONF_COMPANY_KEY, default=DEFAULT_COMPANY_KEY): str,
                }
            ),
            errors=errors,
        )

    async def async_step_device(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick one inverter when the account has several."""
        if user_input is not None:
            chosen = next(
                (
                    device
                    for device in self._devices
                    if f"{device.pn}:{device.sn}" == user_input["device"]
                ),
                None,
            )
            if chosen is None:
                return self.async_abort(reason="no_devices")
            return await self._async_create_device_entry(chosen)

        options = [
            {
                "value": f"{device.pn}:{device.sn}",
                "label": f"{device.alias or 'EG4 6000EX'} ({device.sn})",
            }
            for device in self._devices
        ]
        return self.async_show_form(
            step_id="device",
            data_schema=vol.Schema(
                {
                    vol.Required("device"): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.DROPDOWN
                        )
                    )
                }
            ),
        )

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> ConfigFlowResult:
        """Start reauthentication."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new password."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            client = ShineMonitorClient(
                async_get_clientsession(self.hass),
                entry.data[CONF_USERNAME],
                user_input[CONF_PASSWORD],
                company_key=entry.data.get(CONF_COMPANY_KEY, DEFAULT_COMPANY_KEY),
            )
            try:
                await client.async_login()
            except ShineMonitorAuthError:
                errors["base"] = "invalid_auth"
            except ShineMonitorConnectionError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: user_input[CONF_PASSWORD]}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): str}),
            errors=errors,
        )

    async def _async_create_device_entry(self, device: DeviceRef) -> ConfigFlowResult:
        await self.async_set_unique_id(f"{device.pn}_{device.sn}")
        self._abort_if_unique_id_configured()
        assert self._client is not None and self._client.profile is not None
        profile = self._client.profile
        title = device.alias or f"EG4 6000EX {device.sn}"
        return self.async_create_entry(
            title=title,
            data={
                CONF_USERNAME: self._username,
                CONF_PASSWORD: self._password,
                CONF_COMPANY_KEY: self._company_key,
                CONF_PN: device.pn,
                CONF_SN: device.sn,
                CONF_DEVCODE: device.devcode,
                CONF_DEVADDR: device.devaddr,
                CONF_ALIAS: device.alias,
                CONF_BASE_URL: profile.base_url,
                CONF_APP_ID: profile.app_id,
                CONF_APP_VERSION: profile.app_version,
                CONF_AUTH_ACTION: profile.auth_action,
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry) -> OptionsFlow:
        return Eg4ExOptionsFlow()


class Eg4ExOptionsFlow(OptionsFlow):
    """Polling interval and write enable."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        options = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_SCAN_INTERVAL,
                            max=MAX_SCAN_INTERVAL,
                            step=30,
                            mode=NumberSelectorMode.BOX,
                            unit_of_measurement="s",
                        )
                    ),
                    vol.Required(
                        CONF_ENABLE_WRITES,
                        default=options.get(CONF_ENABLE_WRITES, DEFAULT_ENABLE_WRITES),
                    ): BooleanSelector(),
                }
            ),
        )

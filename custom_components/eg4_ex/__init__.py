"""EG4 EX Home Assistant integration."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import DeviceRef, SessionProfile, ShineMonitorClient
from .const import (
    CONF_APP_ID,
    CONF_APP_VERSION,
    CONF_AUTH_ACTION,
    CONF_BASE_URL,
    CONF_COMPANY_KEY,
    CONF_DEVADDR,
    CONF_DEVCODE,
    CONF_PN,
    CONF_SCAN_INTERVAL,
    CONF_SN,
    DEFAULT_COMPANY_KEY,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .coordinator import Eg4ExCoordinator

PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SELECT,
    Platform.NUMBER,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up EG4 EX from a config entry."""
    session = async_get_clientsession(hass)
    profile = None
    if entry.data.get(CONF_BASE_URL) and entry.data.get(CONF_APP_ID):
        profile = SessionProfile(
            base_url=entry.data[CONF_BASE_URL],
            app_id=entry.data[CONF_APP_ID],
            app_version=entry.data.get(CONF_APP_VERSION, "1.2.3.1"),
            source=1,
            app_client="android",
            auth_action=entry.data.get(CONF_AUTH_ACTION, "authSource"),
            company_key=entry.data.get(CONF_COMPANY_KEY, DEFAULT_COMPANY_KEY),
        )
    client = ShineMonitorClient(
        session,
        entry.data[CONF_USERNAME],
        entry.data[CONF_PASSWORD],
        company_key=entry.data.get(CONF_COMPANY_KEY, DEFAULT_COMPANY_KEY),
        profile=profile,
    )
    device = DeviceRef(
        pn=entry.data[CONF_PN],
        sn=entry.data[CONF_SN],
        devcode=int(entry.data[CONF_DEVCODE]),
        devaddr=int(entry.data[CONF_DEVADDR]),
        alias=entry.data.get("alias"),
    )
    interval = int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
    coordinator = Eg4ExCoordinator(
        hass, entry, client, device, timedelta(seconds=interval)
    )
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unloaded


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)

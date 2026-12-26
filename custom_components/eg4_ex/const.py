"""Constants for the EG4 EX integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "eg4_ex"

CONF_COMPANY_KEY = "company_key"
CONF_PN = "pn"
CONF_SN = "sn"
CONF_DEVCODE = "devcode"
CONF_DEVADDR = "devaddr"
CONF_ALIAS = "alias"
CONF_BASE_URL = "base_url"
CONF_APP_ID = "app_id"
CONF_APP_VERSION = "app_version"
CONF_AUTH_ACTION = "auth_action"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_ENABLE_WRITES = "enable_writes"

DEFAULT_COMPANY_KEY = "bnrl_frRFjEz8Mkn"
DEFAULT_SCAN_INTERVAL = 120
MIN_SCAN_INTERVAL = 60
MAX_SCAN_INTERVAL = 600
DEFAULT_ENABLE_WRITES = False

UPDATE_TIMEOUT = 45
DEFAULT_UPDATE_INTERVAL = timedelta(seconds=DEFAULT_SCAN_INTERVAL)

# Shared Eybond app key used by EG4 EX, SmartClient, SolarPower and WatchPower.
# It identifies the phone app, not a user account.
APP_PROFILES: tuple[dict[str, str | int], ...] = (
    {
        "name": "eg4_ex",
        "base_url": "https://android.shinemonitor.com/public/",
        "app_id": "com.eybond.smartclient.EG4",
        "app_version": "1.2.3.1",
        "source": 1,
        "app_client": "android",
    },
    {
        "name": "eg4_ex_ios",
        "base_url": "https://ios.shinemonitor.com/public/",
        "app_id": "com.eybond.smartclient.EG4",
        "app_version": "1.2.3.1",
        "source": 1,
        "app_client": "android",
    },
    {
        "name": "eg4_ex_api",
        "base_url": "https://api.shinemonitor.com/public/",
        "app_id": "com.eybond.smartclient.EG4",
        "app_version": "1.2.3.1",
        "source": 1,
        "app_client": "android",
    },
    {
        "name": "solarpower",
        "base_url": "https://android.shinemonitor.com/public/",
        "app_id": "com.voltronicpower.solarpower",
        "app_version": "1.0.6.3",
        "source": 1,
        "app_client": "android",
    },
    {
        "name": "smartclient",
        "base_url": "https://android.shinemonitor.com/public/",
        "app_id": "com.eybond.SmartClient",
        "app_version": "1.0.6.3",
        "source": 1,
        "app_client": "android",
    },
    {
        "name": "watchpower",
        "base_url": "https://web.dessmonitor.com/public/",
        "app_id": "wifiapp.volfw.watchpower",
        "app_version": "1.0.6.3",
        "source": 1,
        "app_client": "android",
    },
)

AUTH_ACTIONS = ("authSource", "auth")

# Documented ShineMonitor control ids seen on 6 kW Voltronic-family off-grid units.
# Writes are only offered when the inverter itself lists the same id.
SAFE_SELECT_CONTROLS = {
    "bse_output_source_priority": "Write: output source priority",
    "bat_charging_source": "Write: charger source priority",
}
SAFE_NUMBER_CONTROLS = {
    "bat_max_charging_current": {
        "name": "Write: max charging current",
        "unit": "A",
        "min": 10,
        "max": 120,
        "step": 10,
    },
    "bat_ac_charging_current": {
        "name": "Write: max AC charging current",
        "unit": "A",
        "min": 10,
        "max": 120,
        "step": 10,
    },
}

PLATFORMS = ["sensor", "binary_sensor", "select", "number"]

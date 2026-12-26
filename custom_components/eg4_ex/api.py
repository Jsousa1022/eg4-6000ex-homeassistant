"""Async ShineMonitor / EG4 EX cloud client.

Protocol knowledge is drawn from the public ShineMonitor API docs and from
community clients (shinemonitor-api, Inverterly, ha-dessmonitor). This module
is an independent implementation for Home Assistant.
"""

from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

from aiohttp import ClientError, ClientSession, ClientTimeout

from .const import (
    APP_PROFILES,
    AUTH_ACTIONS,
    DEFAULT_COMPANY_KEY,
    UPDATE_TIMEOUT,
)

_LOGGER = logging.getLogger(__name__)

AUTH_ERRORS = {4, 10, 0x0004, 0x000A, 0x0010, 0x0105, 0x010E}
USER_MISSING = {0x0105, 261}


class ShineMonitorError(Exception):
    """Raised when the cloud returns a non-zero error."""

    def __init__(self, err: int, desc: str, payload: dict[str, Any] | None = None) -> None:
        super().__init__(f"{desc} ({err})")
        self.err = err
        self.desc = desc
        self.payload = payload or {}


class ShineMonitorAuthError(ShineMonitorError):
    """Raised when login or the session token is rejected."""


class ShineMonitorConnectionError(Exception):
    """Raised when the cloud cannot be reached."""


@dataclass(frozen=True)
class DeviceRef:
    """Address of one inverter behind a Wi-Fi collector."""

    pn: str
    sn: str
    devcode: int
    devaddr: int
    alias: str | None = None
    status: int | None = None
    energy_today: float | None = None
    energy_total: float | None = None


@dataclass
class SessionProfile:
    """The host and app identity that successfully signed in."""

    base_url: str
    app_id: str
    app_version: str
    source: int
    app_client: str
    auth_action: str
    company_key: str


def sha1_hex(value: str) -> str:
    """Return the lowercase SHA-1 hex digest required by ShineMonitor."""
    return hashlib.sha1(value.encode("utf-8")).hexdigest()


def encode_username_for_sign(username: str) -> str:
    """Encode spaces the way live WatchPower/ShineMonitor logins expect."""
    return username.replace(" ", "%20")


def login_sign(
    salt: str,
    password: str,
    action: str,
    username: str,
    company_key: str,
    suffix: str = "",
) -> str:
    """Build the login signature: SHA-1(salt + SHA-1(password) + action string)."""
    usr = encode_username_for_sign(username)
    base_action = f"&action={action}&usr={usr}&company-key={company_key}{suffix}"
    return sha1_hex(salt + sha1_hex(password) + base_action)


def request_sign(salt: str, secret: str, token: str, action_query: str) -> str:
    """Build a signed business-request signature."""
    return sha1_hex(salt + secret + token + action_query)


class ShineMonitorClient:
    """Minimal async client for the EG4 EX / ShineMonitor cloud."""

    def __init__(
        self,
        session: ClientSession,
        username: str,
        password: str,
        *,
        company_key: str = DEFAULT_COMPANY_KEY,
        profile: SessionProfile | None = None,
    ) -> None:
        self._session = session
        self._username = username
        self._password = password
        self._company_key = company_key or DEFAULT_COMPANY_KEY
        self.profile = profile
        self._token: str | None = None
        self._secret: str | None = None
        self._expire_at = 0.0

    @property
    def authenticated(self) -> bool:
        return bool(self._token and self._secret and time.time() < self._expire_at)

    async def async_login(self) -> SessionProfile:
        """Sign in, trying EG4 EX first and sibling Eybond app identities after."""
        last_error: Exception | None = None
        password_failed = False

        profiles = list(APP_PROFILES)
        if self.profile is not None:
            profiles = [
                {
                    "name": "saved",
                    "base_url": self.profile.base_url,
                    "app_id": self.profile.app_id,
                    "app_version": self.profile.app_version,
                    "source": self.profile.source,
                    "app_client": self.profile.app_client,
                }
            ]
            auth_actions = (self.profile.auth_action,)
        else:
            auth_actions = AUTH_ACTIONS

        for profile in profiles:
            for action in auth_actions:
                try:
                    await self._login_with(profile, action)
                    assert self.profile is not None
                    return self.profile
                except ShineMonitorAuthError as err:
                    last_error = err
                    if err.err in {0x0010, 16} or "PASSWORD" in err.desc.upper():
                        password_failed = True
                        break
                    if err.err not in USER_MISSING and "NOT_FOUND_USR" not in err.desc:
                        # Keep trying other profiles for identity mismatches.
                        continue
                except ShineMonitorConnectionError as err:
                    last_error = err
                    continue
            if password_failed:
                break

        if password_failed and isinstance(last_error, ShineMonitorAuthError):
            raise last_error
        if last_error:
            raise last_error
        raise ShineMonitorAuthError(-1, "ERR_NOT_FOUND_USR")

    async def _login_with(self, profile: dict[str, str | int], action: str) -> None:
        salt = str(int(time.time() * 1000))
        company_key = self._company_key
        usr_sign = encode_username_for_sign(self._username)
        usr_url = quote(self._username, safe="")
        suffix = (
            f"&source={profile['source']}"
            f"&_app_client_={profile['app_client']}"
            f"&_app_id_={profile['app_id']}"
            f"&_app_version_={profile['app_version']}"
            "&lang=en_US"
        )
        base_action = f"&action={action}&usr={usr_sign}&company-key={company_key}{suffix}"
        sign = sha1_hex(salt + sha1_hex(self._password) + base_action)
        url = (
            f"{profile['base_url']}?sign={sign}&salt={salt}"
            f"&action={action}&usr={usr_url}&company-key={company_key}{suffix}"
        )
        payload = await self._request_json(url)
        self._raise_for_error(payload, auth=True)
        data = payload.get("dat") or {}
        token = data.get("token")
        secret = data.get("secret")
        if not token or not secret:
            raise ShineMonitorAuthError(-1, "ERR_NO_AUTH", payload)
        expire = int(data.get("expire") or 604800)
        self._token = str(token)
        self._secret = str(secret)
        self._expire_at = time.time() + max(expire - 60, 60)
        self.profile = SessionProfile(
            base_url=str(profile["base_url"]),
            app_id=str(profile["app_id"]),
            app_version=str(profile["app_version"]),
            source=int(profile["source"]),
            app_client=str(profile["app_client"]),
            auth_action=action,
            company_key=company_key,
        )
        _LOGGER.debug("Signed in to ShineMonitor using %s / %s", profile["app_id"], action)

    async def async_list_devices(self) -> list[DeviceRef]:
        """Return every inverter visible to the signed-in account."""
        await self._ensure_session()
        devices: list[DeviceRef] = []
        try:
            payload = await self._authed("webQueryDeviceEs")
            devices = _parse_device_list(payload.get("dat"))
        except ShineMonitorError as err:
            if err.err not in {0x0102, 258, 12}:
                raise
        if devices:
            return devices
        payload = await self._authed("queryDevices", {"page": 0, "pagesize": 50, "i18n": "en_US"})
        return _parse_device_list(payload.get("dat"))

    async def async_last_data(self, device: DeviceRef) -> dict[str, Any]:
        """Fetch the latest inverter report, preferring the title/value list."""
        params = _device_params(device)
        params["i18n"] = "en_US"
        try:
            payload = await self._authed("queryDeviceLastData", params)
            data = payload.get("dat")
            if data:
                return {"kind": "rows", "dat": data}
        except ShineMonitorError as err:
            if err.err not in {3, 12, 0x000C, 0x0300}:
                raise
        payload = await self._authed("querySPDeviceLastData", params)
        return {"kind": "sp", "dat": payload.get("dat") or {}}

    async def async_energy(self, device: DeviceRef, day: str) -> dict[str, Any]:
        """Fetch daily and lifetime generation when the cloud stores it."""
        params = _device_params(device)
        result: dict[str, Any] = {}
        try:
            daily = await self._authed("queryDeviceEnergyDay", {**params, "date": day})
            result["day"] = daily.get("dat") or {}
        except ShineMonitorError as err:
            if err.err not in {12, 0x000C}:
                _LOGGER.debug("Daily energy unavailable: %s", err)
        try:
            total = await self._authed("queryDeviceEnergyTotal", params)
            result["total"] = total.get("dat") or {}
        except ShineMonitorError as err:
            if err.err not in {12, 0x000C}:
                _LOGGER.debug("Total energy unavailable: %s", err)
        return result

    async def async_warnings(self, device: DeviceRef) -> list[dict[str, Any]]:
        """Return recent warnings for the inverter."""
        params = {
            **_device_params(device),
            "i18n": "en_US",
            "page": 0,
            "pagesize": 20,
        }
        try:
            payload = await self._authed("queryDeviceWarning", params)
        except ShineMonitorError as err:
            if err.err in {12, 0x000C, 0x0108, 264}:
                return []
            raise
        data = payload.get("dat") or {}
        warnings = data.get("warning") or []
        return [item for item in warnings if isinstance(item, dict)]

    async def async_device_status(self, device: DeviceRef) -> dict[str, Any]:
        """Return the collector/device status payload."""
        try:
            payload = await self._authed("queryDeviceStatus", _device_params(device))
        except ShineMonitorError:
            return {}
        data = payload.get("dat") or {}
        return data if isinstance(data, dict) else {}

    async def async_control_fields(self, device: DeviceRef) -> list[dict[str, Any]]:
        """List settings the inverter advertises."""
        params = {**_device_params(device), "i18n": "en_US", "source": 1}
        try:
            payload = await self._authed("queryDeviceCtrlField", params)
        except ShineMonitorError as err:
            if err.err in {1, 12, 0x000C, 0x0009}:
                return []
            raise
        data = payload.get("dat") or {}
        fields = data.get("field") or []
        return [item for item in fields if isinstance(item, dict)]

    async def async_control_value(self, device: DeviceRef, field_id: str) -> str | None:
        """Read the current value of one setting."""
        params = {**_device_params(device), "id": field_id, "i18n": "en_US"}
        try:
            payload = await self._authed("queryDeviceCtrlValue", params)
        except ShineMonitorError:
            return None
        data = payload.get("dat") or {}
        if isinstance(data, dict) and data.get("val") is not None:
            return str(data["val"])
        return None

    async def async_write_control(self, device: DeviceRef, field_id: str, value: str) -> None:
        """Write one documented setting. This changes inverter configuration."""
        params = {**_device_params(device), "id": field_id, "val": value}
        payload = await self._authed("ctrlDevice", params)
        data = payload.get("dat") or {}
        if isinstance(data, dict) and data.get("status") == 1:
            raise ShineMonitorError(-1, "ERR_WRITE_FAILED", payload)

    async def _ensure_session(self) -> None:
        if not self.authenticated:
            await self.async_login()

    async def _authed(self, action: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        await self._ensure_session()
        assert self.profile is not None
        assert self._token and self._secret
        query = f"&action={action}"
        if params:
            for key, value in params.items():
                query += f"&{key}={quote(str(value), safe='')}"
        salt = str(int(time.time() * 1000))
        sign = request_sign(salt, self._secret, self._token, query)
        url = f"{self.profile.base_url}?sign={sign}&salt={salt}&token={self._token}{query}"
        try:
            payload = await self._request_json(url)
            self._raise_for_error(payload)
            return payload
        except ShineMonitorAuthError:
            self._token = None
            self._secret = None
            await self.async_login()
            assert self._token and self._secret and self.profile is not None
            salt = str(int(time.time() * 1000))
            sign = request_sign(salt, self._secret, self._token, query)
            url = f"{self.profile.base_url}?sign={sign}&salt={salt}&token={self._token}{query}"
            payload = await self._request_json(url)
            self._raise_for_error(payload)
            return payload

    async def _request_json(self, url: str) -> dict[str, Any]:
        try:
            timeout = ClientTimeout(total=UPDATE_TIMEOUT)
            async with self._session.get(url, timeout=timeout) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)
        except (ClientError, TimeoutError, ValueError) as err:
            raise ShineMonitorConnectionError(str(err)) from err
        if not isinstance(payload, dict):
            raise ShineMonitorConnectionError("Cloud returned a non-JSON payload")
        return payload

    def _raise_for_error(self, payload: dict[str, Any], auth: bool = False) -> None:
        err = payload.get("err", -1)
        try:
            err_int = int(err)
        except (TypeError, ValueError):
            err_int = -1
        if err_int == 0:
            return
        desc = str(payload.get("desc") or "ERR_UNKNOWN")
        if auth or err_int in AUTH_ERRORS or "AUTH" in desc or "PASSWORD" in desc:
            raise ShineMonitorAuthError(err_int, desc, payload)
        raise ShineMonitorError(err_int, desc, payload)


def _device_params(device: DeviceRef) -> dict[str, Any]:
    return {
        "pn": device.pn,
        "devcode": device.devcode,
        "devaddr": device.devaddr,
        "sn": device.sn,
    }


def _parse_device_list(data: Any) -> list[DeviceRef]:
    if not isinstance(data, dict):
        return []
    rows = data.get("device") or data.get("devices") or []
    devices: list[DeviceRef] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        pn = str(row.get("pn") or "")
        sn = str(row.get("sn") or "")
        if not pn or not sn:
            continue
        devices.append(
            DeviceRef(
                pn=pn,
                sn=sn,
                devcode=int(row.get("devcode") or 0),
                devaddr=int(row.get("devaddr") or 1),
                alias=row.get("devalias") or row.get("alias"),
                status=_maybe_int(row.get("status")),
                energy_today=_maybe_float(row.get("energyToday") or row.get("energy_today")),
                energy_total=_maybe_float(row.get("energyTotal") or row.get("energy_total")),
            )
        )
    return devices


def _maybe_int(value: Any) -> int | None:
    try:
        return None if value is None or value == "" else int(value)
    except (TypeError, ValueError):
        return None


def _maybe_float(value: Any) -> float | None:
    try:
        return None if value is None or value == "" else float(value)
    except (TypeError, ValueError):
        return None

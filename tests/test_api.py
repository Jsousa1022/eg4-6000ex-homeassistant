"""ShineMonitor client tests against sample cloud responses."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import pytest

from custom_components.eg4_ex.api import (
    DeviceRef,
    ShineMonitorAuthError,
    ShineMonitorClient,
    _parse_device_list,
)


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def raise_for_status(self) -> None:
        return None

    async def json(self, content_type=None):
        return self._payload


class _FakeSession:
    def __init__(self, handler):
        self._handler = handler
        self.urls: list[str] = []

    def get(self, url, timeout=None):
        self.urls.append(url)
        return _FakeResponse(self._handler(url))


def _action(url: str) -> str:
    return parse_qs(urlparse(url).query).get("action", [""])[0]


@pytest.mark.asyncio
async def test_login_and_list_devices(devices_payload, last_data_rows) -> None:
    def handler(url: str):
        action = _action(url)
        if action == "authSource":
            return {
                "err": 0,
                "desc": "ERR_NONE",
                "dat": {"token": "tok", "secret": "sec", "expire": 604800},
            }
        if action == "webQueryDeviceEs":
            return {"err": 0, "desc": "ERR_NONE", "dat": devices_payload}
        if action == "queryDeviceLastData":
            return {"err": 0, "desc": "ERR_NONE", "dat": last_data_rows}
        raise AssertionError(f"unexpected action {action}")

    session = _FakeSession(handler)
    client = ShineMonitorClient(session, "owner", "secret")
    profile = await client.async_login()
    assert profile.app_id == "com.eybond.smartclient.EG4"
    devices = await client.async_list_devices()
    assert len(devices) == 1
    assert devices[0].sn == "6000EX00000001"
    last = await client.async_last_data(devices[0])
    assert last["kind"] == "rows"
    assert last["dat"][0]["title"] == "Timestamp"


@pytest.mark.asyncio
async def test_login_rejects_bad_password() -> None:
    def handler(url: str):
        return {"err": 16, "desc": "ERR_PASSWORD_VERIF_FAIL"}

    client = ShineMonitorClient(_FakeSession(handler), "owner", "wrong")
    with pytest.raises(ShineMonitorAuthError) as err:
        await client.async_login()
    assert err.value.err == 16


@pytest.mark.asyncio
async def test_last_data_falls_back_to_sp(last_data_sp) -> None:
    def handler(url: str):
        action = _action(url)
        if action == "authSource":
            return {
                "err": 0,
                "dat": {"token": "tok", "secret": "sec", "expire": 604800},
            }
        if action == "queryDeviceLastData":
            return {"err": 12, "desc": "ERR_NO_RECORD"}
        if action == "querySPDeviceLastData":
            return {"err": 0, "dat": last_data_sp}
        raise AssertionError(action)

    client = ShineMonitorClient(_FakeSession(handler), "owner", "secret")
    await client.async_login()
    device = DeviceRef(
        pn="W0000000000001", sn="6000EX00000001", devcode=2452, devaddr=1
    )
    last = await client.async_last_data(device)
    assert last["kind"] == "sp"
    assert last["dat"]["pars"]["bt_"][0]["val"] == "86.00"


def test_parse_device_list(devices_payload) -> None:
    devices = _parse_device_list(devices_payload)
    assert devices[0].pn == "W0000000000001"
    assert devices[0].devcode == 2452
    assert devices[0].energy_today == 8.45

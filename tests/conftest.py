"""Shared fixtures for EG4 EX tests."""

from __future__ import annotations

import json
from pathlib import Path

import habluetooth.util as habluetooth_util
import pytest

# pytest-homeassistant 2026.12.3 still patches recover_adapter, which
# habluetooth 10 renamed. Provide the old name so the test plugin can load.
if not hasattr(habluetooth_util, "recover_adapter"):
    habluetooth_util.recover_adapter = habluetooth_util.async_reset_adapter

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture
def last_data_rows():
    return load_fixture("last_data_rows.json")


@pytest.fixture
def last_data_sp():
    return load_fixture("last_data_sp.json")


@pytest.fixture
def devices_payload():
    return load_fixture("devices.json")


@pytest.fixture
def ctrl_fields():
    return load_fixture("ctrl_fields.json")

"""Tests for zooz_dimmer_sync config_flow."""
import sys
import os
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import tests.ha_stubs  # noqa: F401  — must come before integration imports

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from custom_components.zooz_dimmer_sync.const import (
    CONF_BULB_ENTITIES,
    CONF_DIMMER_ENTITY,
    CONF_RAMP_TIME,
    DOMAIN,
)


# ── helpers ──────────────────────────────────────────────────────────────────

def _make_flow():
    """Return a ZoozDimmerSyncConfigFlow with the HA machinery stubbed out."""
    from custom_components.zooz_dimmer_sync.config_flow import ZoozDimmerSyncConfigFlow

    flow = ZoozDimmerSyncConfigFlow.__new__(ZoozDimmerSyncConfigFlow)
    flow.async_set_unique_id = AsyncMock()
    flow._abort_if_unique_id_configured = MagicMock()
    flow.async_create_entry = MagicMock(
        side_effect=lambda title, data: {"type": "create_entry", "title": title, "data": data}
    )
    flow.async_show_form = MagicMock(
        side_effect=lambda **kwargs: {"type": "form", **kwargs}
    )
    return flow


VALID_INPUT = {
    CONF_DIMMER_ENTITY: "light.dimmer",
    CONF_BULB_ENTITIES: ["light.bulb1", "light.bulb2"],
    CONF_RAMP_TIME: 1.0,
}


# ── tests ────────────────────────────────────────────────────────────────────

class TestAsyncStepUserNoInput:
    def test_shows_form_when_no_input(self):
        flow = _make_flow()
        result = asyncio.get_event_loop().run_until_complete(
            flow.async_step_user(None)
        )
        assert result["type"] == "form"
        assert result["step_id"] == "user"
        assert result["errors"] == {}


class TestAsyncStepUserValidInput:
    def test_creates_entry_on_valid_input(self):
        flow = _make_flow()
        result = asyncio.get_event_loop().run_until_complete(
            flow.async_step_user(VALID_INPUT)
        )
        assert result["type"] == "create_entry"

    def test_entry_title_contains_dimmer_entity(self):
        flow = _make_flow()
        result = asyncio.get_event_loop().run_until_complete(
            flow.async_step_user(VALID_INPUT)
        )
        assert "light.dimmer" in result["title"]

    def test_entry_data_preserved(self):
        flow = _make_flow()
        result = asyncio.get_event_loop().run_until_complete(
            flow.async_step_user(VALID_INPUT)
        )
        assert result["data"] == VALID_INPUT

    def test_sets_unique_id_to_dimmer_entity(self):
        flow = _make_flow()
        asyncio.get_event_loop().run_until_complete(
            flow.async_step_user(VALID_INPUT)
        )
        flow.async_set_unique_id.assert_awaited_once_with("light.dimmer")

    def test_checks_for_duplicate(self):
        flow = _make_flow()
        asyncio.get_event_loop().run_until_complete(
            flow.async_step_user(VALID_INPUT)
        )
        flow._abort_if_unique_id_configured.assert_called_once()


class TestAsyncStepUserInvalidInput:
    def test_error_when_dimmer_in_bulb_list(self):
        flow = _make_flow()
        bad_input = {
            CONF_DIMMER_ENTITY: "light.dimmer",
            CONF_BULB_ENTITIES: ["light.dimmer", "light.bulb1"],
        }
        result = asyncio.get_event_loop().run_until_complete(
            flow.async_step_user(bad_input)
        )
        assert result["type"] == "form"
        assert result["errors"].get("base") == "invalid_entities"

    def test_form_reshown_on_error(self):
        flow = _make_flow()
        bad_input = {
            CONF_DIMMER_ENTITY: "light.x",
            CONF_BULB_ENTITIES: ["light.x"],
        }
        result = asyncio.get_event_loop().run_until_complete(
            flow.async_step_user(bad_input)
        )
        assert result["type"] == "form"
        flow.async_create_entry.assert_not_called()

    def test_no_unique_id_set_on_error(self):
        flow = _make_flow()
        bad_input = {
            CONF_DIMMER_ENTITY: "light.x",
            CONF_BULB_ENTITIES: ["light.x"],
        }
        asyncio.get_event_loop().run_until_complete(
            flow.async_step_user(bad_input)
        )
        flow.async_set_unique_id.assert_not_awaited()


class TestDomainConstant:
    def test_domain_value(self):
        assert DOMAIN == "zooz_dimmer_sync"

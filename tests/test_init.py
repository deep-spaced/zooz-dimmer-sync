"""Tests for zooz_dimmer_sync.__init__ (core sync logic)."""
import sys
import os
import asyncio
from unittest.mock import AsyncMock, MagicMock, call, patch

# Install HA stubs before importing any integration code
import tests.ha_stubs  # noqa: F401

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from custom_components.zooz_dimmer_sync.const import (
    CONF_BULB_ENTITIES,
    CONF_DIMMER_ENTITY,
    CONF_RAMP_TIME,
)
from tests.ha_stubs import Event, State, STATE_ON, STATE_OFF


# ── helpers ──────────────────────────────────────────────────────────────────

def _make_hass():
    """Return a minimal hass mock."""
    hass = MagicMock()
    hass.services.async_call = AsyncMock()
    hass.async_create_task = MagicMock(side_effect=lambda coro: asyncio.ensure_future(coro))
    return hass


def _make_entry(dimmer="light.dimmer", bulbs=None, ramp_time=1.0):
    bulbs = bulbs or ["light.bulb1", "light.bulb2"]
    entry = MagicMock()
    entry.data = {CONF_DIMMER_ENTITY: dimmer, CONF_BULB_ENTITIES: bulbs, CONF_RAMP_TIME: ramp_time}
    entry.async_on_unload = MagicMock()
    return entry


def _make_event(state, attributes=None):
    return Event({"new_state": State(state, attributes)})


# ── tests ────────────────────────────────────────────────────────────────────

class TestAsyncSetupEntry:
    def test_returns_true(self):
        from custom_components.zooz_dimmer_sync import async_setup_entry
        hass = _make_hass()
        entry = _make_entry()
        result = asyncio.get_event_loop().run_until_complete(
            async_setup_entry(hass, entry)
        )
        assert result is True

    def test_registers_unsub_on_unload(self):
        from custom_components.zooz_dimmer_sync import async_setup_entry
        hass = _make_hass()
        entry = _make_entry()
        asyncio.get_event_loop().run_until_complete(async_setup_entry(hass, entry))
        entry.async_on_unload.assert_called_once()


class TestHandleDimmerStateChange:
    """Tests for the inner _handle_dimmer_state_change callback."""

    def _setup(self, dimmer="light.dimmer", bulbs=None, ramp_time=1.0):
        """Set up integration and capture the registered callback."""
        from custom_components.zooz_dimmer_sync import async_setup_entry

        bulbs = bulbs or ["light.bulb1", "light.bulb2"]
        hass = _make_hass()
        entry = _make_entry(dimmer, bulbs, ramp_time=ramp_time)

        captured = {}

        def fake_track(h, entity_ids, action):
            captured["action"] = action
            return MagicMock()

        with patch(
            "custom_components.zooz_dimmer_sync.async_track_state_change_event",
            side_effect=fake_track,
        ):
            asyncio.get_event_loop().run_until_complete(async_setup_entry(hass, entry))

        return hass, bulbs, captured["action"]

    # -- turn off ─────────────────────────────────────────────────────────────

    def test_dimmer_off_calls_turn_off(self):
        hass, bulbs, handler = self._setup()
        handler(_make_event(STATE_OFF))
        asyncio.get_event_loop().run_until_complete(asyncio.sleep(0))  # drain tasks
        hass.services.async_call.assert_awaited_once_with(
            "light", "turn_off", {"entity_id": bulbs}, blocking=False
        )

    def test_dimmer_off_does_not_call_turn_on(self):
        hass, _, handler = self._setup()
        handler(_make_event(STATE_OFF))
        asyncio.get_event_loop().run_until_complete(asyncio.sleep(0))
        calls = [c for c in hass.services.async_call.await_args_list if c.args[1] == "turn_on"]
        assert calls == []

    # -- turn on with brightness ───────────────────────────────────────────────

    def test_dimmer_on_with_brightness(self):
        hass, bulbs, handler = self._setup()
        handler(_make_event(STATE_ON, {"brightness": 128}))
        asyncio.get_event_loop().run_until_complete(asyncio.sleep(0))
        hass.services.async_call.assert_awaited_once_with(
            "light", "turn_on", {"entity_id": bulbs, "brightness": 128, "transition": 1.0}, blocking=False
        )

    def test_dimmer_on_without_brightness(self):
        hass, bulbs, handler = self._setup()
        handler(_make_event(STATE_ON))
        asyncio.get_event_loop().run_until_complete(asyncio.sleep(0))
        hass.services.async_call.assert_awaited_once_with(
            "light", "turn_on", {"entity_id": bulbs, "transition": 1.0}, blocking=False
        )

    def test_no_transition_when_ramp_time_zero(self):
        hass, bulbs, handler = self._setup(ramp_time=0.0)
        handler(_make_event(STATE_ON, {"brightness": 128}))
        asyncio.get_event_loop().run_until_complete(asyncio.sleep(0))
        service_data = hass.services.async_call.await_args.args[2]
        assert "transition" not in service_data

    def test_transition_uses_configured_ramp_time(self):
        hass, bulbs, handler = self._setup(ramp_time=2.5)
        handler(_make_event(STATE_ON, {"brightness": 200}))
        asyncio.get_event_loop().run_until_complete(asyncio.sleep(0))
        service_data = hass.services.async_call.await_args.args[2]
        assert service_data["transition"] == 2.5

    def test_brightness_coerced_to_int(self):
        hass, bulbs, handler = self._setup()
        handler(_make_event(STATE_ON, {"brightness": 200.7}))
        asyncio.get_event_loop().run_until_complete(asyncio.sleep(0))
        _, kwargs_call = hass.services.async_call.await_args
        service_data = hass.services.async_call.await_args.args[2]
        assert isinstance(service_data["brightness"], int)
        assert service_data["brightness"] == 200

    # -- ignored states ────────────────────────────────────────────────────────

    def test_none_new_state_is_noop(self):
        hass, _, handler = self._setup()
        handler(Event({"new_state": None}))
        asyncio.get_event_loop().run_until_complete(asyncio.sleep(0))
        hass.services.async_call.assert_not_awaited()

    def test_unavailable_state_is_noop(self):
        hass, _, handler = self._setup()
        handler(_make_event("unavailable"))
        asyncio.get_event_loop().run_until_complete(asyncio.sleep(0))
        hass.services.async_call.assert_not_awaited()

    def test_unknown_state_is_noop(self):
        hass, _, handler = self._setup()
        handler(_make_event("unknown"))
        asyncio.get_event_loop().run_until_complete(asyncio.sleep(0))
        hass.services.async_call.assert_not_awaited()

    # -- bulb list forwarded correctly ─────────────────────────────────────────

    def test_all_bulbs_passed_to_service(self):
        bulbs = ["light.a", "light.b", "light.c"]
        hass, _, handler = self._setup(bulbs=bulbs)
        handler(_make_event(STATE_ON, {"brightness": 255}))
        asyncio.get_event_loop().run_until_complete(asyncio.sleep(0))
        service_data = hass.services.async_call.await_args.args[2]
        assert service_data["entity_id"] == bulbs


class TestAsyncUnloadEntry:
    def test_returns_true(self):
        from custom_components.zooz_dimmer_sync import async_unload_entry
        hass = _make_hass()
        entry = _make_entry()
        result = asyncio.get_event_loop().run_until_complete(
            async_unload_entry(hass, entry)
        )
        assert result is True

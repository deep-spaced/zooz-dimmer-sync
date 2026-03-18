"""
Stubs for homeassistant modules so tests can run without a full HA install.
Imported before any custom_components code is loaded.
"""
import sys
import types
import asyncio
from unittest.mock import MagicMock

STATE_ON = "on"
STATE_OFF = "off"


def _make_module(name, **attrs):
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    return mod


# ── homeassistant.const ──────────────────────────────────────────────────────
ha_const = _make_module("homeassistant.const", STATE_ON=STATE_ON, STATE_OFF=STATE_OFF)

# ── homeassistant.core ───────────────────────────────────────────────────────
def callback(fn):
    return fn

class State:
    def __init__(self, state, attributes=None):
        self.state = state
        self.attributes = attributes or {}

class Event:
    def __init__(self, data):
        self.data = data

class HomeAssistant:
    pass

class EventStateChangedData:
    pass

ha_core = _make_module(
    "homeassistant.core",
    callback=callback,
    State=State,
    Event=Event,
    HomeAssistant=HomeAssistant,
    EventStateChangedData=EventStateChangedData,
)

# ── homeassistant.config_entries ─────────────────────────────────────────────
class ConfigEntry:
    pass

class ConfigFlow:
    def __init_subclass__(cls, domain=None, **kwargs):
        super().__init_subclass__(**kwargs)

ConfigFlowResult = dict

ha_config_entries = _make_module(
    "homeassistant.config_entries",
    ConfigEntry=ConfigEntry,
    ConfigFlow=ConfigFlow,
    ConfigFlowResult=ConfigFlowResult,
)

# ── homeassistant.helpers.event ──────────────────────────────────────────────
def async_track_state_change_event(hass, entity_ids, action):
    """Return a no-op unsub callable."""
    return MagicMock()

ha_helpers_event = _make_module(
    "homeassistant.helpers.event",
    async_track_state_change_event=async_track_state_change_event,
)

# ── homeassistant.helpers.selector ───────────────────────────────────────────
class EntitySelectorConfig:
    def __init__(self, **kwargs):
        self.kwargs = kwargs

class EntitySelector:
    def __init__(self, config=None):
        self.config = config
    def __call__(self, value):
        return value

ha_helpers_selector = _make_module(
    "homeassistant.helpers.selector",
    EntitySelector=EntitySelector,
    EntitySelectorConfig=EntitySelectorConfig,
)

# ── voluptuous ───────────────────────────────────────────────────────────────
import importlib
try:
    import voluptuous  # use real one if available
except ModuleNotFoundError:
    class _Required:
        def __init__(self, key, **_):
            self.key = key
        def __hash__(self):
            return hash(self.key)
        def __eq__(self, other):
            return self.key == other

    class _Schema:
        def __init__(self, schema):
            self._schema = schema
        def __call__(self, data):
            return data

    vol_mod = _make_module("voluptuous", Required=_Required, Schema=_Schema)
    sys.modules["voluptuous"] = vol_mod

# ── register everything ──────────────────────────────────────────────────────
sys.modules.setdefault("homeassistant", _make_module("homeassistant"))
sys.modules["homeassistant.const"] = ha_const
sys.modules["homeassistant.core"] = ha_core
sys.modules["homeassistant.config_entries"] = ha_config_entries
sys.modules.setdefault("homeassistant.helpers", _make_module("homeassistant.helpers"))
sys.modules["homeassistant.helpers.event"] = ha_helpers_event
sys.modules["homeassistant.helpers.selector"] = ha_helpers_selector

# re-export helpers for test files
__all__ = [
    "STATE_ON", "STATE_OFF",
    "callback", "State", "Event", "HomeAssistant",
    "ConfigEntry", "ConfigFlow",
    "async_track_state_change_event",
    "EntitySelector", "EntitySelectorConfig",
]

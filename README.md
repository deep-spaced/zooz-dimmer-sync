# Zooz Dimmer Sync

A Home Assistant custom integration that mirrors a [Zooz Z-Wave dimmer switch](https://www.getzooz.com/) to a set of smart bulbs. When the dimmer turns on, off, or changes brightness, all linked bulbs follow instantly.

## Why this exists

Zooz dimmers control load power directly, which means smart bulbs connected to them lose power — and lose their state — when the dimmer cuts the circuit. The typical workaround is to leave the dimmer always-on at full power and let the bulbs handle dimming themselves. This integration enables that workflow: the dimmer acts as a controller whose state is read and forwarded to the bulbs over Z-Wave/Zigbee/Wi-Fi, not via switched power.

## Installation

### HACS (recommended)

1. In Home Assistant, go to **HACS → Integrations → ⋮ → Custom repositories**.
2. Add the URL of this repository and set the category to **Integration**.
3. Search for **Zooz Dimmer Sync** and click **Download**.
4. Restart Home Assistant.

### Manual

1. Copy the `custom_components/zooz_dimmer_sync/` directory into your Home Assistant `config/custom_components/` folder.
2. Restart Home Assistant.

## Configuration

Go to **Settings → Devices & Services**, click **+ Add Integration**, and search for **Zooz Dimmer Sync**.

### Prerequisites

Before adding the integration, make sure:

- Your Zooz dimmer is already set up in Home Assistant (via Z-Wave JS or another Z-Wave integration) and appears as a `light.*` entity.
- Your smart bulbs are set up and each appears as a `light.*` entity.
- The dimmer's load is **not** connected to the bulbs — the dimmer must be wired to run at full power at all times, with the bulbs powered independently (e.g. directly from the hot/neutral, or via a smart plug/switch left always-on).

### Setup form

| Field | Description |
|---|---|
| **Zooz Dimmer Switch** | The `light.*` entity for your Zooz dimmer — this is the source whose state will be forwarded |
| **Smart Bulbs to Control** | One or more `light.*` entities that will mirror the dimmer |

**Validation rules:**
- The dimmer entity cannot also appear in the bulb list.
- Each dimmer can only be configured once. Attempting to add the same dimmer a second time will show an "already configured" error.

### Multiple dimmers

Each Zooz Dimmer Sync entry controls one dimmer → one group of bulbs. To link additional dimmers, add the integration again (**Add Integration → Zooz Dimmer Sync**) and configure a different dimmer entity.

### Reconfiguring bulbs

To change which bulbs a dimmer controls, remove the integration entry (**Settings → Devices & Services → Zooz Dimmer Sync → ⋮ → Delete**) and add it again with the updated bulb list. There is no in-place edit flow.

The integration has no external dependencies — it uses only built-in Home Assistant APIs.

## How it works

After setup, the integration registers a state-change listener on the dimmer entity. On every change:

- **Dimmer turns off** → `light.turn_off` is called on all bulbs.
- **Dimmer turns on** → `light.turn_on` is called on all bulbs. If the dimmer reports a `brightness` attribute (0–255), it is forwarded as-is.
- **Dimmer becomes `unavailable` or `unknown`** → no action is taken to avoid spurious toggling during Z-Wave network restarts.

Service calls are fire-and-forget (`blocking=False`) so the listener never blocks the HA event loop.

The listener is torn down automatically when the integration is unloaded or removed.

## File structure

```
custom_components/zooz_dimmer_sync/
├── __init__.py          # Integration setup and state-change listener
├── config_flow.py       # UI configuration wizard
├── const.py             # Domain name and config key constants
├── manifest.json        # Integration metadata (version, iot_class, etc.)
└── translations/
    └── en.json          # English UI strings
```

## Running the tests

Tests live in `tests/` and run without a full Home Assistant installation — a lightweight stub module (`tests/ha_stubs.py`) patches all HA imports before the integration code loads.

```bash
pip install pytest pytest-asyncio
python -m pytest tests/ -v
```

Expected output: **22 passed**.

### Test coverage

| File | What is tested |
|---|---|
| `test_init.py` | `async_setup_entry` return value and unsub registration; state handler behaviour for on/off/brightness/no-brightness/unavailable/unknown/None; `async_unload_entry` |
| `test_config_flow.py` | Form shown on first visit; valid input creates entry with correct title, data, and unique ID; duplicate detection; dimmer-in-bulb-list validation error |

## Caveats

- Only `light` domain entities are supported in the UI picker. If your dimmer or bulbs are exposed under a different domain (e.g. via a template), you will need to create a `light` template wrapper first.
- Brightness is forwarded verbatim. If your bulbs have a different minimum brightness floor than the dimmer reports, they may flicker near the bottom of the range.
- The integration does not sync colour temperature, RGB, or other light attributes — brightness and on/off state only.

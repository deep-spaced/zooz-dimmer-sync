"""Zooz Dimmer Sync — mirrors a Zooz dimmer's brightness to a set of smart bulbs."""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.event import async_track_state_change_event

from .const import CONF_BULB_ENTITIES, CONF_DIMMER_ENTITY, CONF_RAMP_TIME, DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import EventStateChangedData

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Zooz Dimmer Sync from a config entry."""
    dimmer_entity: str = entry.data[CONF_DIMMER_ENTITY]
    bulb_entities: list[str] = entry.data[CONF_BULB_ENTITIES]
    ramp_time: float = entry.data.get(CONF_RAMP_TIME, 0.0)

    @callback
    def _handle_dimmer_state_change(event: Event[EventStateChangedData]) -> None:
        """React to dimmer state changes and mirror them to the bulbs."""
        new_state: State | None = event.data.get("new_state")

        if new_state is None or new_state.state in ("unavailable", "unknown"):
            return

        if new_state.state == STATE_OFF:
            hass.async_create_task(
                hass.services.async_call(
                    "light",
                    "turn_off",
                    {"entity_id": bulb_entities},
                    blocking=False,
                )
            )
            _LOGGER.debug("Dimmer %s turned off — turning off bulbs %s", dimmer_entity, bulb_entities)
            return

        if new_state.state == STATE_ON:
            service_data: dict = {"entity_id": bulb_entities}
            brightness = new_state.attributes.get("brightness")
            if brightness is not None:
                service_data["brightness"] = int(brightness)
            if ramp_time > 0:
                service_data["transition"] = ramp_time

            hass.async_create_task(
                hass.services.async_call(
                    "light",
                    "turn_on",
                    service_data,
                    blocking=False,
                )
            )
            _LOGGER.debug(
                "Dimmer %s brightness=%s — syncing to bulbs %s",
                dimmer_entity,
                brightness,
                bulb_entities,
            )

    unsub = async_track_state_change_event(
        hass, [dimmer_entity], _handle_dimmer_state_change
    )
    entry.async_on_unload(unsub)

    _LOGGER.info(
        "Zooz Dimmer Sync active: dimmer=%s → bulbs=%s", dimmer_entity, bulb_entities
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    # Listener cleanup is handled by entry.async_on_unload registered in async_setup_entry
    return True

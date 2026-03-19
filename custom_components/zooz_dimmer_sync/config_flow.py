"""Config flow for Zooz Dimmer Sync."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig

from .const import CONF_BULB_ENTITIES, CONF_DIMMER_ENTITY, CONF_RAMP_TIME, DOMAIN

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_DIMMER_ENTITY): EntitySelector(
            EntitySelectorConfig(domain="light", multiple=False)
        ),
        vol.Required(CONF_BULB_ENTITIES): EntitySelector(
            EntitySelectorConfig(domain="light", multiple=True)
        ),
        vol.Optional(CONF_RAMP_TIME, default=1.0): vol.All(
            vol.Coerce(float), vol.Range(min=0, max=30)
        ),
    }
)


class ZoozDimmerSyncConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Zooz Dimmer Sync."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            dimmer = user_input[CONF_DIMMER_ENTITY]
            bulbs = user_input[CONF_BULB_ENTITIES]

            if dimmer in bulbs:
                errors["base"] = "invalid_entities"
            else:
                await self.async_set_unique_id(dimmer)
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=f"Dimmer Sync ({dimmer})",
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_SCHEMA,
            errors=errors,
        )

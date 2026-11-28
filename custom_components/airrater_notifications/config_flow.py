"""Config flow: pick the notification sensor to read."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import CONF_PACKAGE, CONF_SOURCE, DEFAULT_PACKAGE, DOMAIN

SCHEMA = vol.Schema(
    {
        vol.Required(CONF_SOURCE): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="sensor", integration="mobile_app")
        ),
        vol.Required(CONF_PACKAGE, default=DEFAULT_PACKAGE): selector.TextSelector(),
    }
)


class AirRaterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add an AirRater device fed by one phone or tablet."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> AirRaterOptionsFlow:
        """Configure: point the device at another phone or tablet."""
        return AirRaterOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The Companion app's Last notification sensor, and AirRater's app id."""
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_SOURCE])
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="AirRater", data=user_input)
        return self.async_show_form(step_id="user", data_schema=SCHEMA)


class AirRaterOptionsFlow(OptionsFlowWithReload):
    """Change the notification sensor or app id; readings are kept."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Same fields as setup, filled with the current values."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(SCHEMA, current),
        )

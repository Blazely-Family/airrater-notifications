"""Config flow: pick the notification sensor to read."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers import selector

from .const import CONF_PACKAGE, CONF_SOURCE, DEFAULT_PACKAGE, DOMAIN

USER_SCHEMA = vol.Schema(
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

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The Companion app's Last notification sensor, and AirRater's app id."""
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_SOURCE])
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="AirRater", data=user_input)
        return self.async_show_form(step_id="user", data_schema=USER_SCHEMA)

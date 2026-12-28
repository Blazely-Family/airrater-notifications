"""AirRater Notifications: AirRater's alert levels as sensors on one device."""

from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from .const import CONF_PACKAGE, CONF_SOURCE, DEFAULT_PACKAGE, DOMAIN
from .hub import AirRaterHub
from .title import parse_title

_LOGGER = logging.getLogger(__name__)

SERVICE_RECORD = "record"
ATTR_TITLE_FIELD = "title"
ATTR_WHEN = "when"

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

RECORD_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_TITLE_FIELD): cv.string,
        vol.Optional(ATTR_WHEN): cv.datetime,
    }
)

PLATFORMS = [Platform.SENSOR]

type AirRaterConfigEntry = ConfigEntry[AirRaterHub]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the record action, for an alert the device missed."""

    async def _record(call: ServiceCall) -> None:
        parsed = parse_title(call.data[ATTR_TITLE_FIELD])
        if parsed is None:
            # Not an alert (e.g. AirRater's daily forecast): ignore it quietly,
            # so a phone automation forwarding every notification stays happy.
            _LOGGER.debug("Not an AirRater alert, ignored: %r", call.data[ATTR_TITLE_FIELD])
            return
        hubs = [
            e.runtime_data
            for e in hass.config_entries.async_entries(DOMAIN)
            if e.state is ConfigEntryState.LOADED
        ]
        if not hubs:
            raise ServiceValidationError("AirRater Notifications is not set up")
        when = call.data.get(ATTR_WHEN) or dt_util.now()
        if when.tzinfo is None:
            when = when.replace(tzinfo=dt_util.get_default_time_zone())
        hubs[0].async_record(*parsed, dt_util.as_utc(when))

    hass.services.async_register(DOMAIN, SERVICE_RECORD, _record, schema=RECORD_SCHEMA)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: AirRaterConfigEntry) -> bool:
    """Restore the readings, add the sensors, then follow the notifications."""
    conf = {**entry.data, **entry.options}
    if entry.unique_id != conf[CONF_SOURCE]:
        hass.config_entries.async_update_entry(entry, unique_id=conf[CONF_SOURCE])
    hub = AirRaterHub(
        hass,
        entry.entry_id,
        conf[CONF_SOURCE],
        conf.get(CONF_PACKAGE, DEFAULT_PACKAGE),
    )
    await hub.async_load()
    entry.runtime_data = hub
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(hub.async_start())
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AirRaterConfigEntry) -> bool:
    """Stop following and remove the sensors."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

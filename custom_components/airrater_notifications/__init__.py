"""AirRater Notifications: AirRater's alert levels as sensors on one device."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import CONF_PACKAGE, CONF_SOURCE, DEFAULT_PACKAGE
from .hub import AirRaterHub

PLATFORMS = [Platform.SENSOR]

type AirRaterConfigEntry = ConfigEntry[AirRaterHub]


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

"""One sensor per AirRater category, plus a summary listing them all."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import AirRaterConfigEntry
from .const import (
    ATTR_CATEGORY,
    ATTR_ITEMS,
    ATTR_UPDATED,
    CATEGORY_ICONS,
    DEFAULT_ICON,
    DOMAIN,
    LEVEL_INDEX,
)
from .hub import AirRaterHub, Reading


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AirRaterConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Sensors for every category seen so far; more as new ones arrive."""
    hub = entry.runtime_data
    device = DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="AirRater",
        manufacturer="AirHealth",
        model="AirRater app notifications",
        entry_type=DeviceEntryType.SERVICE,
    )
    summary = AirRaterSummarySensor(hub, entry.entry_id, device)
    def _for(key: str) -> list[SensorEntity]:
        return [
            AirRaterLevelSensor(hub, entry.entry_id, device, key),
            AirRaterIndexSensor(hub, entry.entry_id, device, key),
        ]

    async_add_entities([summary] + [e for k in hub.readings for e in _for(k)])

    @callback
    def _new_category(reading: Reading) -> None:
        async_add_entities(_for(reading.key))

    hub.set_new_category_callback(_new_category)


class _AirRaterEntity(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hub: AirRaterHub, device: DeviceInfo) -> None:
        self._hub = hub
        self._attr_device_info = device

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._hub.async_add_listener(self.async_write_ha_state))


class AirRaterLevelSensor(_AirRaterEntity):
    """The latest level for one category, e.g. Grass Pollen: Moderate."""

    def __init__(
        self, hub: AirRaterHub, entry_id: str, device: DeviceInfo, key: str
    ) -> None:
        super().__init__(hub, device)
        self._key = key
        category = hub.readings[key].category
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_name = category
        self._attr_icon = CATEGORY_ICONS.get(category.lower(), DEFAULT_ICON)

    @property
    def native_value(self) -> str | None:
        reading = self._hub.readings.get(self._key)
        return reading.level if reading else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        reading = self._hub.readings.get(self._key)
        if reading is None:
            return {}
        return {ATTR_CATEGORY: reading.category, ATTR_UPDATED: reading.updated}


class AirRaterIndexSensor(_AirRaterEntity):
    """The same level as a number, kept in long-term statistics for graphs."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self, hub: AirRaterHub, entry_id: str, device: DeviceInfo, key: str
    ) -> None:
        super().__init__(hub, device)
        self._key = key
        category = hub.readings[key].category
        self._attr_unique_id = f"{entry_id}_{key}_index"
        self._attr_name = f"{category} index"
        self._attr_icon = CATEGORY_ICONS.get(category.lower(), DEFAULT_ICON)

    @property
    def native_value(self) -> float | None:
        reading = self._hub.readings.get(self._key)
        return LEVEL_INDEX.get(reading.level.lower()) if reading else None


class AirRaterSummarySensor(_AirRaterEntity):
    """How many categories have a reading, with all of them as a list."""

    _attr_translation_key = "summary"
    _attr_icon = "mdi:flower-pollen"

    def __init__(self, hub: AirRaterHub, entry_id: str, device: DeviceInfo) -> None:
        super().__init__(hub, device)
        self._attr_unique_id = f"{entry_id}_summary"

    @property
    def native_value(self) -> int:
        return len(self._hub.readings)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        items = []
        for key, reading in self._hub.readings.items():
            items.append(
                {
                    "name": reading.category,
                    "level": reading.level,
                    "icon": CATEGORY_ICONS.get(reading.category.lower(), DEFAULT_ICON),
                    "since": reading.updated,
                    "key": key,
                }
            )
        return {ATTR_ITEMS: items}

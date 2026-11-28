"""Reads AirRater notifications and keeps the latest level per category."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime
import logging

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util, slugify

from .const import (
    ATTR_PACKAGE,
    ATTR_POST_TIME,
    ATTR_TITLE,
    DOMAIN,
    LEVELS,
    STORAGE_VERSION,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class Reading:
    """The latest level AirRater sent for one category."""

    category: str
    level: str
    updated: str  # ISO 8601, UTC

    @property
    def key(self) -> str:
        """Stable id for the category."""
        return slugify(self.category)

    @property
    def updated_at(self) -> datetime | None:
        """When the alert arrived."""
        return dt_util.parse_datetime(self.updated)


def _post_time(value: object) -> datetime | None:
    """The Companion app's post_time: milliseconds since the epoch."""
    try:
        return dt_util.utc_from_timestamp(float(value) / 1000)
    except (TypeError, ValueError, OverflowError):
        return None


def parse_title(title: str) -> tuple[str, str] | None:
    """Split "<Level> <Category>" into (level, category)."""
    title = " ".join(str(title or "").split())
    for level in LEVELS:
        if title.lower().startswith(level.lower() + " "):
            category = title[len(level) + 1 :].strip()
            return (level, category) if category else None
    level, _, category = title.partition(" ")
    return (level, category) if level and category else None


class AirRaterHub:
    """Listens to one notification sensor; owns the readings and their storage."""

    def __init__(
        self, hass: HomeAssistant, entry_id: str, source: str, package: str
    ) -> None:
        """Set up, without listening yet."""
        self.hass = hass
        self.source = source
        self.package = package
        self.readings: dict[str, Reading] = {}
        self._store: Store[dict] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}"
        )
        self._listeners: list[Callable[[], None]] = []
        self._new_category: Callable[[Reading], None] | None = None
        self._last_post: object = None

    async def async_load(self) -> None:
        """Restore the readings saved before the last restart."""
        data = await self._store.async_load() or {}
        for raw in data.get("readings", []):
            reading = Reading(**raw)
            self.readings[reading.key] = reading

    @callback
    def async_start(self) -> Callable[[], None]:
        """Take the notification showing now if it is newer than what we hold, then follow new ones."""
        state = self.hass.states.get(self.source)
        if state is not None:
            self._async_take(state, only_if_newer=True)
        return async_track_state_change_event(
            self.hass, [self.source], self._async_source_changed
        )

    @callback
    def set_new_category_callback(self, cb: Callable[[Reading], None]) -> None:
        """Called once for each category seen for the first time."""
        self._new_category = cb

    @callback
    def async_add_listener(self, cb: Callable[[], None]) -> Callable[[], None]:
        """Called whenever any reading changes."""
        self._listeners.append(cb)
        return lambda: self._listeners.remove(cb)

    @callback
    def _async_source_changed(self, event: Event[EventStateChangedData]) -> None:
        if (new := event.data["new_state"]) is not None:
            self._async_take(new)

    @callback
    def _async_take(self, state: State, only_if_newer: bool = False) -> None:
        """Record one notification: each is read once, by its post time."""
        post = state.attributes.get(ATTR_POST_TIME)
        if post is None or post == self._last_post:
            return
        self._last_post = post
        if state.attributes.get(ATTR_PACKAGE) != self.package:
            return
        when = _post_time(post) or dt_util.utcnow()
        if only_if_newer and any(
            (r.updated_at or when) >= when for r in self.readings.values()
        ):
            return
        title = state.attributes.get(ATTR_TITLE)
        parsed = parse_title(title)
        if parsed is None:
            _LOGGER.warning("AirRater notification title not understood: %r", title)
            return
        self.async_record(*parsed, when)

    @callback
    def async_record(self, level: str, category: str, when: datetime) -> None:
        """Keep a reading, add its entity if new, save, tell the entities."""
        reading = Reading(category=category, level=level, updated=when.isoformat())
        is_new = reading.key not in self.readings
        self.readings[reading.key] = reading
        if is_new and self._new_category:
            self._new_category(reading)
        # A few alerts a day: save each straight away.
        self.hass.async_create_task(self._store.async_save(self._data()))
        for cb in list(self._listeners):
            cb()

    def _data(self) -> dict:
        return {"readings": [asdict(r) for r in self.readings.values()]}

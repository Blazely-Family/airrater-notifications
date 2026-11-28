"""Fixtures for AirRater Notifications tests."""

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.core import HomeAssistant

from custom_components.airrater_notifications.const import (
    CONF_PACKAGE,
    CONF_SOURCE,
    DEFAULT_PACKAGE,
    DOMAIN,
)

SOURCE = "sensor.tablet_last_notification"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load custom_components/ in every test."""
    yield


@pytest.fixture
def entry() -> MockConfigEntry:
    """An AirRater device fed by the tablet."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="AirRater",
        unique_id=SOURCE,
        data={CONF_SOURCE: SOURCE, CONF_PACKAGE: DEFAULT_PACKAGE},
    )


def notify(
    hass: HomeAssistant, title: str, post_time: int, package: str = DEFAULT_PACKAGE
) -> None:
    """The Companion app posting a notification."""
    hass.states.async_set(
        SOURCE,
        "Forecast for your saved location: Howrah",
        {"package": package, "android.title": title, "post_time": post_time},
    )


async def setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Load the integration."""
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

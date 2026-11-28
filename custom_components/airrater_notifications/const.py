"""Constants for AirRater Notifications."""

from __future__ import annotations

DOMAIN = "airrater_notifications"

CONF_SOURCE = "source_entity"
CONF_PACKAGE = "package"
DEFAULT_PACKAGE = "com.senset.airrater"

# The Companion app's Last notification sensor attributes we read.
ATTR_PACKAGE = "package"
ATTR_TITLE = "android.title"
ATTR_POST_TIME = "post_time"

# Level words AirRater puts before the category, longest first so
# "Very High" wins over "High". A title starting with none of these
# takes its first word as the level.
LEVELS = (
    "Very High",
    "Very Good",
    "Very Poor",
    "Extreme",
    "Moderate",
    "Hazardous",
    "High",
    "Low",
    "Good",
    "Fair",
    "Poor",
)

# Level as a number, for statistics and bar graphs. Pollen and allergens run
# Low 1 to Extreme 4; air quality runs Very Good 1 to Hazardous 6.
LEVEL_INDEX = {
    "low": 1,
    "moderate": 2,
    "high": 3,
    "very high": 3.5,
    "extreme": 4,
    "very good": 1,
    "good": 2,
    "fair": 3,
    "poor": 4,
    "very poor": 5,
    "hazardous": 6,
}

# Icons for the categories AirRater is known to send; others get the default.
CATEGORY_ICONS = {
    "grass pollen": "mdi:grass",
    "other allergens": "mdi:flower-pollen",
    "air quality": "mdi:air-filter",
    "thunderstorm asthma": "mdi:weather-lightning",
    "woodsmoke risk": "mdi:fire",
}
DEFAULT_ICON = "mdi:flower-pollen-outline"

ATTR_UPDATED = "updated"
ATTR_CATEGORY = "category"
ATTR_ITEMS = "items"

STORAGE_VERSION = 1

"""Readings, new categories, restarts and the summary."""

from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er

from custom_components.airrater_notifications.const import DOMAIN
from custom_components.airrater_notifications.title import parse_title

from .conftest import SOURCE, notify, setup

T0 = 1795813915000  # 2026-11-27 21:11:55 UTC


def test_parse_title() -> None:
    assert parse_title("Moderate Grass Pollen") == ("Moderate", "Grass Pollen")
    assert parse_title("Very High  Other Allergens") == ("Very High", "Other Allergens")
    assert parse_title("Good Air Quality") == ("Good", "Air Quality")
    assert parse_title("Elevated Woodsmoke Risk") == ("Elevated", "Woodsmoke Risk")
    assert parse_title("High") is None
    assert parse_title("") is None
    # Not alerts: no level word we know, no category we know.
    assert parse_title("Forecast for your saved location: Somewhere") is None
    assert parse_title("Timer done") is None


async def test_user_flow(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"source_entity": SOURCE, "package": "com.senset.airrater"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "AirRater"
    assert hass.states.get("sensor.airrater_summary").state == "0"


async def test_categories_appear_as_they_arrive(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    notify(hass, "High Other Allergens", T0)
    await hass.async_block_till_done()
    notify(hass, "Moderate Grass Pollen", T0 + 72000)
    await hass.async_block_till_done()

    grass = hass.states.get("sensor.airrater_grass_pollen")
    assert grass.state == "Moderate"
    assert grass.attributes["updated"] == "2026-11-27T21:13:07+00:00"
    assert grass.attributes["icon"] == "mdi:grass"
    assert hass.states.get("sensor.airrater_other_allergens").state == "High"
    index = hass.states.get("sensor.airrater_grass_pollen_index")
    assert index.state == "2"
    assert index.attributes["state_class"] == "measurement"
    assert hass.states.get("sensor.airrater_other_allergens_index").state == "3"

    summary = hass.states.get("sensor.airrater_summary")
    assert summary.state == "2"
    assert [i["name"] for i in summary.attributes["items"]] == [
        "Other Allergens",
        "Grass Pollen",
    ]

    # All on one AirRater device.
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert [d.name for d in devices] == ["AirRater"]
    device = devices[0]
    assert (DOMAIN, entry.entry_id) in device.identifiers
    ids = {e.entity_id for e in er.async_entries_for_device(er.async_get(hass), device.id)}
    assert ids == {
        "sensor.airrater_summary",
        "sensor.airrater_grass_pollen",
        "sensor.airrater_grass_pollen_index",
        "sensor.airrater_other_allergens",
        "sensor.airrater_other_allergens_index",
    }

    # A new level replaces the old one in place.
    notify(hass, "Low Grass Pollen", T0 + 86400000)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.airrater_grass_pollen").state == "Low"
    assert hass.states.get("sensor.airrater_grass_pollen_index").state == "1"
    assert hass.states.get("sensor.airrater_summary").state == "2"


async def test_other_apps_and_repeats_ignored(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    notify(hass, "Timer done", T0, package="com.google.android.deskclock")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.airrater_summary").state == "0"

    notify(hass, "High Other Allergens", T0 + 1)
    await hass.async_block_till_done()
    first = hass.states.get("sensor.airrater_other_allergens").attributes["updated"]
    # Same notification again (an attribute refresh): not a new reading.
    hass.states.async_set(
        SOURCE, "x", {**hass.states.get(SOURCE).attributes, "is_ongoing": False}
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.airrater_other_allergens").attributes["updated"] == first


async def test_readings_survive_restart(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    notify(hass, "Moderate Grass Pollen", T0)
    await hass.async_block_till_done()

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    grass = hass.states.get("sensor.airrater_grass_pollen")
    assert grass.state == "Moderate"
    assert grass.attributes["updated"] == "2026-11-27T21:11:55+00:00"


async def test_current_notification_taken_at_setup(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    notify(hass, "Moderate Grass Pollen", T0)
    await setup(hass, entry)
    assert hass.states.get("sensor.airrater_grass_pollen").state == "Moderate"


async def test_configure_moves_to_another_device(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    notify(hass, "Moderate Grass Pollen", T0)
    await hass.async_block_till_done()

    phone = "sensor.rack_phone_last_notification"
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"source_entity": phone, "package": "com.senset.airrater"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.unique_id == phone

    # Readings held are kept, and the new device feeds the same sensors.
    assert hass.states.get("sensor.airrater_grass_pollen").state == "Moderate"
    hass.states.async_set(
        phone,
        "Forecast for your saved location: Howrah",
        {"package": "com.senset.airrater", "android.title": "Low Grass Pollen", "post_time": T0 + 86400000},
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.airrater_grass_pollen").state == "Low"
    # The old source no longer counts.
    notify(hass, "Extreme Grass Pollen", T0 + 2 * 86400000)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.airrater_grass_pollen").state == "Low"


async def test_record_action_fills_a_missed_alert(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    await hass.services.async_call(
        DOMAIN,
        "record",
        {"title": "Moderate Other Allergens", "when": "2026-11-30 08:10:29"},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get("sensor.airrater_other_allergens")
    assert state.state == "Moderate"
    assert state.attributes["updated"].startswith("2026-11-30T")

    # Anything that is not an alert is ignored quietly, with no new sensor.
    for title in ("Moderate", "Forecast for your saved location: Somewhere"):
        await hass.services.async_call(DOMAIN, "record", {"title": title}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.airrater_summary").state == "1"

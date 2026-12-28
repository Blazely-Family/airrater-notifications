# AirRater Notifications

AirRater's pollen, allergen and air quality alerts as Home Assistant sensors,
all on one **AirRater** device.

AirRater has no API. Its app does post alerts as Android notifications, with a
title such as "Moderate Grass Pollen". The Home Assistant Companion app on the
same Android device can share its notifications through its **Last
notification** sensor; this integration reads that sensor and keeps the latest
level for each category.

## What you get

- One sensor per category, named after it: `sensor.airrater_grass_pollen`,
  `sensor.airrater_other_allergens`, and so on. The state is the level
  ("Moderate"); the `updated` attribute is when the alert arrived.
- A number for each level alongside, `sensor.airrater_<category>_index`
  (pollen and allergens Low 1 to Extreme 4; air quality Very Good 1 to
  Hazardous 6), kept in long-term statistics for bar graphs.
- A category AirRater has never sent before gets its sensor the first time it
  arrives.
- Notifications that are not alerts, such as the daily forecast, are ignored.
  A title is an alert when it starts with a known level word (Low, Moderate,
  High, Very High, Extreme, Very Good, Good, Fair, Poor, Very Poor, Hazardous)
  or ends in a known category (Grass Pollen, Other Allergens, Air Quality,
  Thunderstorm Asthma, Woodsmoke Risk).
- `sensor.airrater_summary`: how many categories have a reading, with all of
  them in its `items` attribute (`name`, `level`, `icon`, `since`), ready for a
  [list-popup](https://github.com/Blazely-Family/list-popup).
- Levels and their times are kept across restarts.

## Filling in a missed alert

If the device missed an alert (two arriving at once can collapse into one),
record it by hand with the **AirRater Notifications: Record an alert** action:

```yaml
action: airrater_notifications.record
data:
  title: Moderate Other Allergens
  when: "2026-11-30 08:10:29"  # optional, local time; defaults to now
```

A title that is not an alert is ignored, so a phone automation can pass every
AirRater notification straight to this action.

## Setup

1. On an Android phone or tablet, install AirRater and the Home Assistant
   Companion app. In the Companion app, enable the **Last notification**
   sensor (and allow AirRater in its allow list if you use one). Keeping the
   app's persistent connection on helps it run in the background.
2. Install this repository as a custom **Integration** repository in the
   Marketplace (or HACS), then restart Home Assistant.
3. Settings → Devices & services → Add integration → **AirRater
   Notifications**, and pick that device's Last notification sensor.

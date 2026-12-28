"""Reads one AirRater notification title into (level, category).

In:  the notification title, e.g. "Moderate Grass Pollen".
Out: ("Moderate", "Grass Pollen"), or None when the title is not an alert.

AirRater also posts notifications that are not alerts, such as its daily
forecast. A title counts as an alert only when it starts with a level word
we know (LEVELS), or when it ends in a category we know (CATEGORIES), so a
new level word on a known category still gets through. Anything else is
None, and no sensor is made for it.
"""

from __future__ import annotations

from .const import CATEGORIES, LEVELS


def _tidy(title: object) -> str:
    """Collapse runs of spaces and trim."""
    return " ".join(str(title or "").split())


def _known_level(title: str) -> tuple[str, str] | None:
    """A title that starts with a level word we know."""
    for level in LEVELS:
        if title.lower().startswith(level.lower() + " "):
            category = title[len(level) + 1 :].strip()
            return (level, category) if category else None
    return None


def _known_category(title: str) -> tuple[str, str] | None:
    """A title that ends in a category we know, whatever the level word."""
    for category in CATEGORIES:
        if title.lower().endswith(" " + category.lower()):
            level = title[: -len(category)].strip()
            return (level, title[-len(category) :]) if level else None
    return None


def parse_title(title: object) -> tuple[str, str] | None:
    """Split "<Level> <Category>" into (level, category); None if not an alert."""
    title = _tidy(title)
    return _known_level(title) or _known_category(title)

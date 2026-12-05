"""Regression: garbage day must turn off even when the calendar end trigger never fires.

The 12-04 Google event dropped out of calendar.house_chores before midnight,
so the calendar end trigger had nothing to fire on and the boolean stayed on.
"""
from pathlib import Path

import yaml
from jinja2 import Environment

PATH = (
    Path(__file__).resolve().parent.parent
    / "packages/reminders/garbage_day/automations/garbage_day_off.yaml"
)


def auto():
    return yaml.safe_load(PATH.read_text())["automation"][0]


def summary_condition_passes(trigger):
    tmpl = auto()["conditions"][0]["value_template"]
    return Environment().from_string(tmpl).render(trigger=trigger).strip() == "True"


def test_has_end_of_day_fallback_trigger():
    times = [t for t in auto()["triggers"] if t["trigger"] == "time"]
    assert times and times[0]["at"] == "23:59:00"


def test_fallback_is_not_blocked_by_summary_condition():
    assert summary_condition_passes({"id": "end_of_day"})


def test_calendar_end_still_filters_to_garbage_events():
    assert summary_condition_passes(
        {"id": "calendar_end", "calendar_event": {"summary": "Garbage Day"}}
    )
    assert not summary_condition_passes(
        {"id": "calendar_end", "calendar_event": {"summary": "Recycling pickup"}}
    )

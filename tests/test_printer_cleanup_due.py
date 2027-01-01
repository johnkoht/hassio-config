"""3D printer cleanup sensor (CON2-217): one new time per round of printing."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml
from jinja2.nativetypes import NativeEnvironment

PATH = Path(__file__).resolve().parent.parent / "packages/printer/printer_cleanup_due.yaml"
ROUND, DUE = yaml.safe_load(PATH.read_text())["template"]
SOURCE = "sensor.bambu_printer_print_status"
TRACKER = "sensor.3d_printer_round"
NOW = datetime(2027, 1, 1, 18, 0, tzinfo=timezone.utc)


def render(template, states, variables=None, attrs=None):
    env = NativeEnvironment()
    env.globals.update(
        states=lambda e: states.get(e, "unknown"),
        is_state=lambda e, s: states.get(e, "unknown") == s,
        state_attr=lambda e, a: (attrs or {}).get((e, a)),
        now=lambda: NOW, timedelta=timedelta,
    )
    env.filters["as_datetime"] = lambda v: v if isinstance(v, datetime) else datetime.fromisoformat(v)
    return env.from_string(template).render(**(variables or {}))


def follow(printer, tracker):
    """Return the tracker's new (state, ended_at), or None when it keeps its old one."""
    states = {SOURCE: printer, TRACKER: tracker}
    variables = {k: render(v, states) for k, v in ROUND["variables"].items()}
    if not render(ROUND["conditions"][0]["value_template"], states, variables):
        return None
    sensor = ROUND["sensor"][0]
    return (render(sensor["state"], states, variables),
            render(sensor["attributes"]["ended_at"], states, variables))


@pytest.mark.parametrize("printer", ["prepare", "slicing", "running", "pause"])
@pytest.mark.parametrize("tracker", ["unknown", "printing", "done"])
def test_an_active_print_starts_or_continues_a_round(printer, tracker):
    assert follow(printer, tracker) == ("printing", None)


@pytest.mark.parametrize("printer", ["finish", "failed", "idle"])
def test_the_end_of_a_followed_print_is_recorded(printer):
    assert follow(printer, "printing") == ("done", NOW.isoformat())


@pytest.mark.parametrize("printer", ["finish", "failed", "idle"])
@pytest.mark.parametrize("tracker", ["unknown", "done"])
def test_an_old_result_seen_again_is_not_a_new_round(printer, tracker):
    """A restart or the printer coming back online repeats the last result."""
    assert follow(printer, tracker) is None


@pytest.mark.parametrize("printer", ["offline", "unavailable", "unknown", "init"])
@pytest.mark.parametrize("tracker", ["unknown", "printing", "done"])
def test_a_missing_printer_changes_nothing(printer, tracker):
    assert follow(printer, tracker) is None


@pytest.mark.parametrize("minutes,due", [(59, False), (60, True), (600, True)])
def test_due_time_is_one_hour_after_the_end(minutes, due):
    ended = NOW - timedelta(minutes=minutes)
    variables = {"ended_at": ended.isoformat()}
    assert render(DUE["conditions"][1]["value_template"], {}, variables) is due
    assert render(DUE["sensor"][0]["state"], {}, variables) == (ended + timedelta(hours=1)).isoformat()


def test_not_due_while_printing():
    assert DUE["conditions"][0] == {"condition": "state", "entity_id": TRACKER, "state": "done"}


def test_follows_the_print_over_restarts_and_reloads():
    assert {"trigger": "homeassistant", "event": "start"} in ROUND["triggers"]
    assert {"trigger": "event", "event_type": "event_template_reloaded"} in ROUND["triggers"]


def test_shared_sensor_has_a_fixed_name_and_no_attributes():
    sensor = DUE["sensor"][0]
    assert sensor["default_entity_id"] == "sensor.3d_printer_cleanup_due"
    assert sensor["device_class"] == "timestamp"
    assert sensor["unique_id"] and "attributes" not in sensor

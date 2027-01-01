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


def due(trigger, ended_now=None):
    """Return the time the due sensor publishes, or None when it keeps its old one."""
    variables = {"trigger": trigger}
    attrs = {(TRACKER, "ended_at"): ended_now}
    variables["ended_at"] = render(DUE["variables"]["ended_at"], {}, variables, attrs)
    (condition,) = DUE["conditions"]
    if not render(condition["value_template"], {}, variables):
        return None
    return render(DUE["sensor"][0]["state"], {}, variables)


@pytest.mark.parametrize("minutes,published", [(59, False), (60, True), (600, True)])
def test_check_publishes_one_hour_after_the_end(minutes, published):
    ended = NOW - timedelta(minutes=minutes)
    expected = (ended + timedelta(hours=1)).isoformat() if published else None
    assert due({"platform": "time_pattern"}, ended.isoformat()) == expected


def test_check_publishes_nothing_while_printing():
    assert due({"platform": "time_pattern"}, None) is None


@pytest.mark.parametrize("minutes,published", [(59, False), (62, True)])
def test_a_new_print_cancels_only_within_the_hour(minutes, published):
    """A print starting between the hour and the next check must not lose the round."""
    ended = NOW - timedelta(minutes=minutes)
    trigger = {"platform": "state", "from_state": {"attributes": {"ended_at": ended.isoformat()}}}
    expected = (ended + timedelta(hours=1)).isoformat() if published else None
    assert due(trigger) == expected


def test_triggers():
    assert {"trigger": "state", "entity_id": SOURCE, "to": None} in ROUND["triggers"]
    assert DUE["triggers"] == [
        {"trigger": "time_pattern", "minutes": "/5"},
        {"trigger": "state", "entity_id": TRACKER, "from": "done", "to": "printing"},
    ]


def test_follows_the_print_over_restarts_and_reloads():
    assert {"trigger": "homeassistant", "event": "start"} in ROUND["triggers"]
    assert {"trigger": "event", "event_type": "event_template_reloaded"} in ROUND["triggers"]


def test_shared_sensor_has_a_fixed_name_and_no_attributes():
    sensor = DUE["sensor"][0]
    assert sensor["default_entity_id"] == "sensor.3d_printer_cleanup_due"
    assert sensor["device_class"] == "timestamp"
    assert sensor["unique_id"] and "attributes" not in sensor

"""
Chores reminder (plans/chores-reminders).

Loads the YAML and renders the message templates with real Jinja2.
"""
import re
from pathlib import Path

import pytest
import yaml
from jinja2 import Environment

REPO = Path(__file__).resolve().parent.parent
FILE = REPO / "packages/chores/reminders/chores_reminder.yaml"
VOICE = REPO / "packages/announcements/voice_announcement.yaml"
CLOCK = re.compile(r"\b\d{1,2}:\d{2}(:\d{2})?\b")

PKG = yaml.safe_load(FILE.read_text())
AUTO = PKG["automation"][0]


def _action(name):
    return next(a for a in AUTO["actions"] if a.get("action") == name)


def _render(template, trigger_id):
    return Environment().from_string(template).render(trigger={"id": trigger_id}).strip()


def _condition_passes(cond, trigger_id, states):
    kind = cond["condition"]
    if kind == "or":
        return any(_condition_passes(c, trigger_id, states) for c in cond["conditions"])
    if kind == "trigger":
        return cond["id"] == trigger_id
    if kind == "state":
        return states[cond["entity_id"]] == cond["state"]
    if kind == "template":
        env = Environment()
        env.globals["states"] = lambda e: states.get(e, "unknown")
        out = env.from_string(cond["value_template"]).render(trigger={"id": trigger_id})
        return out.strip() == "True"
    raise AssertionError(f"unexpected condition {kind}")


SET_TIMES = {
    "input_datetime.chores_reminder_morning_time": "10:30:00",
    "input_datetime.chores_reminder_evening_time": "16:45:00",
}


def _passes(trigger_id, states):
    states = {**SET_TIMES, **states}
    return all(_condition_passes(c, trigger_id, states) for c in AUTO["conditions"])


def test_modern_syntax():
    assert {"triggers", "conditions", "actions"} <= AUTO.keys()
    assert not {"trigger", "condition", "action"} & AUTO.keys()
    assert all(t["trigger"] == "time" for t in AUTO["triggers"])
    for a in AUTO["actions"]:
        assert "service" not in a and "entity_id" not in a


def test_triggers_read_helpers():
    at = {t["id"]: t["at"] for t in AUTO["triggers"]}
    assert at == {
        "morning": "input_datetime.chores_reminder_morning_time",
        "evening": "input_datetime.chores_reminder_evening_time",
    }
    for key in ("chores_reminder_morning_time", "chores_reminder_evening_time"):
        assert key in PKG["input_datetime"]


def test_no_clock_literals_or_initial():
    # 00:00:00 is the unset-helper sentinel, not a schedule
    assert not CLOCK.search(FILE.read_text().replace("00:00:00", ""))
    for helper in PKG["input_datetime"].values():
        assert "initial" not in helper
        assert helper["has_time"] is True and helper["has_date"] is False


@pytest.mark.parametrize(
    "trigger_id, sleeping, expected",
    [
        ("morning", "off", True),
        ("morning", "on", False),
        ("evening", "off", True),
        ("evening", "on", True),
    ],
)
def test_kids_sleeping_gates_morning_only(trigger_id, sleeping, expected):
    states = {"input_boolean.house_occupied": "on", "binary_sensor.kids_sleeping": sleeping}
    assert _passes(trigger_id, states) is expected


@pytest.mark.parametrize("trigger_id", ["morning", "evening"])
def test_house_empty_skips(trigger_id):
    states = {"input_boolean.house_occupied": "off", "binary_sensor.kids_sleeping": "off"}
    assert not _passes(trigger_id, states)


@pytest.mark.parametrize("trigger_id", ["morning", "evening"])
def test_unset_time_skips(trigger_id):
    helper = f"input_datetime.chores_reminder_{trigger_id}_time"
    states = {
        "input_boolean.house_occupied": "on",
        "binary_sensor.kids_sleeping": "off",
        helper: "00:00:00",
    }
    assert not _passes(trigger_id, states)


def test_messages_render_per_trigger():
    speech = _action("script.voice_announcement")["data"]["speech_message"]
    push = _action("script.general_notification")["data"]["message"]
    for _ in range(20):
        assert "board" in _render(speech, "morning")
        assert "points" in _render(speech, "evening")
    assert "board" in _render(push, "morning")
    assert "points" in _render(push, "evening")


def test_push_is_passive_and_tagged():
    data = _action("script.general_notification")["data"]
    assert data["devices"] == "all"
    assert data["priority"] == "passive"
    assert data["tag"] == "chores-reminder"
    assert data["url"] == "/dashboard-kohbo/chores"


def test_sound_exists():
    voice = yaml.safe_load(VOICE.read_text())
    script = next(iter(voice["script"].values()))
    options = script["fields"]["sound"]["selector"]["select"]["options"]
    assert _action("script.voice_announcement")["data"]["sound"] in options

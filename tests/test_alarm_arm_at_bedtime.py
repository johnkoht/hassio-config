"""Alarm - Arm at Bedtime: immediate from 22:00, 5 min hold before that."""
from datetime import datetime
from pathlib import Path

import yaml
from jinja2 import Environment

REPO = Path(__file__).resolve().parent.parent
FILE = REPO / "packages/security/alarm/alarm_arm_at_bedtime.yaml"


def _auto():
    return yaml.safe_load(FILE.read_text())["automation"][0]


def _gate():
    return next(c for c in _auto()["conditions"] if c.get("condition") == "template")


def _render(trigger_id, hour):
    env = Environment()
    env.filters["as_local"] = lambda d: d
    tpl = env.from_string(_gate()["value_template"])
    trig = {"id": trigger_id, "to_state": {"last_changed": datetime(2026, 12, 12, hour, 30)}}
    return tpl.render(trigger=trig).strip() == "True"


def test_bedtime_before_22_waits_for_the_hold():
    # 2026-12-12 21:04: a false bedtime armed at once and was undone 23 s later.
    for hour in (19, 20, 21):
        assert not _render("now", hour)
        assert _render("held", hour)


def test_bedtime_from_22_arms_at_once_only():
    for hour in (22, 23, 0, 4):
        assert _render("now", hour)
        assert not _render("held", hour)

"""Regression: the nightly vacuum snooze delays the clean and re-runs it when it ends."""
from datetime import datetime
from pathlib import Path

import yaml
from jinja2 import Environment

from conftest import HomeAssistantLoader

PKG = Path(__file__).resolve().parent.parent / "packages/vacuums/main_level"
SNOOZED_UNTIL = "input_datetime.main_level_vacuum_snoozed_until"
NOW = 1_765_000_000  # a fixed epoch second


def load(name):
    return yaml.load((PKG / name).read_text(), Loader=HomeAssistantLoader)


def render(tmpl, snoozed_ts, **ctx):
    env = Environment()
    env.globals["now"] = lambda: datetime.fromtimestamp(NOW)
    env.globals["state_attr"] = lambda e, a: snoozed_ts if (e, a) == (SNOOZED_UNTIL, "timestamp") else None
    return env.from_string(tmpl).render(**ctx).strip()


def nightly():
    return load("main_level_vacuum_nightly_cleaning.yaml")["automation"][0]


def snooze_gate():
    conds = [c for c in nightly()["conditions"] if SNOOZED_UNTIL in str(c.get("value_template", ""))]
    assert len(conds) == 1
    return conds[0]["value_template"]


def test_nightly_reruns_when_snooze_ends():
    assert {"trigger": "time", "at": SNOOZED_UNTIL} in nightly()["triggers"]


def test_nightly_blocked_while_snoozed():
    assert render(snooze_gate(), NOW + 600) == "False"
    assert render(snooze_gate(), NOW) == "True"
    assert render(snooze_gate(), NOW - 600) == "True"
    # Never set: HA reports no timestamp until first use
    assert render(snooze_gate(), None) == "True"


def snooze_timestamp(current, minutes):
    seq = load("main_level_vacuum_snooze.yaml")["script"]["main_level_vacuum_snooze"]["sequence"]
    tmpl = seq[0]["data"]["timestamp"]
    return int(render(tmpl, current, minutes=minutes))


def test_snooze_starts_from_now():
    assert snooze_timestamp(NOW - 3600, 30) == (NOW + 1800) // 60 * 60


def test_snooze_extends_an_active_snooze():
    active = NOW + 1200
    assert snooze_timestamp(active, 60) == (active + 3600) // 60 * 60


def test_snooze_docks_a_running_vacuum():
    seq = load("main_level_vacuum_snooze.yaml")["script"]["main_level_vacuum_snooze"]["sequence"]
    assert "vacuum.return_to_base" in str(seq)


def test_snooze_helper_restores_across_restart():
    helper = load("main_level_vacuum_snooze.yaml")["input_datetime"]["main_level_vacuum_snoozed_until"]
    assert "initial" not in helper
    assert helper["has_date"] and helper["has_time"]

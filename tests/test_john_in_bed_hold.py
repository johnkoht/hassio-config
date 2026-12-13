"""John in bed: a 15 s hold on the Bayesian sensor, still gated to bedtime hours."""
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
FILE = REPO / "packages/people/john/sleep/john_in_bed.yaml"


def _auto():
    return yaml.safe_load(FILE.read_text())["automation"][0]


def test_bayesian_trigger_holds_15_seconds():
    trig = next(t for t in _auto()["triggers"] if t.get("entity_id") == "binary_sensor.john_in_bed")
    assert trig["to"] == "on" and trig["for"] == {"seconds": 15}


def _held(seconds_on):
    from datetime import datetime, timedelta
    from types import SimpleNamespace
    from jinja2 import Environment
    tpl = next(c for c in _auto()["conditions"] if c.get("condition") == "template")
    now = datetime(2026, 12, 12, 21, 4, 30)
    states = SimpleNamespace(binary_sensor=SimpleNamespace(
        john_in_bed=SimpleNamespace(last_changed=now - timedelta(seconds=seconds_on))))
    out = Environment().from_string(tpl["value_template"]).render(
        now=lambda: now, states=states, timedelta=timedelta)
    return out.strip() == "True"


def test_sleep_state_triggers_also_need_the_15_second_hold():
    # 2026-12-12: "Just Laid Down" fired in the same second as a 3 s Bayesian
    # blip (someone else on John's side) and skipped the trigger's hold.
    assert not _held(3)
    assert _held(15)
    assert _held(20)


def test_still_gated_to_bedtime_and_in_bed():
    conds = _auto()["conditions"]
    assert {"condition": "state", "entity_id": "binary_sensor.bedtime", "state": "on"} in conds
    assert {"condition": "state", "entity_id": "binary_sensor.john_in_bed", "state": "on"} in conds

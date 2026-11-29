"""John in bed: a 5 s hold on the Bayesian sensor, still gated to bedtime hours."""
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
FILE = REPO / "packages/people/john/sleep/john_in_bed.yaml"


def _auto():
    return yaml.safe_load(FILE.read_text())["automation"][0]


def test_bayesian_trigger_holds_5_seconds():
    trig = next(t for t in _auto()["triggers"] if t.get("entity_id") == "binary_sensor.john_in_bed")
    assert trig["to"] == "on" and trig["for"] == {"seconds": 5}


def test_still_gated_to_bedtime_and_in_bed():
    conds = _auto()["conditions"]
    assert {"condition": "state", "entity_id": "binary_sensor.bedtime", "state": "on"} in conds
    assert {"condition": "state", "entity_id": "binary_sensor.john_in_bed", "state": "on"} in conds

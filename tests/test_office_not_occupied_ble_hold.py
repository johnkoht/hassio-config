"""Office not occupied: BLE in the office holds the room unless the house goes empty."""
from pathlib import Path

import jinja2
import yaml

REPO = Path(__file__).resolve().parent.parent
FILE = REPO / "packages/office/modes/office_not_occupied.yaml"


def _auto():
    return yaml.safe_load(FILE.read_text())["automation"][0]


def _ble_gate():
    return next(c for c in _auto()["conditions"] if c.get("alias") == "BLE places nobody in the office")


class _S:
    def __init__(self, state):
        self.state = state


def _render(rooms):
    tpl = next(c for c in _ble_gate()["conditions"] if c["condition"] == "template")["value_template"]
    out = jinja2.Environment().from_string(tpl).render(
        expand=lambda g: [_S(r) for r in rooms] if g == "group.room_presence_devices" else [])
    return out.strip() == "True"


def test_ble_in_office_blocks_unoccupied():
    assert not _render(["office", "kitchen", "not_home"])


def test_nobody_in_office_lets_it_clear():
    assert _render(["foyer", "kitchen", "not_home"])
    assert _render([])


def test_house_going_empty_bypasses_ble():
    gate = _ble_gate()
    assert gate["condition"] == "or"
    assert {"condition": "trigger", "id": "house_unoccupied"} in gate["conditions"]
    trig = next(t for t in _auto()["triggers"] if t.get("id") == "house_unoccupied")
    assert trig["entity_id"] == "input_boolean.house_occupied" and trig["to"] == "off"


def test_bayesian_gate_still_present():
    assert {"condition": "state", "entity_id": "binary_sensor.office_presence", "state": "off"} in _auto()["conditions"]

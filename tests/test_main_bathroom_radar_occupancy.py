"""Main bathroom occupancy honours the radar presence sensor.

On 12-16 the motion sensor's occupancy went off while the radar still saw
someone, and the room was cleared. Radar on must hold the room, and radar
alone must be able to mark it occupied.
"""
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
MODE = REPO / "packages/main_bathroom/mode"
RADAR = "binary_sensor.main_bathroom_presence_sensor_radar_target"


def _auto(name):
    return yaml.safe_load((MODE / f"{name}.yaml").read_text())["automation"][0]


def _passes(cond, states):
    """Evaluate the state/or conditions these automations use."""
    if cond["condition"] == "state":
        return states.get(cond["entity_id"]) == cond["state"]
    if cond["condition"] == "or":
        return any(_passes(c, states) for c in cond["conditions"] if c["condition"] != "template")
    return True  # BLE templates: treated as "nobody seen" (not modelled)


def _gates(name, states):
    return all(_passes(c, states) for c in _auto(name)["conditions"])


BASE = {
    "input_boolean.house_occupied": "on",
    "input_boolean.main_bathroom_shower_occupied": "off",
    "binary_sensor.main_bathroom_motion_sensor_occupancy": "off",
}


def test_radar_on_blocks_not_occupied():
    states = {**BASE, "input_boolean.main_bathroom_occupied": "on", RADAR: "on"}
    assert not _gates("main_bathroom_not_occupied", states)


def test_radar_off_lets_room_clear():
    states = {**BASE, "input_boolean.main_bathroom_occupied": "on", RADAR: "off"}
    assert _gates("main_bathroom_not_occupied", states)


def test_radar_alone_marks_occupied():
    states = {**BASE, "input_boolean.main_bathroom_occupied": "off", RADAR: "on"}
    assert _gates("main_bathroom_occupied", states)


def test_nothing_detected_does_not_mark_occupied():
    states = {**BASE, "input_boolean.main_bathroom_occupied": "off", RADAR: "off"}
    assert not _gates("main_bathroom_occupied", states)

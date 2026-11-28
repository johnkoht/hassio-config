"""Nest not heating alert: structure and the trigger template, rendered from the YAML."""
from pathlib import Path

import jinja2
import yaml

REPO = Path(__file__).resolve().parent.parent
FILE = REPO / "packages/climate/climate_nest_not_heating_alert.yaml"
FLOORS = {
    "main_floor": ("climate.nest_main_floor", "main_floor_thermostat"),
    "second_floor": ("climate.nest_2nd_floor", "upper_floor_thermostat"),
}
GOOD = {"state": "heat", "preset_mode": "none", "hvac_action": "idle",
        "temperature": 74, "current_temperature": 69}


def _auto():
    return yaml.safe_load(FILE.read_text())["automation"][0]


def _trigger(tid):
    return next(t for t in _auto()["triggers"] if t["id"] == tid)


def _render(tid, **over):
    entity = FLOORS[tid][0]
    d = {k: v for k, v in {**GOOD, **over}.items() if v != "MISSING"}
    attrs = {k: v for k, v in d.items() if k != "state"}
    out = jinja2.Environment().from_string(_trigger(tid)["value_template"]).render(
        states=lambda e: d.get("state") if e == entity else None,
        is_state=lambda e, s: e == entity and d.get("state") == s,
        state_attr=lambda e, a: attrs.get(a) if e == entity else None,
    )
    return out.strip() == "True"


def test_both_floors_hold_30_minutes():
    assert len(_auto()["triggers"]) == 2
    for tid, (entity, _) in FLOORS.items():
        t = _trigger(tid)
        assert t["trigger"] == "template" and entity in t["value_template"]
        assert t["for"] == {"minutes": 30}


def test_shape_and_no_automation_gate():
    auto = _auto()
    assert auto["id"] == "climate_nest_not_heating_alert"
    assert auto["mode"] == "queued" and auto["initial_state"] is True
    assert not auto.get("conditions")
    assert "climate_automations" not in FILE.read_text()
    assert "eco" in _trigger("main_floor")["value_template"]


def test_notification_is_time_sensitive_and_urls_match_floors():
    data = _auto()["actions"][-1]["data"]
    assert data["priority"] == "time-sensitive" and data["devices"] == "jk"
    assert data["title"] == "Nest not heating"
    main = "if main\n" in data["url"] or "if main " in data["url"]
    assert main
    assert data["url"].index("#main_floor_thermostat") < data["url"].index("if main")
    assert data["url"].index("else") < data["url"].index("#upper_floor_thermostat")


def test_fires_when_idle_and_cold():
    for tid in FLOORS:
        assert _render(tid)
        assert _render(tid, current_temperature=72)  # exactly 2 below


def test_does_not_fire_otherwise():
    for tid in FLOORS:
        assert not _render(tid, hvac_action="heating")
        assert not _render(tid, preset_mode="eco")
        assert not _render(tid, current_temperature=73)
        assert not _render(tid, temperature=None)
        assert not _render(tid, current_temperature="MISSING")
        assert not _render(tid, state="off")

"""Regression: walking into the laundry room while the lights fade off relights them to 100%.

The Inovelli fades off in hardware. Motion mid-fade turned it back on at the
faded level, its own ramp reports then set the manual latch, and a stale lux
reading from the lights could block the turn-on altogether.
"""
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import yaml
from jinja2 import Environment

from conftest import HomeAssistantLoader

LIGHTS = Path(__file__).resolve().parent.parent / "packages/laundry/lights"
OFF = "automation.laundry_room_lights_off"
ON = "automation.laundry_room_lights_motion_on"
T0 = datetime(2026, 12, 5, 14, 34, 39)


def auto(name):
    return yaml.load((LIGHTS / f"{name}.yaml").read_text(), Loader=HomeAssistantLoader)["automation"][0]


def render(tmpl, last_triggered, now=T0, **ctx):
    env = Environment()
    env.globals["now"] = lambda: now
    env.globals["state_attr"] = lambda e, a: last_triggered.get(e) if a == "last_triggered" else None
    return env.from_string(tmpl).render(**ctx).strip() == "True"


def manual_change_passes(trigger, last_triggered, now):
    return all(render(c["value_template"], last_triggered, now, trigger=trigger)
               for c in auto("laundry_room_lights_manual_change")["conditions"]
               if c["condition"] == "template")


def ctx(id_, parent=None, user=None):
    return SimpleNamespace(id=id_, parent_id=parent, user_id=user)


def st(state, c, t):
    return SimpleNamespace(state=state, context=c, last_updated=t)


def ramp_report(at):
    # Device report with a fresh, parentless context (episode 12-05 20:34:46 UTC)
    return SimpleNamespace(id="brightness",
                           from_state=st("on", ctx("a"), at - timedelta(seconds=2)),
                           to_state=st("on", ctx("b"), at))


def test_ramp_reports_after_motion_on_do_not_latch():
    at = T0 + timedelta(seconds=7)
    assert not manual_change_passes(ramp_report(at), {ON: T0}, at)


def test_ramp_reports_after_lights_off_do_not_latch():
    at = T0 + timedelta(seconds=5)
    assert not manual_change_passes(ramp_report(at), {OFF: T0}, at)


def test_paddle_dimming_later_still_latches():
    at = T0 + timedelta(seconds=60)
    assert manual_change_passes(ramp_report(at), {ON: T0, OFF: T0}, at)


def test_motion_on_relights_to_full_brightness():
    acts = auto("laundry_room_lights_motion_on")["actions"]
    on = next(a for a in acts if a["action"] == "light.turn_on")
    assert on["data"]["brightness_pct"] == 100


def lux_gate():
    conds = auto("laundry_room_lights_motion_on")["conditions"]
    gate = next(c for c in conds if c["condition"] == "or" and "illuminance" in str(c))
    assert gate["conditions"][0] == {"condition": "numeric_state",
                                    "entity_id": "sensor.laundry_room_motion_sensor_illuminance",
                                    "below": 40}
    return gate["conditions"][1]["value_template"]


def test_stale_lux_skipped_right_after_vacancy_off():
    assert render(lux_gate(), {OFF: T0 - timedelta(seconds=30)})


def test_lux_still_matters_once_the_off_is_old():
    assert not render(lux_gate(), {OFF: T0 - timedelta(minutes=10)})
    assert not render(lux_gate(), {})

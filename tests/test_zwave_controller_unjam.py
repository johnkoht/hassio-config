"""Z-Wave unjam: ping a jammed controller, at most twice, before the offline alert."""
from pathlib import Path

import jinja2
import pytest
import yaml

ALERTS = Path(__file__).resolve().parent.parent / "packages/system/alerts"
STATUS = "sensor.home_assistant_connect_zwa_2_status"


def automation(name):
    return yaml.safe_load((ALERTS / name).read_text())["automation"][0]


UNJAM = automation("zwave_controller_unjam.yaml")
(REPEAT,) = [a["repeat"] for a in UNJAM["actions"]]
PING, WAIT = REPEAT["sequence"]


def render(source, status, index=1):
    env = jinja2.Environment()
    env.globals["is_state"] = lambda entity, state: entity == STATUS and status == state
    return env.from_string(source).render(repeat={"index": index}) == "True"


def test_runs_only_when_jammed():
    """Unavailable or unresponsive needs a person, not a ping."""
    (trigger,) = UNJAM["triggers"]
    assert trigger["entity_id"] == STATUS
    assert trigger["to"] == "jammed"


def test_pings_one_device_and_survives_a_failed_ping():
    assert PING["action"] == "button.press"
    assert PING["target"] == {"entity_id": "button.range_extender_7_ping"}
    assert PING["continue_on_error"] is True


@pytest.mark.parametrize("status,index,stop", [
    ("ready", 1, True),
    ("jammed", 1, False),
    ("jammed", 2, True),
])
def test_stops_when_clear_or_after_two_pings(status, index, stop):
    (until,) = REPEAT["until"]
    assert render(until["value_template"], status, index) is stop


@pytest.mark.parametrize("status,done", [("jammed", False), ("ready", True)])
def test_waits_for_the_jam_to_clear(status, done):
    assert render(WAIT["wait_template"], status) is done


def test_finishes_before_the_offline_alert():
    offline = next(t for t in automation("zwave_controller_offline.yaml")["triggers"]
                   if t["trigger"] == "state")
    start = UNJAM["triggers"][0]["for"]["seconds"]
    assert start + 2 * WAIT["timeout"]["seconds"] < offline["for"]["minutes"] * 60

"""Arming locks both doors; temporary 21:00 kitchen and family room vacuum."""
import re
from pathlib import Path

import pytest
import yaml
from jinja2 import Environment

REPO = Path(__file__).resolve().parent.parent
LOCKS = REPO / "packages/security/alarm/alarm_lock_doors_when_armed.yaml"
VACUUM = REPO / "packages/vacuums/main_level/main_level_vacuum_nine_pm_temp.yaml"
CLEAN_SCRIPT = REPO / "packages/vacuums/main_level/main_level_vacuum_clean_script.yaml"


def auto(path):
    return yaml.safe_load(path.read_text())["automation"][0]


def walk(node):
    yield node
    if isinstance(node, dict):
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def pushes(node):
    return [n for n in walk(node)
            if isinstance(n, dict) and n.get("action") == "script.general_notification"]


def branches():
    a = auto(LOCKS)
    assert len(a["actions"]) == 1
    par = a["actions"][0]["parallel"]
    assert len(par) == 2
    return {re.search(r"lock\.\w+", b["if"][0]["value_template"]).group(): b for b in par}


# --- Lock on arming ---------------------------------------------------------

def test_lock_id_matches_filename():
    assert auto(LOCKS)["id"] == LOCKS.stem


def test_lock_trigger_is_alarmo_arming_not_restore():
    (t,) = auto(LOCKS)["triggers"]
    assert t["trigger"] == "state"
    assert t["entity_id"] == "alarm_control_panel.alarmo"
    assert sorted(t["to"]) == ["armed_away", "armed_home"]
    assert sorted(t["not_from"]) == ["unavailable", "unknown"]


def test_one_parallel_branch_per_door():
    assert set(branches()) == {"lock.front_door", "lock.garage_entry_door"}


@pytest.mark.parametrize("lock", ["lock.front_door", "lock.garage_entry_door"])
@pytest.mark.parametrize("state,acts", [
    ("locked", False), ("unlocked", True), ("jammed", True),
    ("unavailable", True), ("unknown", True)])
def test_acts_on_anything_but_locked(lock, state, acts):
    template = branches()[lock]["if"][0]["value_template"]
    out = Environment().from_string(template).render(
        is_state=lambda e, s: e == lock and s == state)
    assert (out == "True") is acts


def test_front_door_locks_only_when_closed_else_pushes():
    inner = branches()["lock.front_door"]["then"][0]
    cond = inner["if"][0]
    assert (cond["entity_id"], cond["state"]) == ("binary_sensor.front_door", "off")
    assert inner["then"] == [{"action": "script.front_door_lock_with_retry"}]
    (push,) = pushes(inner["else"])
    assert push["data"]["priority"] == "time-sensitive"
    assert "open" in push["data"]["message"]


def test_garage_door_locks_only_when_closed_waits_and_pushes_on_failure():
    inner = branches()["lock.garage_entry_door"]["then"][0]
    cond = inner["if"][0]
    assert (cond["entity_id"], cond["state"]) == ("binary_sensor.interior_garage_door", "off")
    lock, wait, check = inner["then"]
    assert lock["action"] == "lock.lock"
    assert lock["target"]["entity_id"] == "lock.garage_entry_door"
    assert lock["continue_on_error"] is True
    assert "lock.garage_entry_door" in wait["wait_template"]
    assert wait["timeout"] == {"seconds": 45}
    assert wait["continue_on_timeout"] is True
    assert "not is_state('lock.garage_entry_door', 'locked')" in check["if"][0]["value_template"]
    assert [p["data"]["priority"] for p in pushes(check)] == ["time-sensitive"]
    (open_push,) = pushes(inner["else"])
    assert open_push["data"]["priority"] == "time-sensitive"
    assert "open" in open_push["data"]["message"]


def test_every_push_goes_to_john():
    for p in pushes(auto(LOCKS)):
        assert p["data"]["devices"] == "jk"


def test_arming_never_unlocks():
    assert "lock.unlock" not in LOCKS.read_text()


# --- Temporary 21:00 vacuum -------------------------------------------------

def test_vacuum_id_matches_filename():
    assert auto(VACUUM)["id"] == VACUUM.stem


def test_vacuum_triggers_at_21_and_when_snooze_ends():
    t = auto(VACUUM)["triggers"]
    assert [x["at"] for x in t] == ["21:00:00", "input_datetime.main_level_vacuum_snoozed_until"]


def test_vacuum_conditions():
    c = auto(VACUUM)["conditions"]
    window = [x for x in c if x["condition"] == "time"]
    assert window == [{"condition": "time", "after": "21:00:00", "before": "23:00:00"}]
    states = {x["entity_id"]: x["state"] for x in c if x["condition"] == "state"}
    assert states == {"input_boolean.main_level_vacuum_skip_tonight": "off",
                      "input_boolean.entertainment_mode": "off"}
    (snooze,) = [x for x in c if x["condition"] == "template"]
    assert "main_level_vacuum_snoozed_until" in snooze["value_template"]


def test_vacuum_cleans_kitchen_and_family_room_only():
    (act,) = auto(VACUUM)["actions"]
    assert act["action"] == "script.main_level_vacuum_clean_selected_rooms"
    assert act["data"]["rooms"] == ["kitchen", "family_room"]
    room_map = yaml.safe_load(CLEAN_SCRIPT.read_text())["script"][
        "main_level_vacuum_clean_selected_rooms"]["variables"]["room_map"]
    assert {"kitchen", "family_room"} <= set(room_map)


def test_vacuum_header_marks_it_temporary():
    head = VACUUM.read_text().split("automation:")[0]
    assert "TEMPORARY" in head
    assert "Nightly Cleaning back on" in head


def test_no_initial_state_on_new_automations():
    for path in (LOCKS, VACUUM):
        assert "initial_state" not in auto(path)

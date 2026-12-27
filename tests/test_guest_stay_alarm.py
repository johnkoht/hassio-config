"""Guest stay alarm: guests-only bedtime, Vivint panel sync, alerts, Christmas 22:00."""
import re
from pathlib import Path

import pytest
import yaml
from jinja2 import Environment

REPO = Path(__file__).resolve().parent.parent
ALARM = REPO / "packages/security/alarm"
GOOD_NIGHT = REPO / "packages/house/bedtime_mode/house_good_night.yaml"
GUESTS_ON = REPO / "packages/house/bedtime_mode/bedtime_mode_guests_on.yaml"
XMAS_OFF = REPO / "packages/holidays/christmas/lights/christmas_lights_off_at_ten.yaml"
SYNC_TO = ALARM / "alarm_panel_sync_to_alarmo.yaml"
SYNC_FROM = ALARM / "alarm_panel_sync_from_alarmo.yaml"
NIGHT = ALARM / "alarm_guests_not_armed_at_night.yaml"
MORNING = ALARM / "alarm_guests_still_armed_in_morning.yaml"
NEW_FILES = [GOOD_NIGHT, GUESTS_ON, XMAS_OFF, SYNC_TO, SYNC_FROM, NIGHT, MORNING]


class _Loader(yaml.SafeLoader):
    pass


for _tag in ("!include", "!secret", "!include_dir_named", "!include_dir_list",
             "!include_dir_merge_list", "!include_dir_merge_named", "!input"):
    _Loader.add_constructor(
        _tag, lambda loader, node, t=_tag: f"{t} {loader.construct_scalar(node)}")


def load(path):
    return yaml.load(path.read_text(), Loader=_Loader)


def auto(path):
    return load(path)["automation"][0]


def walk(node):
    """Yield every dict and list element in a nested structure."""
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


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def template_conditions(a):
    return [c["value_template"] for c in a["conditions"] if c.get("condition") == "template"]


def render(template, states=None, now=None, trigger=None):
    states = states or {}
    env = Environment()
    env.globals["states"] = lambda e: states.get(e, "unknown")
    env.globals["is_state"] = lambda e, s: states.get(e, "unknown") == s
    env.globals["now"] = lambda: now
    return env.from_string(template).render(trigger=trigger or {}).strip()


# ---- Task 1
def test_arm_home_script_push_defaults_are_unchanged():
    script = load(ALARM / "alarm_arm_home_script.yaml")["script"]["alarm_arm_home"]
    assert set(script["fields"]) == {"priority", "message"}
    assert not any(f.get("required") for f in script["fields"].values())
    (push,) = pushes(script["sequence"])
    data = push["data"]
    assert render(data["message"]) == "Home is armed stay!"
    assert render(data["priority"]) == "passive"
    # explicit values replace the defaults, still one push
    env = Environment()
    assert env.from_string(data["priority"]).render(priority="time-sensitive") == "time-sensitive"
    assert env.from_string(data["message"]).render(message="Hi") == "Hi"


def test_existing_arm_home_callers_pass_no_data():
    for p in (REPO / "packages").rglob("*.yaml"):
        text = p.read_text()
        if "script.alarm_arm_home" not in text or p in (SYNC_TO, GOOD_NIGHT):
            continue
        for m in re.finditer(r"action: script\.alarm_arm_home\n(\s+data:)?", text):
            assert not m.group(1), f"{p} passes data to alarm_arm_home"


# ---- Task 2
def test_good_night_first_step_is_the_time_window_and_refuses_with_one_passive_push():
    script = load(GOOD_NIGHT)["script"]["house_good_night"]
    assert script["mode"] == "single"
    first = script["sequence"][0]
    cond = first["if"][0]
    assert cond["condition"] == "not"
    time_cond = cond["conditions"][0]
    assert (time_cond["condition"], time_cond["after"], time_cond["before"]) == (
        "time", "19:00:00", "05:00:00")
    (push,) = pushes(first["then"])
    assert push["data"]["priority"] == "passive"
    assert "stop" in first["then"][-1]
    assert not pushes(first.get("else", []))


def test_good_night_arms_only_from_disarmed_with_one_time_sensitive_push_then_bedtime():
    seq = load(GOOD_NIGHT)["script"]["house_good_night"]["sequence"]
    arm = seq[1]
    assert arm["if"][0]["entity_id"] == "alarm_control_panel.alarmo"
    assert arm["if"][0]["state"] == "disarmed"
    (call,) = arm["then"]
    assert call["action"] == "script.alarm_arm_home"
    assert call["data"]["priority"] == "time-sensitive"
    assert "reason" in call["data"]["message"]
    assert seq[2]["action"] == "input_boolean.turn_on"
    assert seq[2]["target"]["entity_id"] == "input_boolean.bedtime"
    assert len(seq) == 3


def test_guests_on_automation_fires_2359_for_guests_only_with_bedtime_off():
    a = auto(GUESTS_ON)
    assert a["triggers"] == [{"trigger": "time", "at": "23:59:00"}]
    assert any(c.get("entity_id") == "input_boolean.bedtime" and c.get("state") == "off"
               for c in a["conditions"])
    assert len(template_conditions(a)) == 1
    (act,) = a["actions"]
    assert act["action"] == "script.house_good_night"
    assert act["data"] == {"reason": "23:59 guest bedtime"}


# ---- Task 3
def test_arm_if_john_away_requires_cristina_home():
    autos = load(ALARM / "alarm_arm_if_john_away.yaml")["automation"]
    first = autos[0]
    assert any(c.get("entity_id") == "input_boolean.cristina_home" and c.get("state") == "on"
               for c in first["conditions"])
    for other in autos[1:]:
        assert not any(c.get("entity_id") == "input_boolean.cristina_home"
                       for c in other.get("conditions", []))


# ---- Only guests home (shared)
ONLY_GUESTS_FILES = [GUESTS_ON, NIGHT, MORNING]


def guests_template(path):
    return norm(template_conditions(auto(path))[0])


def test_only_guests_home_template_identical_everywhere():
    templates = {guests_template(p) for p in ONLY_GUESTS_FILES}
    assert len(templates) == 1


@pytest.mark.parametrize("states,expected", [
    ({"input_boolean.house_occupied": "on", "person.john_koht": "not_home",
      "person.cristina_falbo": "not_home"}, "True"),
    ({"input_boolean.house_occupied": "on", "person.john_koht": "home",
      "person.cristina_falbo": "not_home"}, "False"),
    ({"input_boolean.house_occupied": "on", "person.john_koht": "not_home",
      "person.cristina_falbo": "home"}, "False"),
    ({"input_boolean.house_occupied": "on", "person.john_koht": "unavailable",
      "person.cristina_falbo": "not_home"}, "False"),
    ({"input_boolean.house_occupied": "off", "person.john_koht": "not_home",
      "person.cristina_falbo": "not_home"}, "False"),
])
def test_only_guests_home_renders(states, expected):
    assert render(guests_template(GUESTS_ON), states) == expected


# ---- Task 4
def test_sync_to_alarmo_triggers_exact():
    (t,) = auto(SYNC_TO)["triggers"]
    assert t["entity_id"] == "alarm_control_panel.kohbo"
    assert t["to"] == ["armed_home", "armed_away", "disarmed"]
    assert t["not_from"] == ["unknown", "unavailable"]


class _Now:
    def __init__(self, ts):
        self._ts = ts

    def timestamp(self):
        return self._ts


ALARMO, PANEL = "alarm_control_panel.alarmo", "alarm_control_panel.kohbo"
HELPER = "input_text.alarm_panel_sync_last"


def ha(template, states, ts, **variables):
    env = Environment()
    env.globals["states"] = lambda e: states[e]
    env.globals["now"] = lambda: _Now(ts)
    env.filters["float"] = lambda v, d=0: _float(v, d)
    return env.from_string(template).render(**variables).strip()


def _float(v, d):
    try:
        return float(v)
    except ValueError:
        return d


class Sim:
    """Runs the real templates of both syncs; the test delivers the panel's late echoes."""

    def __init__(self, state="disarmed"):
        self.s = {ALARMO: state, PANEL: state, HELPER: ""}
        self.sent = []

    def sync_from(self, ts):
        a = auto(SYNC_FROM)
        v = {"target_state": ha(a["variables"]["target_state"], self.s, ts)}
        if all(ha(c["value_template"], self.s, ts, **v) == "True" for c in a["conditions"]):
            self.s[HELPER] = ha(a["actions"][0]["data"]["value"], self.s, ts, **v)
            self.sent.append(v["target_state"])

    def alarmo(self, state, ts):
        self.s[ALARMO] = state
        self.sync_from(ts)

    def panel(self, state, ts):
        """The panel reports a state, from a keypad press or as an echo."""
        self.s[PANEL] = state
        v = {"trigger": {"to_state": {"state": state}}}
        for step in auto(SYNC_TO)["actions"]:
            if "variables" in step:
                for k, t in step["variables"].items():
                    v[k] = ha(t, self.s, ts, **v)
            elif "if" in step:
                if ha(step["if"][0]["value_template"], self.s, ts, **v) == "True":
                    self.s[HELPER] = ha(step["then"][0]["data"]["value"], self.s, ts, **v)
                    assert "stop" in step["then"][1]
                    return
            elif step.get("condition") == "template":
                if ha(step["value_template"], self.s, ts, **v) != "True":
                    return
            elif step.get("action") == "input_text.set_value":
                self.s[HELPER] = step["data"]["value"]
        self.alarmo(state, ts)


@pytest.mark.parametrize("stored,to_state,ts,acts", [
    ("armed_home|1000", "armed_home", 1030, False),
    ("armed_home|1000", "disarmed", 1030, True),
    ("armed_home|1000", "armed_home", 1061, True),
    ("armed_home|1005;disarmed|1000", "disarmed", 1030, False),
    ("armed_home|1005;disarmed|1000", "disarmed", 1061, True),
    ("", "armed_home", 1030, True),
    ("unknown", "armed_home", 1030, True),
    ("garbage", "armed_home", 1030, True),
    ("armed_home|abc", "armed_home", 1030, True),
])
def test_echo_guard(stored, to_state, ts, acts):
    sim = Sim("armed_home" if to_state == "disarmed" else "disarmed")
    sim.s[HELPER] = stored
    sim.panel(to_state, ts)
    assert (sim.s[ALARMO] == to_state) is acts


def test_pin_counts_right_after_a_disarm_and_rearm():
    """Review finding: the used-up disarm echo must not swallow a real PIN."""
    sim = Sim("armed_home")
    sim.alarmo("disarmed", 1000)
    sim.panel("disarmed", 1003)
    sim.alarmo("armed_home", 1010)
    sim.panel("armed_home", 1013)
    assert sim.s[HELPER] == ""
    sim.panel("disarmed", 1020)
    assert sim.s[ALARMO] == "disarmed"


def test_three_quick_commands_and_their_late_echoes():
    sim = Sim()
    for i, state in enumerate(("armed_home", "armed_away", "disarmed")):
        sim.alarmo(state, 1000 + i)
    for i, state in enumerate(("armed_home", "armed_away", "disarmed")):
        sim.panel(state, 1010 + i)
        assert sim.s[ALARMO] == "disarmed"
    assert sim.s[HELPER] == ""


@pytest.mark.parametrize("alarmo", ["armed_home", "disarmed"])
def test_alarmo_wins_when_the_panel_returns_from_an_outage(alarmo):
    sim = Sim()
    sim.s[PANEL] = "unavailable"
    sim.alarmo(alarmo, 1000)
    assert sim.sent == []
    sim.s[PANEL] = "disarmed" if alarmo == "armed_home" else "armed_home"
    sim.sync_from(1100)
    assert sim.sent == [alarmo]


@pytest.mark.parametrize("alarmo", ["pending", "arming", "triggered", "unavailable"])
def test_transitional_alarmo_states_are_never_sent(alarmo):
    sim = Sim()
    sim.s[ALARMO] = alarmo
    sim.sync_from(1000)
    assert sim.sent == []


def test_panel_press_mirrors_without_echoing_back():
    sim = Sim()
    sim.panel("armed_home", 1000)
    assert sim.s[ALARMO] == "armed_home" and sim.sent == []
    sim.panel("disarmed", 1010)
    assert sim.s[ALARMO] == "disarmed" and sim.sent == []


def test_auto_arm_then_keypad_disarm_and_rearm_within_a_minute_all_count():
    sim = Sim()
    sim.alarmo("armed_home", 1000)
    sim.panel("armed_home", 1003)  # echo
    sim.panel("disarmed", 1010)
    assert sim.s[ALARMO] == "disarmed"
    sim.panel("armed_home", 1020)
    assert sim.s[ALARMO] == "armed_home"


def test_late_disarm_echo_does_not_disarm_a_rearmed_house():
    sim = Sim("armed_home")
    sim.alarmo("disarmed", 1000)
    sim.alarmo("armed_home", 1002)  # the panel still shows armed_home
    assert sim.sent == ["disarmed", "armed_home"]
    sim.panel("disarmed", 1006)
    assert sim.s[ALARMO] == "armed_home"
    sim.panel("armed_home", 1009)
    assert sim.s[ALARMO] == sim.s[PANEL] == "armed_home"


def test_late_arm_echo_does_not_rearm_a_disarmed_house():
    sim = Sim()
    sim.alarmo("armed_home", 1000)
    sim.alarmo("disarmed", 1002)
    sim.panel("armed_home", 1006)
    assert sim.s[ALARMO] == "disarmed"
    sim.panel("disarmed", 1009)
    assert sim.s[ALARMO] == "disarmed"


@pytest.mark.parametrize("state", ["pending", "triggered", "armed_home", "armed_away"])
def test_keypad_disarm_works_from_every_live_state(state):
    sim = Sim("armed_home")
    sim.s[ALARMO] = state
    sim.panel("disarmed", 1000)
    assert sim.s[ALARMO] == "disarmed"


@pytest.mark.parametrize("state", ["unknown", "unavailable"])
def test_sync_to_alarmo_skips_an_unavailable_alarmo(state):
    sim = Sim("armed_home")
    sim.s[ALARMO] = state
    sim.panel("disarmed", 1000)
    assert sim.s[ALARMO] == state


def test_sync_to_alarmo_checks_run_inside_the_queue():
    a = auto(SYNC_TO)
    assert a["mode"] == "queued" and "conditions" not in a


def test_sync_to_alarmo_one_time_sensitive_push_per_branch_and_codes_from_secrets():
    a = auto(SYNC_TO)
    branches = next(x["choose"] for x in a["actions"] if "choose" in x)
    assert len(branches) == 3
    for b in branches:
        found = pushes(b["sequence"])
        if found:
            assert len(found) == 1
            assert found[0]["data"]["priority"] == "time-sensitive"
            assert found[0]["data"]["devices"] == "jk"
    stay = branches[0]["sequence"]
    assert stay[0]["action"] == "script.alarm_arm_home"
    assert stay[0]["data"]["priority"] == "time-sensitive"
    assert not pushes(stay)  # the script sends the push
    codes = [n["code"] for n in walk(a) if isinstance(n, dict) and "code" in n]
    assert codes == ["!secret alarmo_code"] * 2
    assert any(n.get("type") == "issue_all_led_effect" for n in walk(branches[2]["sequence"])
               if isinstance(n, dict))


# ---- Task 5
def test_sync_from_alarmo_helper():
    helper = load(SYNC_FROM)["input_text"]["alarm_panel_sync_last"]
    assert "initial" not in helper
    assert helper["max"] >= len(";".join(["armed_home|1798408514"] * 5))


def test_sync_from_alarmo_shape():
    a = auto(SYNC_FROM)
    t, back = a["triggers"]
    assert t["entity_id"] == ALARMO
    assert t["to"] == ["armed_home", "armed_away", "disarmed"]
    assert t["not_from"] == ["unknown", "unavailable"]
    assert back["entity_id"] == PANEL and back["from"] == ["unknown", "unavailable"]
    assert back["for"] == {"seconds": 30}
    assert a["mode"] == "restart"
    assert a["actions"][0]["action"] == "input_text.set_value"
    calls = [b["sequence"][0] for b in a["actions"][1]["choose"]]
    assert [c["action"].split(".")[1] for c in calls] == [
        "alarm_arm_home", "alarm_arm_away", "alarm_disarm"]
    assert calls[2]["data"]["code"] == "!secret alarm_panel_code"
    (push,) = pushes(a)
    assert push is a["actions"][-1]
    assert push["data"]["priority"] == "time-sensitive"


@pytest.mark.parametrize("alarmo,panel,pushed", [
    ("disarmed", "armed_home", True), ("armed_home", "disarmed", True),
    ("armed_home", "unavailable", True), ("disarmed", "disarmed", False),
    ("armed_away", "arming", False), ("triggered", "armed_home", False),
])
def test_push_when_the_panel_did_not_follow(alarmo, panel, pushed):
    check = auto(SYNC_FROM)["actions"][-2]["value_template"]
    assert (ha(check, {ALARMO: alarmo, PANEL: panel}, 0) == "True") is pushed


def test_panel_code_placeholder_in_fake_secrets():
    assert "alarm_panel_code:" in (REPO / "secrets.fake.yaml").read_text()


# ---- Task 6
@pytest.mark.parametrize("path", [NIGHT, MORNING])
def test_guest_alerts_trigger_time_and_single_time_sensitive_push(path):
    a = auto(path)
    assert a["triggers"][0]["trigger"] == "time"
    (push,) = pushes(a["actions"])
    assert push["data"]["priority"] == "time-sensitive"
    assert push["data"]["devices"] == "jk"
    assert push["data"]["tag"] == "home-security"
    assert push["data"]["url"] == "/dashboard-kohbo/security-alarm-panel"
    assert push["data"]["title"] == "Security System"


def test_guest_alert_times_and_conditions():
    assert auto(NIGHT)["triggers"][0]["at"] == "00:15:00"
    assert auto(MORNING)["triggers"][0]["at"] == "09:30:00"
    night = template_conditions(auto(NIGHT))[1]
    morning = template_conditions(auto(MORNING))[1]
    armed = {"alarm_control_panel.alarmo": "armed_home"}
    assert render(night, armed) == "False"
    assert render(night, {"alarm_control_panel.alarmo": "disarmed"}) == "True"
    assert render(morning, armed) == "True"
    assert render(morning, {"alarm_control_panel.alarmo": "disarmed"}) == "False"


def test_morning_alert_names_the_mode():
    msg = auto(MORNING)["actions"][0]["data"]["message"]
    away = norm(render(msg, {"alarm_control_panel.alarmo": "armed_away"}))
    home = norm(render(msg, {"alarm_control_panel.alarmo": "armed_home"}))
    assert away == "Guests are home and the alarm is still armed (Away)."
    assert home == "Guests are home and the alarm is still armed (Stay)."


# ---- Task 7
def test_christmas_off_targets_and_date_guard():
    a = auto(XMAS_OFF)
    assert a["triggers"] == [{"trigger": "time", "at": "22:00:00"}]
    targets = []
    for act in a["actions"]:
        e = act["target"]["entity_id"]
        targets += e if isinstance(e, list) else [e]
    assert sorted(targets) == [
        "input_boolean.christmas_active",
        "switch.christmas_lights",
        "switch.front_yard_holiday_decorations",
    ]
    tpl = a["conditions"][0]["value_template"]

    class D:
        def __init__(self, s):
            self.s = s

        def strftime(self, fmt):
            return self.s

    assert render(tpl, now=D("2027-01-07")) == "True"
    assert render(tpl, now=D("2027-01-08")) == "False"
    assert "delete" in XMAS_OFF.read_text().lower()


# ---- Conventions
@pytest.mark.parametrize("path", NEW_FILES)
def test_new_files_follow_conventions(path):
    text = path.read_text()
    assert "initial_state" not in text
    assert "initial:" not in text
    assert "service:" not in text
    data = load(path)
    for a in data.get("automation", []):
        assert a["id"] == path.stem

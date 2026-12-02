"""
Presence triggers on unlock/open/disarm automations ignore unknown (JK-1282).

An MQTT broker restart turns the iPhone detect trackers, and any person that
tracks only them, unknown -> home for about 12 s. That is a reconnect, not an
arrival. Every automation that unlocks a lock, opens a cover or disarms the
alarm must not fire on it: each state trigger on a person, device_tracker or
person sensor needs `not_from: [unknown, unavailable]` or a `from:` that names
only real states. Reads repo files only (no HA).
"""
import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parent.parent
SOURCES = (
    sorted((REPO / "packages").rglob("*.yaml"))
    + sorted((REPO / "automation").rglob("*.yaml"))
    + [REPO / "automations.yaml"]
)
SENSITIVE = re.compile(
    r"lock\.(unlock|open)\b|cover\.(open_cover|toggle)|alarm_control_panel\.alarm_disarm"
    r"|alarmo\.disarm|type: (unlock|open)\b"
)
PRESENCE = re.compile(r"^(person\.|device_tracker\.|sensor\.[a-z_]+_person$)")
BLIP = {"unknown", "unavailable"}


class _Loader(yaml.SafeLoader):
    pass


_Loader.add_multi_constructor("!", lambda loader, suffix, node: None)


def _automations(path):
    # A file that doesn't parse must fail here, not drop out of the check
    data = yaml.load(path.read_text(), Loader=_Loader)
    if isinstance(data, dict) and isinstance(data.get("automation"), list):
        return data["automation"]
    if isinstance(data, dict) and ("triggers" in data or "trigger" in data):
        return [data]
    if isinstance(data, list):
        return [a for a in data if isinstance(a, dict) and ("triggers" in a or "trigger" in a)]
    return []


def _as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def _cases():
    out = []
    for path in SOURCES:
        if not path.exists():
            continue
        for auto in _automations(path):
            if not isinstance(auto, dict):
                continue
            actions = auto.get("actions", auto.get("action"))
            if not SENSITIVE.search(yaml.safe_dump(actions)):
                continue
            for trig in _as_list(auto.get("triggers", auto.get("trigger"))):
                if not isinstance(trig, dict):
                    continue
                if trig.get("trigger", trig.get("platform")) != "state":
                    continue
                ents = [e for e in _as_list(trig.get("entity_id")) if PRESENCE.match(str(e))]
                if ents:
                    rel = path.relative_to(REPO)
                    out.append(pytest.param(trig, id=f"{rel}:{auto.get('id')}:{ents[0]}"))
    return out


CASES = _cases()


def test_audit_finds_the_known_unlocks():
    ids = " ".join(c.id for c in CASES)
    assert "garage_entry_door_unlock_upon_arrival" in ids
    assert "garage_doors_unlock_remotes" in ids


@pytest.mark.parametrize("trig", CASES)
def test_presence_trigger_ignores_unknown(trig):
    from_ = {str(s) for s in _as_list(trig.get("from"))}
    not_from = {str(s) for s in _as_list(trig.get("not_from"))}
    guarded = (from_ and not (from_ & BLIP)) or BLIP <= not_from
    assert guarded, "add not_from: [unknown, unavailable] (or a from: allowlist)"

"""
Regression tests for the commute station automations.

Station zones are private (the repo is public), so every zone the commute
packages reference must come from !secret, and the turn_on/turn_off chains
must point at automations that exist under their alias-derived entity ids.
"""
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
import yaml
from jinja2 import Environment

from conftest import HomeAssistantLoader

REPO = Path(__file__).resolve().parent.parent
COMMUTE_DIRS = [
    REPO / "packages/people/john/commute",
    REPO / "packages/people/cristina/commute",
]
SECRET = re.compile(r"^__SECRET:(commute_(home|midway|city)_station_zone|[a-z]+_work_zone)__$")


def commute_automations():
    for d in COMMUTE_DIRS:
        for path in sorted(d.glob("*.yaml")):
            data = yaml.load(path.read_text(), Loader=HomeAssistantLoader) or {}
            for auto in data.get("automation", []):
                yield path, auto


def slugify(alias):
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", alias.lower())).strip("_")


def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


AUTOS = list(commute_automations())


@pytest.mark.parametrize("path,auto", AUTOS, ids=[a["id"] for _, a in AUTOS])
def test_zones_come_from_secrets(path, auto):
    for node in walk(auto):
        if node.get("trigger") == "zone" or node.get("condition") == "zone":
            zones = node["zone"] if isinstance(node["zone"], list) else [node["zone"]]
            for z in zones:
                assert SECRET.match(z), f"{path.name}: zone {z!r} must be a commute !secret"


@pytest.mark.parametrize("path,auto", AUTOS, ids=[a["id"] for _, a in AUTOS])
def test_no_literal_zone_or_station_state(path, auto):
    text = path.read_text()
    assert not re.search(r"(?<!trigger\.)zone\.[a-z]", text), f"{path.name}: literal zone entity id"
    for node in walk(auto):
        if node.get("condition") == "state" and str(node.get("entity_id", "")).startswith("person."):
            pytest.fail(f"{path.name}: person state match on a zone name; use condition: zone")


def test_automation_references_resolve():
    entity_ids = {f"automation.{slugify(a['alias'])}" for _, a in AUTOS}
    for path, auto in AUTOS:
        for node in walk(auto.get("actions", [])):
            if str(node.get("action", "")).startswith("automation."):
                targets = (node.get("target") or {}).get("entity_id", node.get("entity_id"))
                for t in targets if isinstance(targets, list) else [targets]:
                    assert t in entity_ids, f"{path.name}: {t} matches no commute automation alias"


@pytest.mark.parametrize("person", ["john", "cristina"])
def test_commute_flag_dwell_is_90_seconds(person):
    """JK-1134: 2 minutes at a station was too long before the commute flag set."""
    path = REPO / f"packages/people/{person}/commute/{person}_is_commuting.yaml"
    auto = yaml.load(path.read_text(), Loader=HomeAssistantLoader)["automation"][0]
    assert auto["triggers"][0]["for"] == {"seconds": 90}


@pytest.mark.parametrize("person", ["john", "cristina"])
def test_commute_flag_sets_at_home_midway_and_city_station(person):
    """The phone dwells at the home station in the morning; it must count."""
    path = REPO / f"packages/people/{person}/commute/{person}_is_commuting.yaml"
    auto = yaml.load(path.read_text(), Loader=HomeAssistantLoader)["automation"][0]
    zones = {
        z
        for c in auto["conditions"]
        if c.get("condition") == "zone"
        for z in c["zone"]
    }
    assert zones == {
        f"__SECRET:commute_{s}_station_zone__" for s in ("home", "midway", "city")
    }


@pytest.mark.parametrize("auto_id", ["cristina_arrived_work", "cristina_departed_work"])
def test_work_announcements_fire_once_a_day(auto_id):
    """GPS drifts in and out of the work zone; each re-entry used to announce again."""
    auto = next(a for _, a in AUTOS if a["id"] == auto_id)
    guard = next(c for c in auto["conditions"] if c.get("alias") == "Hasn't run today")
    # last_triggered is stored in UTC; 18:30 local is already tomorrow in UTC,
    # so comparing dates without as_local would let a second run through
    local = ZoneInfo("America/Chicago")
    now = datetime(2026, 12, 3, 18, 30, tzinfo=local)
    env = Environment()
    env.globals.update(now=lambda: now, as_local=lambda d: d.astimezone(local))

    def passes(last):
        this = {"attributes": {"last_triggered": last.astimezone(timezone.utc) if last else None}}
        return env.from_string(guard["value_template"]).render(this=this).strip() == "True"

    assert passes(None)
    assert passes(now - timedelta(days=1))
    assert not passes(now - timedelta(minutes=6))
    assert not passes(now - timedelta(hours=9))

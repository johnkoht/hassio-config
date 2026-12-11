"""
Protect detection alerts: thumbnail resolution after HA 2026.8.

2026.8 removed `event_id` from the Protect detection binary_sensors, so every
alert built /api/unifiprotect/thumbnail/<nvr>/ with an empty id. The alert script
now reads event_id from the camera's smart_detection event entity, falling back
to a frame from the proxy camera.
"""
import re
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from jinja2 import StrictUndefined
from jinja2.sandbox import SandboxedEnvironment

from test_notification_deep_links import REPO, load_plain

ALERT = REPO / "packages/security/cameras/detection_notifications/camera_detection_alert.yaml"
DETECTIONS = sorted((REPO / "packages/security/cameras/detections").glob("*/*_detections_*.yaml"))
NOW = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)


def _script():
    return load_plain(ALERT)["script"]["camera_detection_alert"]


def _seq_var(name):
    for step in _script()["sequence"]:
        if name in step.get("variables", {}):
            return step["variables"][name]
    raise AssertionError(f"no sequence variable {name}")


@pytest.mark.parametrize("path", DETECTIONS, ids=lambda p: p.name)
def test_detection_passes_entity_not_event_id(path):
    text = path.read_text()
    assert "attributes.event_id" not in text
    (call,) = [a for a in load_plain(path)["automation"][0]["actions"]
               if a.get("action") == "script.camera_detection_alert"]
    assert call["data"]["detection_entity"] == "{{ trigger.entity_id }}"
    assert "image_path" not in call["data"]


def test_there_are_detection_automations():
    assert len(DETECTIONS) >= 17


def _render(event_type, event_id, age_s, smart_event="event.cam_smart_detection"):
    states = {}
    if smart_event:
        states[smart_event] = SimpleNamespace(
            attributes={"event_type": event_type, "event_id": event_id},
            last_changed=NOW - timedelta(seconds=age_s),
        )
    env = SandboxedEnvironment(undefined=StrictUndefined)
    env.globals.update(
        states=states,
        now=lambda: NOW,
        config_entry_id=lambda e: "NVR",
    )
    env.filters["as_datetime"] = datetime.fromisoformat
    env.globals["as_datetime"] = datetime.fromisoformat
    return env.from_string(_seq_var("image_path")).render(
        smart_event=smart_event or "",
        detection_type="person",
        detection_entity="binary_sensor.cam_person_detected",
        proxy_camera="camera.proxy_cam",
        since=(NOW - timedelta(seconds=5)).isoformat(),
    ).strip()


def test_thumbnail_when_event_is_fresh_and_matches():
    assert _render("person", "abc123", 2) == "/api/unifiprotect/thumbnail/NVR/abc123"


@pytest.mark.parametrize("event_type,event_id,age", [
    ("animal", "abc123", 2),     # different detection
    ("person", "abc123", 120),   # stale event from an earlier detection
    ("person", "abc123", 8),     # same type, but from a detection before this run
    ("person", None, 2),         # no id
])
def test_falls_back_to_proxy_frame(event_type, event_id, age):
    assert _render(event_type, event_id, age) == "/api/camera_proxy/camera.proxy_cam"


def test_falls_back_without_event_entity():
    assert _render(None, None, 0, smart_event=None) == "/api/camera_proxy/camera.proxy_cam"


def test_smart_event_lookup_regex():
    tpl = _seq_var("smart_event")
    pattern = re.search(r"match', '([^']+)'", tpl).group(1).replace("\\\\", "\\")
    assert re.match(pattern, "event.backyard_backyard_pool_smart_detection")
    assert not re.match(pattern, "event.backyard_pool_vehicle")
    assert not re.match(pattern, "event.backyard_backyard_pool_sound_detection")

"""
Vacuum battery chip (2026.8+): xiaomi_miio dropped `battery_level` from the
vacuum entity, so the chip read "undefined%". It reads sensor.main_floor_vacuum_battery.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_no_dashboard_reads_vacuum_battery_level_attribute():
    hits = [f"{p.relative_to(REPO)}:{n}"
            for p in (REPO / "dashboards").rglob("*.yaml")
            for n, line in enumerate(p.read_text(errors="ignore").splitlines(), 1)
            if "attributes.battery_level" in line and "vacuum" in p.name]
    assert not hits, hits


def test_battery_chip_uses_battery_sensor():
    text = (REPO / "dashboards/kohbo/rooms/main_floor/vacuum.yaml").read_text()
    assert "entity: sensor.main_floor_vacuum_battery\n            name: Battery Level" in text

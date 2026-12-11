"""cover.garage_doors needs device_class: garage for HA's cover drawing."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def test_garage_group_is_customized_as_garage():
    pkg = yaml.safe_load((ROOT / "packages/garage/doors/garage_doors_group.yaml").read_text())
    assert pkg["homeassistant"]["customize"]["cover.garage_doors"]["device_class"] == "garage"
    assert pkg["cover"][0]["name"] == "Garage Doors"

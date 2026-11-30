"""Hardware identifiers (BSSIDs, MACs, Zigbee IEEEs) come from secrets, never from the public repo."""
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SECRET_REFS = {
    "binary_sensors/john/john_sleeping.yaml": "to_state: !secret john_bedroom_bssid",
    "packages/people/john/john_in_bed_bayesian.yaml": "to_state: !secret john_bedroom_bssid",
    "packages/gianluca_room/lights/gianluca_lamp_remote_toggle.yaml": "device_ieee: !secret gianluca_lamp_remote_ieee",
    "packages/gianluca_room/lights/gianluca_lamp_remote_brightness_cycle.yaml": "device_ieee: !secret gianluca_lamp_remote_ieee",
    "switch/johns_laptop.yaml": "mac: !secret john_laptop_mac",
}
MAC = re.compile(r"\b([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}\b")
PLACEHOLDER = re.compile(r"^(00:)+00$")


def test_identifiers_read_their_secret():
    for f, ref in SECRET_REFS.items():
        text = (REPO / f).read_text()
        assert ref in text, f
        assert not MAC.search(text), f


def test_no_hardware_ids_in_tracked_files():
    files = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
    hits = []
    for f in files:
        try:
            text = (REPO / f).read_text()
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue
        hits += [f"{f}: {m.group(0)}" for m in MAC.finditer(text) if not PLACEHOLDER.match(m.group(0))]
    assert not hits, hits


def test_fake_secrets_have_placeholders():
    fake = (REPO / "secrets.fake.yaml").read_text()
    for key in ("john_bedroom_bssid", "gianluca_lamp_remote_ieee", "john_laptop_mac"):
        assert re.search(rf'^{key}: "(00:)+00"$', fake, re.M), key

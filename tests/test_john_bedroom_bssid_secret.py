"""The bedroom access point's BSSID comes from secrets, never from the public repo."""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FILES = ["binary_sensors/john/john_sleeping.yaml", "packages/people/john/john_in_bed_bayesian.yaml"]
MAC = re.compile(r"\b([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}\b")


def test_bssid_observations_read_the_secret():
    for f in FILES:
        text = (REPO / f).read_text()
        assert "to_state: !secret john_bedroom_bssid" in text, f
        assert not MAC.search(text), f


def test_fake_secret_has_a_placeholder():
    assert 'john_bedroom_bssid: "00:00:00:00:00:00"' in (REPO / "secrets.fake.yaml").read_text()

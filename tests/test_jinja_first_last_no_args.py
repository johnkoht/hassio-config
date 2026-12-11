"""
Regression test: Jinja's `first`/`last` filters take no arguments.

`... | list | first(6)` in the ComEd cheapest-hours attribute raised
"sync_do_first() takes 2 positional arguments but 3 were given" on HA 2026.12.2,
so the attribute never rendered. Slice instead: `(... | list)[:6]`.
"""
import re
from pathlib import Path

import pytest
import yaml
from jinja2 import StrictUndefined
from jinja2.sandbox import SandboxedEnvironment

REPO = Path(__file__).resolve().parent.parent
COMED = REPO / "packages/energy/comed/comed_day_ahead_derived.yaml"
FILTER_WITH_ARGS = re.compile(r"\|\s*(first|last)\s*\(")
SKIP_DIRS = {".git", ".claude", "custom_components", "www", "tests", "node_modules", ".venv"}


def test_no_first_or_last_filter_with_arguments():
    hits = []
    for path in REPO.rglob("*"):
        if path.suffix not in (".yaml", ".yml") or SKIP_DIRS & set(path.relative_to(REPO).parts):
            continue
        for n, line in enumerate(path.read_text(errors="ignore").splitlines(), 1):
            if FILTER_WITH_ARGS.search(line):
                hits.append(f"{path.relative_to(REPO)}:{n}")
    assert not hits, f"first/last take no arguments; slice instead: {hits}"


def _cheapest_hours_template():
    sensors = yaml.safe_load(COMED.read_text())["template"][0]["sensor"]
    (sensor,) = [s for s in sensors if s.get("unique_id") == "comed_day_ahead_cheapest_hours"]
    return sensor["attributes"]["hours"]


@pytest.mark.parametrize("prices,expected", [
    ([5, 1, 3, 0, 2, 4, 6, 7], [1, 4, 2, 5, 0, 6]),
    ([2, 1], [1, 0]),
    ([], []),
])
def test_cheapest_hours_renders_six_cheapest(prices, expected):
    env = SandboxedEnvironment(undefined=StrictUndefined)
    env.globals["state_attr"] = lambda entity, attr: prices
    out = env.from_string(_cheapest_hours_template()).render().strip()
    assert out == str(expected)

"""The location intents answer by voice but are never offered to LLM assistants.

Home Assistant offers an intent_script intent as an LLM tool unless `platforms`
is set and matches no exposed domain.
"""
from pathlib import Path

import pytest
import yaml

INTENTS = Path(__file__).resolve().parent.parent / "intents.yaml"


@pytest.mark.parametrize("name", ["WhereIsJohn", "WhereIsCristina"])
def test_location_intent_is_hidden_from_llm_assistants(name):
    intents = yaml.safe_load(INTENTS.read_text())
    assert intents[name]["platforms"] == ["hidden_from_assistants"]

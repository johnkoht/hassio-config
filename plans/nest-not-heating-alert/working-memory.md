# Working Memory — nest-not-heating-alert

Knowledge shared across tasks. Every developer reads this before starting and adds to it after finishing.

## Discovered Patterns
- Use `tests/test_entertainment_music.py` `render()` and `tests/test_climate_resume_leaving_zone.py` as models for loading and rendering templates from YAML.

## Active Gotchas
- The 2nd floor Nest is `climate.nest_2nd_floor`, and its dashboard anchor is `#upper_floor_thermostat`.
- `!include_dir_named` keys by basename across the whole tree, so the basename must be unique.

## Shared Utilities Created

## Context Corrections

## Decision Ledger

## Task Log
- Tasks 1-3 done in 0c7d160e. The render test loads value_template from the YAML; a "MISSING" sentinel drops an attribute. Sabotage (idle clause removed) fails test_does_not_fire_otherwise as expected.
- The header comment must not contain the string climate_automations, because the test greps the file for it.

# PRD: Nest Not Heating Alert

## Goal

If either Nest is in heat mode, out of eco, and at least 2° below its setpoint, but still idle after 30 minutes, John gets a time-sensitive push naming that thermostat.

## Task 1: The alert automation

Add `packages/climate/climate_nest_not_heating_alert.yaml`:
- id `climate_nest_not_heating_alert`, alias `Climate - Nest Not Heating Alert`;
- `initial_state: on` and `mode: queued`;
- a short header comment.

**Acceptance criteria**
- There are two `trigger: template` triggers, both with `for: {minutes: 30}`:
  - id `main_floor`, for `climate.nest_main_floor`;
  - id `second_floor`, for `climate.nest_2nd_floor`.
- Each `value_template` is true only when all of these hold:
  - the state is `heat`;
  - `preset_mode` is not `eco`;
  - `hvac_action` is `idle`;
  - `temperature` and `current_temperature` are both numbers;
  - `current_temperature <= temperature - 2`.
- If an attribute is missing or null, the template renders false without an error.
- There are no conditions. In particular, there's no `input_boolean.climate_automations` condition.
- The action is `script.general_notification` with:
  - title `Nest not heating`;
  - a message naming the floor (Main floor or 2nd floor), the current temperature and the setpoint, and suggesting a check of the Nest app's Energy history and battery;
  - `devices: "jk"`;
  - `priority: "time-sensitive"`;
  - `url`: `/dashboard-kohbo/climate-hvac#main_floor_thermostat` for the main floor, `/dashboard-kohbo/climate-hvac#upper_floor_thermostat` for the 2nd floor.
- Modern syntax throughout. The basename is unique across `packages/`.

## Task 2: Tests

Add `tests/test_climate_nest_not_heating_alert.py`.

**Acceptance criteria**
- Structural checks:
  - both entities are covered;
  - the hold is 30 minutes;
  - the priority is time-sensitive;
  - the template references `eco`;
  - there's no `climate_automations` anywhere in the file;
  - each URL anchor matches its floor.
- The render test loads each `value_template` from the YAML and renders it with plain Jinja, using fake `states`, `is_state` and `state_attr`.
  - True: heat, preset none, idle, 69 against 74.
  - False:
    - `hvac_action: heating`;
    - `preset_mode: eco`;
    - 73 against 74;
    - a `temperature` of None;
    - a missing `current_temperature`;
    - state `off`.
- Sabotage check, in scratch and not committed: removing the `idle` clause makes the heating case fail.
- The full suite passes: `PYTHONPATH=tests /Users/johnkoht/code/hassio-config/tests/.venv/bin/python -m pytest -q tests`.

## Task 3: Docs

**Acceptance criteria**
- `packages/climate/LEARNINGS.md` gets a short section, "Nest stuck idle (2026-11-28)", covering:
  - what happened;
  - what the alert catches;
  - the blind spot: a Nest that reports `heating` while the furnace never fires isn't caught.

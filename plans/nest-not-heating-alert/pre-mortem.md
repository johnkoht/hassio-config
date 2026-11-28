## Pre-Mortem: Nest Not Heating Alert

### Risk 1: Wrong entity or anchor names

**Problem**: A plausible-looking but wrong entity or anchor would silently break the alert.
- The 2nd floor Nest is `climate.nest_2nd_floor`, not `climate.nest_second_floor`.
- Its dashboard anchor is `#upper_floor_thermostat`, not `#second_floor_thermostat`.

**Mitigation**: Give the developer the exact live names:
- `climate.nest_main_floor` → `/dashboard-kohbo/climate-hvac#main_floor_thermostat`
- `climate.nest_2nd_floor` → `/dashboard-kohbo/climate-hvac#upper_floor_thermostat`

Both entities were confirmed in live state on 2026-11-28. Both anchors are already used in the repo.

**Verification**: `tests/test_entity_references.py` passes. Grep the new file for both anchors.

---

### Risk 2: Template rendering in tests

**Problem**: The trigger template calls HA functions (`is_state`, `state_attr`), which plain Jinja doesn't have. If the test leaves them unmocked, it fails. If it reimplements the template instead of reading it, it tests nothing.

**Mitigation**: The test loads the `value_template` from the YAML file itself. It renders it with a Jinja `Environment` that registers fake `states`, `is_state` and `state_attr` built from a dict for each case. Use `tests/test_climate_resume_leaving_zone.py` and the `render()` helper in `tests/test_entertainment_music.py` as models.

**Verification**: The sabotage check (dropping `idle` from the YAML) turns the "heating" case red. That proves the test reads the file.

---

### Risk 3: Null and string attribute types

**Problem**: SDM attributes are numbers when present, but `temperature` is null in heat_cool, and any attribute can be missing while the Nest is unavailable. A template like `x | float - 2` on None raises an error, or `float(0)` on both sides fires a false alert.

**Mitigation**: The template first requires `state_attr(e, 'temperature') is number` and `state_attr(e, 'current_temperature') is number`, then compares. A missing value renders false.

**Verification**: Render cases for a null setpoint and for a missing `current_temperature` both return false.

---

### Risk 4: Basename collision

**Problem**: `!include_dir_named` keys packages by basename across the whole tree, so a duplicate filename silently replaces another package.

**Mitigation**: `climate_nest_not_heating_alert.yaml` is unique. Checked on 2026-11-28: no file of that name exists.

**Verification**: Run `find packages -name 'climate_nest_not_heating_alert*'` before committing; it should return exactly one file.

---

### Risk 5: Restart-rule compliance (JK-1262)

**Problem**: `initial_state:` on an automation that something else toggles breaks restore.

**Mitigation**: Nothing toggles this automation, so `initial_state: on` follows the sibling climate files and is allowed. `tests/test_restart_restore_regressions.py` must stay green.

**Verification**: The full suite passes.

## Summary

Total risks identified: 5
Categories: context gaps (names), test complexity (rendering), integration (attribute types), config loading (basename), backward compatibility (restart rule)
CRITICAL risks: none

# PRD: arm-locks-evening-vacuum

## Goal
Lock both house doors whenever Alarmo arms, with a push when a door can't be locked. Run a temporary 21:00 kitchen and family room vacuum.

## Task 1: Lock on arming
**File:** packages/security/alarm/alarm_lock_doors_when_armed.yaml
- AC1: Triggers on `alarm_control_panel.alarmo` to `armed_home` or `armed_away`, `not_from` unknown and unavailable.
- AC2: One `parallel:` block, one branch per door.
- AC3: Front door: if `lock.front_door` isn't locked (jammed and unavailable count) and `binary_sensor.front_door` is `off`, run `script.front_door_lock_with_retry` (which pushes on failure). If not locked and the door isn't `off`, push time-sensitive.
- AC4: Garage entry: if `lock.garage_entry_door` isn't locked and `binary_sensor.interior_garage_door` is `off`, `lock.lock` (continue_on_error), wait up to 45 s, then push time-sensitive if it isn't locked. If not locked and the door isn't `off`, push time-sensitive.
- AC5: Nothing unlocks; no `lock.unlock` anywhere in the file.

## Task 2: Vacuum at 21:00 (temporary)
**File:** packages/vacuums/main_level/main_level_vacuum_nine_pm_temp.yaml
- AC1: Triggers at 21:00, and at `input_datetime.main_level_vacuum_snoozed_until`.
- AC2: Conditions: time 21:00 to 23:00, skip tonight off, entertainment mode off, not snoozed.
- AC3: Action `script.main_level_vacuum_clean_selected_rooms` with rooms kitchen and family_room only.
- AC4: Header says it's temporary, to delete it and turn Nightly Cleaning back on when done.

## Task 3: Tests and docs
**File:** tests/test_arm_locks_evening_vacuum.py, packages/security/CLAUDE.md, packages/vacuums/main_level/LEARNINGS.md, docs/AUTOMATIONS.md
- AC1: Tests cover every AC above; full suite passes.
- AC2: Docs say arming locks both doors, and describe the temporary vacuum.

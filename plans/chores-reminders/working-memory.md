# Working Memory — chores-reminders

Cross-task knowledge. Every developer reads this before starting and updates it after completing.

## Discovered Patterns
- [Plan] time-row popup pattern: dashboards/kohbo/security/garage_entry_lock_popup.yaml:78-92
- [Plan] helper-driven time trigger: packages/mudroom/garage_entry_door/garage_entry_door_auto_lock_in_evening.yaml:15
- [Plan] YAML+Jinja render test style: tests/test_freezing_car_reminder.py

## Active Gotchas
- `binary_sensor.kids_sleeping` = both kids' bedroom occupancy (not beds); morning-only gate. JK-1281.
- voice_announcement already gates speech_notifications, 06–23, bedtime; queue holds while quiet_mode before 09:00 and normal items expire after 10 min.
- Never a bare `./deploy.sh --check`; always `--skip-ci`.

## Shared Utilities Created

## Context Corrections

## Decision Ledger

# LEARNINGS — packages/chores/

**Reminder times start at midnight, not empty.** A new time-only `input_datetime` reads `00:00:00`, and `trigger: time` fires on it. `chores_reminder` skips while its time is `00:00:00`; keep that guard if the helpers are renamed (`tests/test_chores_reminder.py`).

**`kids_sleeping` is bedroom occupancy.** It's on whenever both kids are in their rooms, awake or not, so only the morning reminder checks it (JK-1281).

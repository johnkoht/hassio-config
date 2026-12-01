# Chores reminders: learnings (2026-12-01)

Shipped with `/ship lite` (plan review done before approval). There were 5 tasks; the reviewer returned ITERATE once, then APPROVED. The suite now passes with 2580 tests, 14 of them new.

## What changed
- `chores_reminder` gives a morning voice reminder to update the chores board and an evening one to collect points, plus a passive push to parents that opens the chores view.
- Times live in two `input_datetime` helpers on the chores settings popup, so no schedule is committed.

## Learnings
- A new time-only `input_datetime` with no `initial:` reads `00:00:00`, not empty, and `trigger: time` fires at midnight. Guard with a "not 00:00:00" condition until the time is set.
- `binary_sensor.kids_sleeping` is both kids' bedroom occupancy, not the beds. It's only safe as a morning gate (JK-1281).
- Every push needs a `url` or an exempt entry (`tests/test_notification_deep_links.py`).
- `deploy.sh --check --skip-ci` validates nothing (`--skip-ci` wins). Run `yamllint -c .yamllint <files>` directly instead.

## Follow-ups
- JK-1281: switch `kids_sleeping` to the bed sensors, then gate the evening reminder too.
- v2: skip the reminder when nothing is left to claim or collect; add a vacation pause.

# Vacuum snooze chips: learnings (2026-12-06)

Small dashboard change. The reviewer approved on the first round, and the suite passed (2607 tests).

## What changed
- A 15 min snooze (`mdi:sleep`) next to pause and dock on the Home vacuum banner and on the vacuum page chip row. It shows only while `vacuum.main_floor_vacuum` is `cleaning` and calls `script.main_level_vacuum_snooze` with `minutes: 15`.

## Learnings
- A snooze docks the vacuum and re-runs the nightly clean when it ends, and only inside the 22:00–05:00 window. During a daytime clean, the chip behaves like dock. The popup's snooze buttons always did this; the chip just puts it one tap away.

## Follow-ups
- If a daytime snooze should resume the interrupted clean, the script needs a pause/resume path (untested on this Roborock).

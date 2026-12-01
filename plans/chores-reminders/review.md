# Review: Chores Reminders

**Type**: Plan
**Review Path**: Full (automation touches voice queue, push, and a dashboard popup)
**Complexity**: Small
**Recommended Track**: express

## Concerns

1. **Wrong signal for the evening skip.** `binary_sensor.kids_sleeping` is not sleep. It is both kids' bedroom occupancy flags ANDed (`packages/people/kids_sleeping.yaml`). In the evening, both kids in their rooms means it's on, so the evening reminder is silently skipped exactly when they're upstairs.
   - Suggestion: apply the condition to the `morning` trigger only.

2. **Reminder times are a kids' routine in a public repo.** CLAUDE.md lists routines and schedules as never-commit, and `tests/test_medication_times_not_in_config.py` sets the precedent: times live in helpers, not literals.
   - Suggestion: two `input_datetime` helpers (time only, no `initial:`), set from the chores settings popup; trigger `at: input_datetime.*` (as `garage_entry_door_auto_lock` does). After deploy the helpers start empty and must be set once, or nothing fires.

3. **Voice can drop silently in more cases than the plan lists.** `voice_announcement` already ends early when `input_boolean.bedtime` or `speech_notifications` say so, and the queue processor holds items while `quiet_mode` is on before 09:00. A `normal` item expires after 10 min, so a quiet-mode weekend morning reminder before 09:00 never plays. `auto` only covers family room, kitchen, main bedroom, office and playroom, not the mudroom where the board is.
   - Suggestion: list these in Risks; the push is the fallback. No duplicate gating in the automation (the script owns it).

4. **`house_occupied` ≠ kids home.** One parent home alone still triggers it. Accept for v1; note it.

## Test Coverage Gaps

- Task 1 has no test. The repo has a pytest suite with per-feature YAML tests (`tests/test_freezing_car_reminder.py`). Add `tests/test_chores_reminder.py`: modern syntax keys, triggers read helpers (no clock literals), the kids-sleeping condition gates the morning trigger only, each message template renders for its trigger id.

## Strengths

- Reuses `voice_announcement` + `general_notification`; no new plumbing.
- One automation for one job; a shared push tag keeps phones clean.
- Small v1 with a clear v2.

## Devil's Advocate

**If this fails, it will be because...** the helpers are never set after deploy, or the evening reminder skips because the kids are in their rooms, and nobody notices because nothing errors.
**The worst outcome would be...** mild: a missed reminder, or a reminder playing to empty rooms. No safety path is touched.

## Verdict

- [x] Approve with suggestions (applied to plan.md)

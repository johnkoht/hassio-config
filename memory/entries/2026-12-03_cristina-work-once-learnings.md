# Cristina work announcements once a day: learnings (2026-12-03)

Hotfix, PR #230. The reviewer approved on the first round; its test-timezone finding was fixed before merge. The suite now passes with 2592 tests, 2 of them new.

## What changed
- `cristina_arrived_work` and `cristina_departed_work` moved from `automation/` into `packages/people/cristina/commute/`, with modern syntax and a "Hasn't run today" guard on `this.attributes.last_triggered`.
- The work zone and two proximity sensors now come from `!secret` (`cristina_work_zone`, `cristina_work_distance_sensor`, `cristina_work_direction_sensor`). They were added to the host's `secrets.yaml` before deploy.

## Learnings
- The "2–3 announcements" were three triggers: the city-station arrival, plus the work-zone arrival firing twice. A zone trigger fires on every entry, and GPS in an office building drifts in and out of a tight zone every few minutes.
- Diagnose from the recorder: `sensor.announcement_queue` attributes hold every queued message, and `context_parent_id` on the `script.voice_announcement` state row names the triggering entity change. `automation_triggered` events aren't recorded.
- A text grep for the spoken words missed the source: the message lived in `scripts/people/cristina/cristina_arrived_work.yaml`, whose name is the filename.
- A guard that compares local dates needs a test with UTC timestamps, or dropping `as_local` stays green.

## Follow-ups
- JK-1283: an afternoon GPS blip can now swallow the real "left the office".
- JK-1284: the employer name is in git history, and the work-hour windows are in config.

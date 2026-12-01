---
title: Chores Reminders
slug: chores-reminders
status: shipped
created: 2026-12-01
has_pre_mortem: false
has_review: true
has_prd: false
---

# Chores Reminders

## Problem

The kids forget to update the chores board (ChoreOps, on the mudroom family board) and to collect their points. Nothing in HA nudges them today.

## Goal

Twice a day (morning and evening, times set from the dashboard), the house says a short voice reminder to the kids, and the parents get a push. The reminder is skipped when nobody is home to hear it.

## Approach

One automation, `chores_reminder`, in a new `packages/chores/reminders/` folder. It has two `time` triggers (`id: morning`, `id: evening`). The message is chosen by trigger id: the morning one says "update the chores board", the evening one says "check off what you did and collect your points". Each picks from 2–3 phrasings, like `kids_activity_upcoming_reminder`.

- **Times:** two `input_datetime` helpers (`chores_reminder_morning_time`, `chores_reminder_evening_time`), time only, with no `initial:` so dashboard edits survive restarts. The triggers read them (`at: input_datetime.…`), so no clock times are committed, as with the medication reminders. The helpers get two rows on the chores settings popup. John sets them once after deploy.
- **Voice:** `script.voice_announcement` with `media_players: auto` (occupied rooms only), `priority: normal`, and a chime from the existing sound library. The script already owns the speech, bedtime, quiet-hours and queue gating, so the automation doesn't repeat it.
- **Push:** `script.general_notification` with `devices: all` (both parents' phones; the kids have none), `priority: passive`, and `tag: chores-reminder`, so the evening push replaces the morning one.
- **Conditions (global → feature):** `input_boolean.house_occupied` is on. Morning trigger only: `binary_sensor.kids_sleeping` is off. That sensor is both kids' bedroom occupancy flags, so at night it would wrongly skip the reminder when the kids are just in their rooms. Switching it to the bed sensors is filed as JK-1281.

Why one automation: it is one job (a reminder) at two times.

v2 (not now): skip the reminder when each kid has already claimed today's chores and there's nothing to collect, by reading `sensor.<kid>_choreops_ui_dashboard_helper`. Add a pause toggle for vacations.

## Tasks

1. Helpers + automation: write `packages/chores/reminders/chores_reminder.yaml` with the two `input_datetime` helpers and the automation (header comment, modern syntax).
2. Dashboard: add the two time rows to `dashboards/kohbo/chores/components/chores_settings_popup.yaml`, copying the nearest existing kohbo input_datetime row template.
3. Tests: write `tests/test_chores_reminder.py`. It checks that triggers read the helpers (no clock literals, no `initial:`), that modern syntax keys are used, that the `kids_sleeping` condition gates only the morning trigger, and that each message template renders for its trigger id. Run the full suite.
4. Docs: add a Reminders section to `dashboards/kohbo/chores/README.md`, and add the reminder to the examples in `packages/announcements/README.md`.
5. Validate: run `./deploy.sh --check --skip-ci` (never a bare `--check`), then one reviewer pass.
6. Ship: open a PR. After merge, run `./deploy.sh --reload --skip-ci`, reload input_datetime, set both times on the popup, then do a manual run from Developer Tools.

## Risks

- **New helpers read 00:00:** they would fire at midnight until set. Mitigation: the automation skips while its time is 00:00 (tested), and setting them is a listed step in task 6.
- **Voice drops silently:** if bedtime or speech notifications are off, if quiet mode is on before 09:00 (the item expires after 10 min), or if no announceable room is occupied. The mudroom isn't announceable. Accept: the push is the fallback.
- **`house_occupied` ≠ kids home:** a parent home alone still gets the reminder. Accept for v1.
- **Push noise:** `passive` + shared tag keeps it to one silent push per phone.

On approval → /approve → /ship chores-reminders

# PRD: Chores Reminders

## Goal

Twice a day, at times set from the chores settings popup, remind the kids by voice to update the chores board (morning) and collect their points (evening), and send the parents one silent push.

## Tasks

### Task 1: Helpers + automation
**File:** `packages/chores/reminders/chores_reminder.yaml`

Two `input_datetime` helpers (`chores_reminder_morning_time`, `chores_reminder_evening_time`; `has_date: false`, `has_time: true`, no `initial:`) and automation `chores_reminder` (alias "Chores Reminder"). Two `time` triggers read the helpers (`id: morning`, `id: evening`). Conditions: `input_boolean.house_occupied` on; morning only: `binary_sensor.kids_sleeping` off. Actions: `script.voice_announcement` (`media_players: auto`, `priority: normal`, existing sound) with message chosen by `trigger.id`; `script.general_notification` (`devices: all`, `priority: passive`, `tag: chores-reminder`).

Acceptance criteria:
- File parses as YAML; modern syntax only (`triggers:`/`trigger: time`/`conditions:`/`actions:`/`action:`), no root `entity_id:` on actions.
- Both triggers use `at: input_datetime.chores_reminder_*_time`; no `HH:MM` literal anywhere in the file; no `initial:` on the helpers.
- The `kids_sleeping` condition passes for the evening trigger regardless of its state, and requires `off` for the morning trigger.
- The speech and push messages render a non-empty string for `trigger.id` = `morning` and `evening`, and the two differ in intent (board vs. points).
- The `sound` value exists in `voice_announcement`'s sound options.

### Task 2: Dashboard rows
**File:** `dashboards/kohbo/chores/components/chores_settings_popup.yaml`

Add a Reminders section with both time helpers, copying the `garage_entry_lock_popup.yaml` time-row pattern (stack-in-card + entities + kohbo card_mod includes + `kohbo_card_section_description`).

Acceptance criteria:
- The popup lists `input_datetime.chores_reminder_morning_time` and `..._evening_time` using the same templates/includes as the garage popup row (no bare cards).
- `tests/test_dashboard_views.py` (and any dashboard include tests) pass.

### Task 3: Tests
**File:** `tests/test_chores_reminder.py`

Acceptance criteria:
- Tests cover every Task 1 AC (syntax keys, helper triggers, no clock literals, no `initial:`, morning-only kids_sleeping gate, message rendering per trigger id).
- Full suite passes via `tests/run.sh` (or the repo's documented runner).

### Task 4: Docs
**Files:** `dashboards/kohbo/chores/README.md`, `packages/announcements/README.md`

Acceptance criteria:
- Chores README gets a Reminders section: what fires, where the times are set, that times start empty, that it skips when the house is empty or (morning) the kids are in their rooms, and JK-1281.
- Announcements README examples list links the new automation.

### Task 5: Validate
Acceptance criteria:
- `./deploy.sh --check --skip-ci` passes (never a bare `--check`).
- One reviewer pass returns APPROVED (or ITERATE fixed and re-reviewed).

Deploy (reload, set times, manual run) happens after merge and needs John's go-ahead; it is not a build task.

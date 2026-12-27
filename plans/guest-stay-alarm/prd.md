# PRD: Guest Stay Alarm and Bedtime

## Goal

With only guests home, the house goes to bed and arms at 23:59, disarms in the morning, and anyone can arm or disarm at the Vivint wall panel with its PIN, which stays synced to Alarmo permanently. Christmas lights go off at 22:00 for the rest of the season.

## Shared definitions

**Only guests home** (identical template everywhere it appears):

```jinja
{% set away = ['home', 'unknown', 'unavailable'] %}
{{ is_state('input_boolean.house_occupied', 'on')
   and states('person.john_koht') not in away
   and states('person.cristina_falbo') not in away }}
```

**Push**: `script.general_notification` with `devices: "jk"`, `priority: "time-sensitive"`, `tag: "home-security"`, `url: /dashboard-kohbo/security-alarm-panel`.

**Conventions**: modern syntax; one automation per file, filename = id; short header (title + 1-3 lines); no `initial_state`; no `initial:` on helpers; codes only via `!secret`; automation entity ids come from the alias.

## Tasks

### Task 1: Optional push fields on `script.alarm_arm_home`
**File:** `packages/security/alarm/alarm_arm_home_script.yaml`

Add optional `fields:` `priority` and `message`. The push uses `priority | default('passive')` and `message | default('Home is armed stay!')`.

- AC1: Calling with no data sends the same push as today (`passive`, "Home is armed stay!").
- AC2: Calling with `priority: time-sensitive` and a message sends exactly one push with those values.
- AC3: Existing callers are unchanged (no new data passed by them).

### Task 2: `script.house_good_night` and bedtime at 23:59
**Files:** `packages/house/bedtime_mode/house_good_night.yaml` (script), `packages/house/bedtime_mode/bedtime_mode_guests_on.yaml` (automation)

Script alias "House Good Night", optional field `reason`. Steps: (a) time window 19:00-05:00, else one passive push "Good night was ignored (outside 7pm-5am)" and stop; (b) if `alarm_control_panel.alarmo` is `disarmed`, call `script.alarm_arm_home` with `priority: time-sensitive` and a message naming the reason; (c) turn on `input_boolean.bedtime`.

Automation `bedtime_mode_guests_on`: trigger time 23:59:00; conditions only-guests-home and bedtime `off`; action `script.house_good_night` with `reason: "23:59 guest bedtime"`.

- AC1: The script's first step is the 19:00-05:00 window; outside it the only action is one passive push. <!-- pre-mortem risk 3 -->
- AC2: Inside the window it arms only from `disarmed`, with one time-sensitive push, then turns on bedtime.
- AC3: The automation fires at 23:59 only when only guests are home and bedtime is off.
- AC4: `bedtime_mode_vacation.yaml` is untouched.

### Task 3: No 21:30 arming with only guests home
**File:** `packages/security/alarm/alarm_arm_if_john_away.yaml`

Add condition `input_boolean.cristina_home` is `on` to `alarm_arm_if_john_away`.

- AC1: The condition is present; the other two automations in the file are unchanged.

### Task 4: Panel to Alarmo sync
**File:** `packages/security/alarm/alarm_panel_sync_to_alarmo.yaml`

Trigger: `alarm_control_panel.kohbo` state to `armed_home`, `armed_away` or `disarmed`, `not_from` `unknown`/`unavailable`. Conditions: Alarmo is not `unknown`/`unavailable`; Alarmo differs from the panel (for `disarmed`: Alarmo is not `disarmed`); not our own echo: skip if `input_text.alarm_panel_sync_last` is `<same state>|<epoch>` with epoch less than 60 s ago. Actions by state:
- `armed_home`: `script.alarm_arm_home` with `priority: time-sensitive`, message "Alarm armed Stay from the wall panel."
- `armed_away`: `alarmo.arm` (mode away, `skip_delay: true`, `force: true`, `code: !secret alarmo_code`), push "Alarm armed Away from the wall panel."
- `disarmed`: `alarmo.disarm` (`code: !secret alarmo_code`), front door LED reset (same device action as `alarm_disarm_in_morning`), push "Alarm disarmed from the wall panel." Works from any armed, `pending` or `triggered` state.

- AC1: Trigger `to:` list and `not_from` list are exactly as above. <!-- pre-mortem risk 4 -->
- AC2: The echo-guard template renders false (skip) for same state within 60 s, true for a different state, true for same state after 60 s, true for an empty helper. <!-- pre-mortem risk 1 -->
- AC3: Each branch sends exactly one time-sensitive push.

### Task 5: Alarmo to panel sync
**File:** `packages/security/alarm/alarm_panel_sync_from_alarmo.yaml`

Defines `input_text.alarm_panel_sync_last` (max 40, no `initial:`). Trigger: Alarmo to `armed_home`, `armed_away` or `disarmed`, `not_from` `unknown`/`unavailable`. Conditions: panel not `unknown`/`unavailable`, panel differs. Actions: set the helper to `<state>|<epoch int>`, then the matching panel action (`alarm_arm_home`, `alarm_arm_away`, or `alarm_disarm` with `code: !secret alarm_panel_code`). For disarm only: wait up to 90 s for the panel to be `disarmed`; on timeout one time-sensitive push "The wall panel didn't disarm. Check alarm_panel_code." No push otherwise. Add `alarm_panel_code: "1234"` to `secrets.fake.yaml`.

- AC1: The helper is written before the panel action. <!-- pre-mortem risk 1 -->
- AC2: Only the disarm-timeout path pushes. <!-- pre-mortem risks 2, 5 -->
- AC3: `pending`, `arming` and `triggered` are never mirrored.

### Task 6: Guest alerts to John
**Files:** `packages/security/alarm/alarm_guests_not_armed_at_night.yaml`, `packages/security/alarm/alarm_guests_still_armed_in_morning.yaml`

00:15, only guests home, Alarmo not `armed_*`: push "Guests are home and the alarm isn't armed." 09:30, only guests home, Alarmo `armed_*`: push "Guests are home and the alarm is still armed (Stay|Away)."

- AC1: Both use the shared only-guests-home template verbatim.
- AC2: Each sends one time-sensitive push; the morning text names the mode. <!-- review concern 2 -->

### Task 7: Christmas lights off at 22:00 (temporary)
**File:** `packages/holidays/christmas/lights/christmas_lights_off_at_ten.yaml`

Trigger 22:00:00. Condition: today is on or before 2027-01-07. Actions: turn off `input_boolean.christmas_active`, then `switch.christmas_lights` and `switch.front_yard_holiday_decorations`. Header says to delete after the season.

- AC1: Targets are exactly those three; the Hue spot plugs are not touched.
- AC2: The date condition renders false on 2027-01-08.

### Task 8: Tests and docs
**Files:** `tests/test_guest_stay_alarm.py`, `packages/security/CLAUDE.md`, `docs/AUTOMATIONS.md`, `packages/security/LEARNINGS.md`, `packages/house/LEARNINGS.md`, `packages/holidays/LEARNINGS.md`

- AC1: Tests cover every AC above that can be read from YAML, render the echo guard, only-guests-home and Christmas date templates with Jinja, and assert the only-guests-home template is identical in all three places. <!-- review concern 3, test gaps -->
- AC2: `tests/run.sh` passes (full suite).
- AC3: Docs describe the panel sync (permanent, removal = two files + one secret), guest bedtime, alerts and the temporary Christmas rule.

## Changed during the build

Orchestrator review found the one-command echo guard failed open (a late `disarmed` echo after a quick re-arm would disarm the house) and dropped a quick keypad re-press. This supersedes Tasks 4 and 5 where they differ:

- The helper keeps the commands from the last 60 s. Each is used up by its echo, and a real keypad press clears them all.
- When the panel returns from an outage, Alarmo's state is sent to it again.
- `alarm_panel_sync_from_alarmo` is `mode: restart`, also acts when a different command is in flight, and 90 s after any command pushes once if the panel doesn't match Alarmo.
- `alarm_panel_sync_to_alarmo` runs its checks inside `actions`.
- Light bar and arm errors no longer block a push or bedtime.

## Out of scope

iPad page, voice disarm, arrival-blip disarm (pre-mortem risk 7), Hue spots at 22:00, Alarmo entry-time changes.

## Deploy (John)

1. Add `alarm_panel_code` to `/root/homeassistant/config/secrets.yaml` (the Vivint integration's disarm code, in quotes).
2. `./deploy.sh --reload --skip-ci`, then Developer Tools → YAML → Input text.
3. Live test with Alarm Test Mode on: panel Stay/disarm; dashboard arm/disarm and watch the panel; note panel beeps/voice; front door while armed, disarm at the panel, time it against the 30 s entry delay.
4. Expose `script.house_good_night` to Alexa and create the routine.

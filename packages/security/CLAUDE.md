# CLAUDE.md — packages/security/

This file provides guidance to Claude Code (claude.ai/code) when working in `packages/security/`.

---

## Overview

The security package covers the alarm panel (Alarmo), Unifi camera detection/notifications, door/window sensors, locks, and fire alarms. Security automations are more conservative than room automations — prefer explicit conditions over implicit ones, and always use `!secret` for codes and credentials.

---

## Directory Structure

```
packages/security/
├── alarm/                            # Alarmo alarm panel automations
│   ├── alarm_arm_at_bedtime.yaml
│   ├── alarm_arm_when_house_empty.yaml
│   ├── alarm_arm_if_john_away.yaml
│   ├── alarm_arm_away_when_vacation_mode.yaml
│   ├── alarm_disarm_when_house_becomes_occupied.yaml
│   ├── alarm_disarm_when_somebody_arrives_and_house_occupied.yaml
│   ├── alarm_disarm_in_morning.yaml
│   ├── alarm_arm_home_script.yaml
│   ├── alarm_panel_sync_to_alarmo.yaml     # Vivint panel -> Alarmo
│   ├── alarm_panel_sync_from_alarmo.yaml   # Alarmo -> Vivint panel (+ echo helper)
│   ├── alarm_guests_not_armed_at_night.yaml
│   ├── alarm_lock_doors_when_armed.yaml    # Arming locks both doors
│   ├── alarm_guests_still_armed_in_morning.yaml
│   ├── alarm_triggered.yaml          # alarm triggered response
│   ├── alarm_test_mode*.yaml         # test-mode helper, 30 min auto-off, notifications
│   └── panic_button.yaml
├── cameras/
│   ├── camera_notifications/         # global on/off for camera notifications
│   ├── detections/                   # per-camera detection automations
│   │   ├── front_door_camera/
│   │   ├── driveway_front_camera/
│   │   ├── garage_driveway_camera/
│   │   ├── backyard_south_camera/
│   │   ├── backyard_porch_camera/
│   │   ├── backyard_northwest_camera/
│   │   └── backyard_pool_camera/
│   └── detection_notifications/      # how detections become notifications
├── sensors/
│   ├── exterior_door_group.yaml
│   ├── window_group.yaml
│   └── house_locks.yaml
├── lighting/                         # Security lighting (garage flood, etc.)
├── fire_alarm/                       # Smoke/fire detection and response
├── emergency/                        # emergency_active sensor + manual override
├── doors_left_open.yaml
├── windows_left_open.yaml
├── security_unlock_front_door_by_fingerprint.yaml
├── security_status.yaml              # sensor.security_status
└── security_score.yaml               # sensor.security_score
```

---

## Alarm Panel (Alarmo)

The alarm uses the `alarmo` custom integration. Always use `!secret` for the code.

```yaml
# Arm away (house empty)
- action: alarmo.arm
  data:
    mode: away
    code: !secret alarmo_code

# Arm home (bedtime)
- action: script.alarm_arm_home

# Disarm
- action: alarmo.disarm
  target:
    entity_id: alarm_control_panel.alarmo
  data:
    code: !secret alarmo_code
```

### Arm/disarm triggers

| Scenario | Arm/Disarm | Automation |
|---|---|---|
| House becomes unoccupied | Arm away | `alarm_arm_when_house_empty.yaml` |
| Bedtime mode activates (before 22:00: after 5 min) | Arm home | `alarm_arm_at_bedtime.yaml` |
| John leaves (others still home) | Arm home | `alarm_arm_if_john_away.yaml` |
| Vacation mode | Arm away | `alarm_arm_away_when_vacation_mode.yaml` |
| Someone arrives (was empty) | Disarm | `alarm_disarm_when_house_becomes_occupied.yaml` |
| Bedtime ends (20:00-12:00) + first floor in use | Disarm | `alarm_disarm_in_morning.yaml` |
| Only guests home, 23:59 | Arm home (via `script.house_good_night`, time-sensitive push) | `bedtime_mode_guests_on.yaml` (house) |
| Wall panel armed Stay / Away / disarmed | Same on Alarmo (any non-disarmed state disarms) | `alarm_panel_sync_to_alarmo.yaml` |
| Alarmo armed Stay / Away / disarmed | Same on the panel | `alarm_panel_sync_from_alarmo.yaml` |
| Alarmo armed Stay or Away | Lock the front and garage entry doors if closed; push if open or not locked | `alarm_lock_doors_when_armed.yaml` |

`alarm_arm_if_john_away` also needs `input_boolean.cristina_home` on, so guests alone are never armed at 21:30.

### Panel sync (permanent until the panel is replaced)

The Vivint wall panel (`alarm_control_panel.kohbo`) and Alarmo mirror each other so anyone can arm or disarm at the panel with its PIN. Only `armed_home`, `armed_away` and `disarmed` are mirrored; `pending`, `arming` and `triggered` never are.
- **Echo guard:** `input_text.alarm_panel_sync_last` holds our commands from the last 60 s, newest first (`<state>|<epoch>;...`). A panel change that matches one is our own echo: it is skipped and that entry is used up. A real keypad press clears the helper. An empty or malformed helper means act.
- **Outage:** when the panel has been back for 30 s, Alarmo's state is sent to it again. Alarmo always wins.
- **Panel didn't follow:** Vivint ignores a wrong disarm code without an error. 90 s after a command the automation compares the two and pushes if they differ.
- **Pushes:** the new arm/disarm paths push `time-sensitive` (tag `home-security`, url `/dashboard-kohbo/security-alarm-panel`). `script.alarm_arm_home` takes optional `priority` and `message`; the defaults are unchanged.
- **Removal:** delete the two `alarm_panel_sync_*` files and the `alarm_panel_code` secret.

### Alarm triggered response

When the alarm triggers (`alarm_triggered.yaml`), `script.security_alarm_alert` does all of these at once in one `parallel:` block, so the Noonlight cloud call (`continue_on_error: true`) can't hold up the sirens:
- Notify Noonlight (skipped only while `input_boolean.alarm_test_mode` is `on`)
- Sound the sirens
- Play critical TTS announcement
- Flash lights throughout the house, then leave them on until disarm (`keep_lights_on`); `security_alarm_disabled` restores the snapshot the flash took
- Send push notification (`general_notification` at `critical` priority, to everyone)

---

## Camera Detection System

Each camera has its own detection directory with three types of files:

```
detections/{camera_name}/
├── {camera}_proxy.yaml               # template sensor bridging Unifi → HA event
├── {camera}_detections_person.yaml   # automation: person detected
├── {camera}_detections_vehicle.yaml  # automation: vehicle detected
├── {camera}_detections_animal.yaml   # automation: animal detected
└── {camera}_notifications.yaml       # input_boolean: notifications on/off for this camera
```

### Detection → Notification flow

1. Unifi Protect fires an event
2. The `_proxy.yaml` template sensor translates it to an HA state
3. The `_detections_*.yaml` automation fires, calls `script.camera_detection_alert`
4. `camera_detection_alert.yaml` decides notification type based on conditions:
   - Time of day
   - `input_boolean.house_occupied`
   - Whether the detection type warrants critical vs normal notification
   - `somebody_is_outside_bayesian` sensor state

### Camera notification conditions

Detection automations check multiple conditions before notifying:
- Per-camera `input_boolean.{camera}_notifications` — must be on
- Global `input_boolean.camera_notifications` — must be on
- Time-of-day and occupancy context shape notification urgency

---

## Locks

Locks belong to the room they're in (e.g. front door lock → `packages/foyer/`, mudroom lock → `packages/mudroom/`), not centralized in security. The security package only has `sensors/house_locks.yaml` which creates a group sensor for overall lock status.

Arming locks both doors (`alarm/alarm_lock_doors_when_armed.yaml`), only when the door sensor reads closed; disarming never unlocks. Lock unlock by fingerprint is in `security_unlock_front_door_by_fingerprint.yaml` because it's a security concern, not a room concern.

---

## Security Status Score

`sensor.security_score` aggregates the state of all security-relevant entities (locks, doors, windows, alarm) into a single score used on the dashboard security view.

---

## Fire Alarm

`fire_alarm/fire_alarm_triggered.yaml` fires on `binary_sensor.smoke_detector` (Vivint) and runs these at once in one `parallel:` block, so a slow Nest call can't delay the alert:
- Call `script.critical_announcement` — broadcasts to all rooms
- Notify Noonlight (same test-mode gate as the alarm)
- Sound both sirens (`fire_alarm_cleared.yaml` turns them off 1 minute after the smoke clears, unless alarmo is triggered)
- Flash all lights (restored right away when the flash ends)
- Send critical push notification to `devices: "all"`
- Turn off both Nest thermostats (`continue_on_error: true`)

Always use `script.critical_announcement` (not `voice_announcement`) for fire/smoke. It ignores room occupancy and skips the announcement queue: it starts the engine directly at `critical` priority, so it plays overnight and with the house empty. Quiet mode doesn't halve its volume while `binary_sensor.emergency_active` is on.

### Emergency mode

`emergency/` holds `binary_sensor.emergency_active` (on while alarmo is `triggered`, `binary_sensor.smoke_detector` is on, or `input_boolean.emergency_mode` is on), the manual override boolean (auto-off after 10 min, at HA start and on automation reload) and its auto-off automation. While it is on, the announcement engine plays only critical messages and the queue holds the rest. See `packages/announcements/CLAUDE.md`. To test, turn on `input_boolean.emergency_mode` and call `script.critical_announcement`; never trigger the alert scripts, panic or Noonlight.

### Critical pushes

`script.general_notification` always sends `priority: critical`, even when `input_select.notification_level` is `None` (every other priority still respects the level). It is `mode: parallel`, `max: 25`, so a burst of camera pushes can't queue and drop the alarm or fire push. Pushes that share a `tag` replace each other; in parallel mode a quick "alarm disabled" push could land before the "alarm triggered" one and be replaced by it. Other `critical` pushes (the UPS outage alert, the find-my-phone alert) also bypass the level now.

### Volume ceiling

No announcement may set a Sonos volume above 75 (in-ceiling speakers on amps); `critical_announcement` stays at 40. Emergency mode only skips the quiet-mode halving, it never raises the level. `tests/test_emergency_delivery_regressions.py` enforces the ceiling.

### Noonlight, test mode and the alarm off path

- **Noonlight is production and irreversible from HA.** A Noonlight call creates a real dispatch (intruder: `switch.noonlight_alarm`, police; smoke: `noonlight.create_alarm` with `service: fire`) and turning the switch off only flips local state. Cancel it with Noonlight (app, or tell the dispatcher when they call). Never run `security_alarm_alert`, `fire_alarm_alert`, the panic button or an alarmo trigger as a test without test mode on.
- **`input_boolean.alarm_test_mode`** (`alarm/alarm_test_mode*.yaml`): while it is `on`, both alert scripts skip the Noonlight call and log a warning; sirens, lights, voice and pushes still run. `initial: false` is deliberate (it must come back off after a restart); it also auto-offs after 30 minutes, at HA start and on automation reload, and shows a persistent notification while on. Only an explicit `on` skips Noonlight: off, unknown, unavailable or a missing helper all dispatch.
- **Off path:** `security_alarm_disabled` runs on any exit from `triggered` (not only to `disarmed`): alarmo goes back to an armed state when the trigger time ends, and a trigger from `disarmed` ends in `disarmed`.
- **Panic:** the ZHA button triggers `alarm_control_panel.alarmo` (no code needed, honored from `disarmed`; verified read-only in alarmo 1.10.18), so a panic has a disarm path and sets `emergency_active`. Only a known-good alarmo state takes that path; unavailable, unknown or a missing entity runs `security_alarm_alert` directly, so a panic never does nothing. The device trigger id must stay as is. The button hardware is dead (JK-1230), so this path has no live verification yet.
- **Fire push** names the Noonlight cancel path (and says Noonlight was NOT notified in test mode).

# LEARNINGS — packages/security/

## Alert scripts are one `parallel:` block (JK-1165)

`security_alarm_alert` and `fire_alarm_alert` run every action as its own
branch of a single `parallel:` block. Cloud calls (Noonlight, Nest) get
`continue_on_error: true`. Don't put anything in sequence ahead of the
sirens or the announcement.

`continue_on_error` only swallows `HomeAssistantError`. A timeout still
raises, but HA's parallel step (`asyncio.gather(return_exceptions=True)`
in `helpers/script.py`) lets every sibling branch finish first, so it
can't cancel the sirens. It only marks the run as errored.

The fire trigger is `binary_sensor.smoke_detector` (Vivint). It used to
point at a nonexistent `_2` entity, so it could never fire.

## critical_announcement skips the queue (JK-1149)

Since the emergency-mode work (2026-10-30) it starts the engine directly, so `house_occupied` and quiet-before-9am no longer hold a fire or alarm voice message; before that, an overnight fire produced no voice until 9 am. It still relies on Sonos being reachable, so never rely on TTS alone for an emergency.

## Snapshot the leaf lights, not the light group

`scene.create` with `snapshot_entities: light.<group>` saves the group's
single state, which is "on" if any member is on, so the restore turns every
member on. Snapshot `expand('light.<group>')` instead (2026-10-29).

## Dead entity IDs fail silently

A state trigger on a nonexistent entity never errors, it just never fires. `door_left_open` watched `front_door_status` and the porch detections watched `backyard_porch_camera_*_detected` (live: `front_door`, `backyard_porch_*_detected`). Copy IDs from the working sibling camera and check them against the registry.

## Event triggers have no `trigger.from_state`

`door_left_open` also fires on a `timer.finished` event (the re-alert after a snooze). Its messages used `trigger.from_state`, so the run errored and the re-alert never spoke or pushed. They now name the open doors from the `open_doors` variable. Templates shared across state and event triggers can't use `from_state` (2026-10-29).

## Camera alerts mute on activity, not a clock

`camera_notifications_deactivate` used to mute alerts at sunrise+15 and after
30 min in Auto, so a quiet morning with nobody outside had no camera alerts.
Since 2026-10-29 (JK-1123) only an exterior door, the garage, an arrival or
the house becoming occupied mutes them; the activate side (Away, sunset, 22:00,
bedtime, doors closed 45 min) is unchanged. Both flip pushes are `passive`.

## Critical pushes bypass the notification level (JK-1149, PR 2)

`general_notification` used to stop at `notification_level == None` before it read the priority, and was `mode: queued` (max 10), so a camera burst could push the alarm out. Critical now always passes and the script is `mode: parallel` (max 25). The fire push goes to `all`. Same-tag pushes can now race (see `packages/security/CLAUDE.md`). Caller audit (2026-10-30): the only same-tag pair across scripts is `home-security-alarm` (alarm triggered, then alarm disabled), which is meant to replace the first.

## Alarm lifecycle (JK-1149, PR 3)

**Gate on `state`, not a template.** The Noonlight branch is `if: state alarm_test_mode on` / `then: log` / `else: dispatch`. A state condition on a missing or unavailable helper is false and never raises, so the dispatch runs. A template condition that errors would be treated as false and could skip the dispatch.

**Smoke requests fire, intruder requests police.** `switch.noonlight_alarm` always requests `police`, so the fire branch calls `noonlight.create_alarm` with `service: fire` (no-ops if an alarm is already active; the switch still turns on via the created event, so the turn_off path works). Noonlight cancel isn't in the component.

**Alarmo leaves `triggered` for an armed state when the trigger time ends** (`disarm_after_trigger` is off), so `security_alarm_disabled` watches `from: triggered`, not `to: disarmed`. A trigger from `disarmed` ends in `disarmed` (3600 s).

**The panic button hardware is dead (JK-1230).** The alarmo path is verified statically and by reading alarmo's source only.

## Lights, sirens and panic (JK-1149, PR 4)

**Intruder keeps the lights on; fire restores.** `alarm_flash_lights` takes `keep_lights_on` (intruder passes true); with it the final restore is skipped, the 10 toggles end with the lights on, and `security_alarm_disabled` restores the snapshot (`scene.turn_on`, `continue_on_error`: the scene is runtime-only and is gone after a restart). The fire path and tests restore at the end of the flash.

**Fire sirens need their own off path.** `security_alarm_disabled` only runs on an alarmo exit from `triggered`, which fire never causes, so `fire_alarm_cleared` turns the sirens off a minute after the smoke detector reads `off` (also from `unavailable`; skipped while alarmo is triggered). The reverse is guarded too: disarming the intruder alarm leaves the sirens on while smoke is still detected. Alarm test mode does not silence the sirens, only Noonlight.

**Fall back on anything unknown.** Panic takes the alarmo path only in a known-good alarmo state, because a state condition on a missing entity is false and would otherwise skip the alert. The engine clamp tests NaN explicitly (`float('nan')` parses, and `min`/`max` with NaN are order-dependent).

## Morning disarm is bounded and re-checked (JK-1118)

`alarm_disarm_in_morning` starts on bedtime ending, and a night arrival can end bedtime, so its old "after 05:00" start was true until midnight. It now starts only 05:00 to 12:00 and, after the wait for first-floor occupancy (up to 2.5 h), checks bedtime off, `armed_home` and occupied again before `alarmo.disarm`. There is no clock re-check after the wait on purpose: a late-morning wait should still disarm, not leave the house armed all day. Every failed check ends the run with the panel untouched.

## Safety device alerts watch the state, not the event (JK-1231)

`sensor.safety_devices_attention` (sensor_health) feeds the push in `packages/system/alerts/safety_device_*.yaml`. Things that cost a review round:

- **Trigger-based template entities restore only state, name, icon and picture.** Custom attributes are gone after a restart, so the sensor cannot remember how long a device was down. `last_changed` also restarts for every entity at boot. The one-hour debounce doubles as the start grace; the price is a possible repeat push an hour after a restart.
- **A state-template error makes the entity `unavailable`; an error in the trigger's `variables` leaves it stale.** A watcher on `unavailable` alone misses the second. The watcher checks `last_reported` too.
- **`rollup.count` is `str.count` when the JSON fails to parse.** Use `rollup['count']` and guard with `is mapping`.
- **`quiet_mode` is "somebody is in bed", not "night".** Midday naps hold the daytime paths; 09:00 is the only unconditional one.
- **The label is a cadence, not a mute.** `known_issue` devices stay in the list and push on Mondays; the new-device rule ignores a label change.
- Lock and cover battery is skipped by decision, but `lock.garage_entry_door` does have one.

- **`last_changed` is not an attribute (2026-10-30, PR #124).** `state_attr(x, 'last_changed')` is always `None`, so a time-since check built on it always passes. Use `states.x.last_changed` instead. The backyard kitchen-door guard was silently dead because of this.

## Protect freeze watchdog: threshold and reload side effects (2026-10-30)

Detect a frozen Protect feed from the camera **motion** sensors, which change about 75 times an hour; person and vehicle are too sparse. The threshold is 6 h, not 3: quiet nights reach 4.5 h, the freezes lasted over 24 h. A Protect reload takes every sensor unavailable then back to off, so `wait_for_trigger` on those sensors needs `not_from`/`not_to` unavailable and unknown or the reload itself reads as recovery. Triggers on `to: "off"` (garage evening auto-lock, garage flood-light off) also fire on that transition; both re-check their conditions, so they were left without a guard. Restored sensors start with `last_changed` = restart time, so the stale sensor is blind for 6 h after a restart.

## Camera credential rotation and Frigate MQTT (2026-10-31)

Rotating the Protect RTSP credentials changes every channel's stream address. HA's Protect cameras then fail with "Error opening stream" and go unavailable until the Protect config entry is reloaded; the event sensors are unaffected. The same day, Frigate was moved to the MQTT broker HA actually listens on (JK-1234). Before that, Frigate's `*_occupancy` sensors had never changed, because Frigate published to a different broker that HA didn't connect to. They are a working fallback for Protect detections now.


## Timer duration changes need a timer reload (2026-11-02)

`deploy.sh --reload` reloads automations, scripts and rest_command, not timers. After changing a timer's `duration`, reload timers (Developer Tools → YAML, or `timer.reload`). A snooze already running keeps its old duration until it finishes, and `restore: true` carries that across a restart.

**Bedtime false start, 2026-12-12.** Someone else on John's side flipped `binary_sensor.john_in_bed` on for 3 s; the "Just Laid Down" trigger skipped the 5 s hold and marked John in bed, bedtime started and the alarm armed at once. John ended bedtime by hand, but the disarm was morning-only, so the garage door tripped the alarm. Now: John in bed needs the Bayesian held 15 s on every path; `alarm_arm_at_bedtime` waits 5 min for bedtimes that start before 22:00; and `alarm_disarm_in_morning` runs 20:00-12:00, still behind the first-floor wait, so ending bedtime at night disarms once someone is downstairs. This reverses the "05:00 start" note above on John's call.

## Vivint panel sync: wrong code is silent, cloud echoes (2026-12-27)

- A Vivint disarm with the wrong code does nothing and raises nothing. The only sign is the panel staying armed, so the sync checks 90 s later and pushes.
- The panel reports our own commands back late. Remembering only the last command is not enough: after a quick disarm and re-arm, the late `disarmed` echo doesn't match the newest command and would disarm the house. The helper keeps every command from the last 60 s, and each one is used up by its echo; otherwise a PIN entered soon after is mistaken for the old echo.
- While a command is in flight the panel still shows the old state, so "panel differs" alone drops a quick re-arm.
- In a `queued` automation, top-level conditions run at trigger time. The checks live in `actions` so a second keypad press sees the result of the first.

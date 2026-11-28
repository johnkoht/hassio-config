---
title: Nest Not Heating Alert
slug: nest-not-heating-alert
status: shipped
created: 2026-11-28
has_pre_mortem: true
has_review: true
has_prd: true
---

# Nest Not Heating Alert

## Problem

On 2026-11-28, HA took the main floor Nest out of eco at 05:00 and set it to heat at 74°. The Nest then reported `idle` for three hours while the room cooled from 71° to 69°. On the four mornings before, it started heating within seconds. Nothing told anyone, and the family woke up to a cold house. The cause is on the Nest side (likely low battery or a Nest-side hold), so HA can't prevent it, but it can notice it.

## Goal

When either Nest is in heat mode, out of eco, at least 2° below its setpoint and still not heating after 30 minutes, John gets a time-sensitive push that names the thermostat.

## Approach

One automation, `packages/climate/climate_nest_not_heating_alert.yaml`, with two template triggers: `main_floor` for `climate.nest_main_floor` and `second_floor` for `climate.nest_2nd_floor`. Each trigger holds `for: 30 minutes` while all of these are true:

- the state is `heat`;
- `preset_mode` is not `eco`;
- `hvac_action` is `idle`;
- `current_temperature` is at least 2 below `temperature`.

The template guards both temperatures with `is number`, so a missing or null attribute reads as false.

- A template trigger fires once each time it goes from false to true. A stuck Nest therefore sends one alert, and a second alert only comes after it recovers and gets stuck again.
- **No conditions.** `input_boolean.climate_automations` is the smart controller's master switch, and this alert is a device watchdog, so it doesn't depend on that switch. There's no occupancy check either: when nobody is home the Nests are in eco, which the trigger already excludes.
- **Action:** `script.general_notification`, with:
  - title "Nest not heating";
  - a message naming the floor, the current temperature and the setpoint, and suggesting the Nest app's Energy history and battery check;
  - `devices: "jk"`;
  - `priority: "time-sensitive"`;
  - the URL of that thermostat's section of the climate dashboard.
- **Mode:** `mode: queued`, so the two floors can't drop each other's alert.
- **Why 30 minutes:** the Nest normally starts heating within seconds of a setpoint change. Thirty minutes is long enough to ride out a short delay, and soon enough to act before wake-up.

## Tasks

1. Add `packages/climate/climate_nest_not_heating_alert.yaml` as described, in modern syntax with a short header.
2. Add `tests/test_climate_nest_not_heating_alert.py` with:
   - a structural check that both thermostats are covered, the hold is 30 minutes, the time-sensitive priority is set, the eco exclusion is present and there is no `climate_automations` condition;
   - a render test of the trigger template with Jinja for five cases: today's case (heat, preset none, idle, 69 vs 74) is true; heating, eco, only 1° below, or a null setpoint (heat_cool) are each false without error;
   - a sabotage check: drop the `idle` clause, and the "heating" case goes red.
3. Add one line to `packages/climate/LEARNINGS.md` on the 2026-11-28 incident, what the alert covers and what it doesn't. A Nest that reports `heating` while the furnace never fires isn't caught.

## Risks

- **False alarm after a big setpoint jump.** A Nest heating a large gap reports `heating`, not `idle`, so this shouldn't happen. If a Nest cycles to idle mid-recovery for more than 30 minutes, that is the case worth hearing about anyway.
- **Attribute names.** SDM Nest uses `hvac_action`, `current_temperature` and `temperature`; live history on 2026-11-28 confirms all three. In `heat_cool` mode `temperature` is null, and the template reads null as false. The thermostats are only in `heat` this season.
- **Cool season.** The alert is heat-only. A cooling version can wait until summer.
- **Stale Nest state.** The integration gets `hvac_action` over Pub/Sub. If Pub/Sub stalls, a stale `idle` could send a false alert. That's acceptable, because a stall is worth looking into anyway.
- **Reload resets the 30 minutes.** An automation reload or an HA start restarts the `for:` timer, so a deploy during a fault delays the alert.
- **Blind spot.** If the Nest calls for heat and reports `heating` but the furnace never fires, there's no alert. That needs a separate "temperature keeps falling while heating" check.
- **Push not seen at 5:30.** A notification level of `None` or an overnight Focus mode may hold a time-sensitive push. That's John's phone setting; the alert can't fix it.

Deploy: `./deploy.sh --reload --skip-ci`; only automations change.

On approval → /approve → /ship nest-not-heating-alert

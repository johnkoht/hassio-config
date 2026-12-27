---
title: Guest Stay Alarm and Bedtime
slug: guest-stay-alarm
status: in-progress
created: 2026-12-27
has_pre_mortem: true
has_review: true
has_prd: true
---

# Guest Stay Alarm and Bedtime

## Problem

Bedtime and the alarm follow the two adults' beds. When only guests are home, bedtime never starts: `bedtime_mode_on` needs an adult home, and `bedtime_mode_vacation_on` needs an empty house. The alarm still arms at 21:30 through `alarm_arm_if_john_away`, and since bedtime never ends, `alarm_disarm_in_morning` never runs. Guests also have no simple way to arm or disarm.

## Goal

With only guests home, the house goes to bed and arms at 23:59, disarms in the morning, and guests can arm or disarm at the wall panel with a PIN at any time.

## Approach

"Only guests home" means `house_occupied` is on and both `person.john_koht` and `person.cristina_falbo` are known and not home. It is derived, so there is no mode to remember to turn on or off. It also covers an evening out with a sitter: if both adults are still out at 23:59, bedtime starts, and `bedtime_mode_off_on_arrival` ends it when one gets home.

The wall panel (`alarm_control_panel.kohbo`) is only a keypad. Alarmo stays the real alarm. Two small automations mirror state, one in each direction, and each acts only when the other side differs.

The sync is permanent and applies whoever is home, until the panel is replaced. The bedtime and alert parts apply only with guests home.

Checked 2026-12-27: arming to Stay and disarming at the panel both reached Home Assistant.

## Tasks

1. **Bedtime at 23:59** - new `packages/house/bedtime_mode/bedtime_mode_guests_on.yaml`. Time trigger, only-guests-home condition, bedtime still off: calls `script.house_good_night` (task 6). The existing automations then lock the front door, end bedtime at 06:30 and disarm once the first floor is in use. `bedtime_mode_vacation.yaml` stays as is for an empty house.
2. **No 21:30 arming with only guests home** - add a condition to `alarm_arm_if_john_away` so it still runs when Cristina is home, but leaves guests to task 1 or the panel.
3. **Panel to Alarmo** - new `packages/security/alarm/alarm_panel_sync_to_alarmo.yaml`. Panel goes to `armed_home`, `armed_away` or `disarmed` (never from `unknown` or `unavailable`): do the same to Alarmo if it differs. Stay uses `script.alarm_arm_home`. Disarm must also work while Alarmo is `pending` or `triggered`, and resets the front door LED like the other disarm automations. Each arm or disarm sends John one time-sensitive push that says it came from the panel.
4. **Alarmo to panel** - new `packages/security/alarm/alarm_panel_sync_from_alarmo.yaml`. Alarmo goes to `armed_home`, `armed_away` or `disarmed`: set the panel if it differs. `pending` and `triggered` are not mirrored. No push, since this only copies a change that already happened. Disarming needs a new `alarm_panel_code` secret, with a placeholder in `secrets.fake.yaml`.
5. **Alerts to John** - new `packages/security/alarm/alarm_guests_attention.yaml`. With only guests home, send a time-sensitive push if the alarm is not armed at 00:15, or is still armed at 09:30.
6. **Good night script** - `script.house_good_night` (alias "House Good Night"), called by the Alexa Routine and by task 1. If Alarmo is disarmed it arms home first, with a time-sensitive push, then turns on bedtime. Arming first means `alarm_arm_at_bedtime` finds it armed and does not arm or push again, and it works at any hour. Alexa speaks the reply from the Routine. No voice disarm.
7. **Push priority** - `script.alarm_arm_home` gets an optional `priority` and `message`, defaulting to today's passive push, so the new callers send one time-sensitive push instead of two. Existing automations, including the morning disarm, keep their passive pushes.
8. **Christmas lights off at 22:00 (temporary)** - new `packages/holidays/christmas/lights/christmas_lights_off_at_ten.yaml`, separate from the guest logic. Every night at 22:00, whoever is home, turn off `input_boolean.christmas_active`, `switch.christmas_lights` (trees and playroom) and `switch.front_yard_holiday_decorations`. Turning the boolean off also runs the existing 3 minute retry in `turn_off_christmas_lights`, and `christmas_activated` cannot turn it back on after 22:00. A date condition stops it after 2027-01-07, the end of the season, so it does not return next December. The front yard Hue spots are not included. Delete the file after the season.
9. **Docs and tests** - update `docs/AUTOMATIONS.md`, the house and security LEARNINGS, and add tests for the conditions and the sync state mapping.

## Needs John

- Add `alarm_panel_code` to `secrets.yaml` on the host before the deploy. A new secret is only a file edit; no restart should be needed.
- Test at the panel after the deploy: Stay, disarm, then arm and disarm from the dashboard and watch the panel follow. Then open the front door while armed and disarm at the panel within the 30 second entry delay.
- After the deploy, expose `script.house_good_night` to Alexa, then create a Routine: phrase "good night", action Smart Home > Scenes > House Good Night, plus a spoken reply.
- Give the guests a panel PIN.

## Risks

- **A late echo flips the alarm back.** The panel syncs through a cloud service, so an old "armed" can arrive after Alarmo was disarmed. Mitigation: ignore a panel arm within 30 seconds of an Alarmo disarm. Panel disarms are never ignored.
- **The cloud or internet is down.** The panel stops controlling Alarmo. The morning disarm still runs locally; the dashboard is the fallback.
- **Someone is up before 06:30 or first comes down after about 09:00.** The alarm is still armed. They disarm at the panel, and the 09:30 alert covers a miss.
- **Bedtime starts while someone is still up.** Living areas go to Off, which also turns off the family room TV. See decision 2.

## Decisions

1. Skip the 21:30 arming with only guests home? Recommended: yes. Otherwise a guest who opens a patio door after 21:30 sets off the alarm.
2. If the family room TV is still on at 23:59, start bedtime anyway or wait for it to go off? Recommended: start anyway, as asked, for v1.

## Not in v1

- A simple iPad page for guests.
- Voice disarm.
- Changing the front yard Hue spots, which follow the outdoor lighting schedule.
- Removing the panel sync when the panel is replaced: delete the two sync files and the `alarm_panel_code` secret.

On approval → /approve → /ship guest-stay-alarm

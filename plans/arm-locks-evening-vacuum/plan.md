---
title: Lock doors on arming, and a temporary 9 PM vacuum
slug: arm-locks-evening-vacuum
status: in-progress
created: 2026-12-27
has_pre_mortem: true
has_review: true
has_prd: true
---

# Lock doors on arming, and a temporary 9 PM vacuum

## Problem

Arming the alarm doesn't lock the doors. The locks follow bedtime, an empty house and their own timers, so arming Stay at the wall panel can leave a door unlocked.

The nightly vacuum starts 30 minutes after bedtime (or at 01:01), and that timing is written into the automation, so there is no setting to change. It should run at 21:00 for now, in the kitchen and family room only.

## Goal

Both house doors lock whenever the alarm arms, with an alert if one can't. The vacuum cleans the kitchen and family room at 21:00 until the temporary file is removed.

## Approach

Trigger the locks on Alarmo rather than the panel. The panel and Alarmo now mirror each other, so this covers the panel, the dashboard, bedtime and voice, and still works if the panel is offline.

Use a separate temporary vacuum automation instead of editing the nightly one, so going back means deleting one file. The nightly automation is already switched off and stays off meanwhile. The old `clean_kitchen_and_family_room_temp` automation can't be reused as is: it sends room numbers from an earlier vacuum map.

## Tasks

1. **Lock on arming** - new `packages/security/alarm/alarm_lock_doors_when_armed.yaml`. When Alarmo goes to `armed_home` or `armed_away`, lock the front door (`script.front_door_lock_with_retry`) and the garage entry door, each only if it is unlocked and its door sensor reads closed. Push John, time-sensitive, if a door is open or the garage entry door hasn't locked after 45 seconds. The front door script already sends its own failure push. Disarming never unlocks anything.
2. **Vacuum at 21:00 (temporary)** - new `packages/vacuums/main_level/main_level_vacuum_nine_pm_temp.yaml`. Daily at 21:00, `script.main_level_vacuum_clean_selected_rooms` with kitchen and family room. Honors Skip Tonight and entertainment mode. The script already requires a docked vacuum and an open Jr. Suite door.
3. **Tests and docs** - triggers, open-door and already-locked cases, room list; security and vacuum docs and learnings.

## Risks

- Deadbolt thrown with the door open: skipped using the door sensors, with a push instead.
- Jr. Suite door closed at 21:00: the vacuum's dock is in there, so that night is skipped, as it is today.
- Two cleans in one night if the nightly automation is switched back on while the temporary one exists: noted in the file header.

On approval → /approve → /ship arm-locks-evening-vacuum

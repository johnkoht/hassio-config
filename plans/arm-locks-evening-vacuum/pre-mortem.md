## Pre-Mortem: Lock doors on arming, and a temporary 9 PM vacuum

### Risk 1: Locking on a restart or reload (HIGH)
**Problem**: Alarmo restores its state after a restart, so a plain `to: armed_home` trigger could fire and lock doors on every restart.
**Mitigation**: `not_from: [unknown, unavailable]` on the trigger, matching the panel sync.
**Verification**: Test asserts not_from on the trigger.

### Risk 2: Throwing the deadbolt with the door open (HIGH)
**Problem**: A bolt thrown on an open door can jam it, or block the door from closing.
**Mitigation**: Lock each door only when its contact sensor is `off` (closed): `binary_sensor.front_door` and `binary_sensor.interior_garage_door`. If it's open, push John instead.
**Verification**: Test asserts each lock branch is gated on its door sensor and that the open case pushes.

### Risk 3: Front door script blocks the garage door (MEDIUM)
**Problem**: `script.front_door_lock_with_retry` can take up to 3 x 45 s. Calling it inline would delay the garage entry door.
**Mitigation**: Run the two doors in one `parallel:` block.
**Verification**: Test asserts a parallel block with one branch per door.

### Risk 4: Snooze during the 9 PM clean never resumes (MEDIUM)
**Problem**: The snooze script docks the vacuum and relies on the nightly automation's snooze trigger to restart it, but the nightly automation is off.
**Mitigation**: The temporary automation also triggers when the snooze ends, gated to 21:00 to 23:00.
**Verification**: Test asserts the snooze trigger and the time window.

### Risk 5: Two cleans a night (LOW)
**Problem**: If someone turns Nightly Cleaning back on while the temporary file exists, the vacuum runs at 21:00 and again after bedtime.
**Mitigation**: The header says to delete this file when Nightly Cleaning goes back on. Accepted.

### Risk 6: Privacy (HIGH)
**Problem**: The public repo must not hint at who is home or for how long.
**Mitigation**: Neutral wording ("temporary"), no end date, grep the diff before pushing.

## Summary
Total risks: 6. CRITICAL: none.

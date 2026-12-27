## Pre-Mortem: Guest Stay Alarm and Bedtime

No expertise profiles exist (`.build/expertise/` absent). Loaded instead: `packages/security/CLAUDE.md`, `packages/security/LEARNINGS.md`, `packages/house/LEARNINGS.md`, `packages/holidays/LEARNINGS.md`, the Vivint `alarm_control_panel.py` on epicurus.

### Risk 1: A stale panel disarm echo fails open (HIGH)

**Problem**: The plan ignores only stale panel *arm* echoes and says panel disarms are never ignored. But if Alarmo is disarmed and re-armed within seconds (dashboard, or "good night" right after a morning disarm), the sync sends the panel disarm then arm. Vivint updates come through the cloud, so a late `disarmed` from the first command can land after Alarmo is armed again, and the panel-to-Alarmo sync would disarm the house.

**Mitigation**: Recognize our own echoes in both directions. `alarm_panel_sync_from_alarmo` records what it last sent the panel and when, in `input_text.alarm_panel_sync_last` (`<state>|<timestamp>`). `alarm_panel_sync_to_alarmo` ignores a panel change to the state we sent within the last 60 s. Any other panel change is a person at the keypad and is mirrored. This replaces the plan's 30 s arm-only guard.

**Verification**: A test asserts the to-Alarmo condition reads the helper and compares state and age; a template unit test covers "same state within 60 s → ignore", "different state → mirror", "same state after 60 s → mirror".

---

### Risk 2: Disarming the panel silently does nothing with a wrong code (HIGH)

**Problem**: Vivint's `async_alarm_disarm` disarms only when the code equals the integration's configured disarm code, and returns without error otherwise. A typo in `alarm_panel_code` leaves the panel armed after every morning disarm, so the guest sees "armed" and the next panel press re-arms Alarmo.

**Mitigation**: After a disarm command, wait up to 90 s for the panel to report `disarmed`; on timeout, send John a time-sensitive push naming the likely cause. The secret goes in by John's hand, after he copies it from the Vivint integration options.

**Verification**: The from-Alarmo automation has a `wait_template` + timeout branch with a push. Live test after the deploy: disarm from the dashboard, watch the panel follow.

---

### Risk 3: "Good night" during the day leaves the house in Bedtime until morning (HIGH)

**Problem**: `bedtime_mode_off` only ends bedtime between 05:00 and 12:00. If anyone says "Alexa, good night" in the afternoon, the house arms, goes to Bedtime (rooms Off, TV off) and stays there until the next morning.

**Mitigation**: `script.house_good_night` acts only between 19:00 and 05:00; outside that window it does nothing and sends John a passive push saying it was refused.

**Verification**: A test asserts the time condition (`after: "19:00:00"`, `before: "05:00:00"`) is the script's first step.

---

### Risk 4: The sync reacts to restarts and integration reloads (MEDIUM)

**Problem**: Vivint goes `unavailable` on a restart or cloud blip and comes back in its real state; Alarmo restores. A trigger without guards would mirror `unavailable → armed_home` and could re-arm or disarm.

**Mitigation**: Both sync triggers use `not_from: [unknown, unavailable]`, and both re-check the other side's current state before acting. Only `armed_home`, `armed_away` and `disarmed` are mirrored; `arming`, `pending` and `triggered` never are.

**Verification**: Tests assert the `not_from` lists and the `to:` lists on both triggers.

---

### Risk 5: Push spam or doubles (MEDIUM)

**Problem**: John asked for time-sensitive pushes on every arm and disarm from the new automations. A panel arm runs `script.alarm_arm_home`, which already pushes passively, so a naive add gives two pushes. The from-Alarmo copy would add a third.

**Mitigation**: Task 7 (optional `priority` and `message` fields on `script.alarm_arm_home`, defaults unchanged). Panel arms call it with `time-sensitive`; the from-Alarmo sync never pushes, except the Risk 2 failure push. `house_good_night` arms through the script with `time-sensitive`, so `alarm_arm_at_bedtime` finds the house armed and does not push again.

**Verification**: Tests assert each new automation has exactly one `general_notification` per path, with `priority: time-sensitive`; existing callers still pass no priority.

---

### Risk 6: The 21:30 change misses the intent (LOW)

**Problem**: "Skip when only guests are home" can be written several ways.

**Mitigation**: Add one condition to `alarm_arm_if_john_away`: `input_boolean.cristina_home` is `on`. That is the only case where it still adds anything (an empty house is armed by `alarm_arm_when_house_empty`).

**Verification**: A test asserts the condition.

---

### Risk 7: An arrival blip disarms at night (LOW, pre-existing)

**Problem**: `alarm_disarm_when_somebody_arrives_and_house_occupied` disarms when a guest with unlock privilege goes `not_home → home`. A tracker blip for a guest already in the house could disarm overnight. Guests' arrivals are gated on iPhone detect, which reduces this.

**Mitigation**: None in v1. The Alarmo-to-panel sync means the panel would show the disarm, and John gets no push for it today. Logged as a follow-up.

---

### Risk 8: Secrets and deploy order (MEDIUM)

**Problem**: A `!secret alarm_panel_code` that is missing on the host fails the config check and blocks the deploy. CI copies `secrets.fake.yaml`, so it needs the placeholder.

**Mitigation**: Placeholder in `secrets.fake.yaml`. John adds the real value to `/root/homeassistant/config/secrets.yaml` before the reload. Deploy with `--skip-ci`, never a bare `--check`. `deploy.sh --reload` does not reload input_text, so the new helper needs Developer Tools → YAML → Input text after the deploy.

**Verification**: Local `tests/run.sh` passes with the fake secrets; deploy notes in the ship report list the input_text reload.

---

### Risk 9: Docs drift (LOW)

**Mitigation**: Update `packages/security/CLAUDE.md` (arm/disarm table), `docs/AUTOMATIONS.md`, `packages/house/LEARNINGS.md`, `packages/security/LEARNINGS.md`, `packages/holidays/LEARNINGS.md` (temporary 22:00 off).

---

## Summary

Total risks identified: 9
Categories: integration, backward compatibility, scope, environment/config, test complexity, documentation
CRITICAL risks: none. Risks 1-3 are HIGH and their mitigations are folded into the PRD.

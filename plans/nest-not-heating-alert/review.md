## Review: Nest Not Heating Alert

**Type**: Plan
**Review Path**: Quick (3 tasks, 2 new files plus one doc line, no architectural decision)
**Complexity**: Small
**Recommended Track**: express (`/ship lite`)

### Concerns

1. **Wrong gate (must fix).** `input_boolean.climate_automations` is the smart controller's master switch ("Climate - Smart Automations", `packages/climate/smart/helpers/climate_smart_switches.yaml:8`), and 11 smart-controller files read it. This alert watches the Nests for a device fault, which has nothing to do with the smart controller. With the switch off (for example, if John pauses the trial), the alert would go quiet even though the old Nest Eco/resume automations still drive the thermostats.
   - Suggestion: drop the condition. The alert needs no gate beyond its trigger. Eco and away are already excluded, because away puts the Nests in eco.
2. **Stale SDM state (accept).** The Nest integration gets `hvac_action` over Pub/Sub. If Pub/Sub stalls (as in the 09-29 migration history), a stale `idle` could look like a fault while the house is actually heating. The cost is a false push, and an investigation is warranted anyway.
   - Suggestion: one line in Risks.
3. **Restart and reload reset the 30 minutes (accept).** A template trigger's `for:` timer restarts on an automation reload or HA start, so a deploy in the middle of a fault delays the alert by up to 30 minutes. That's acceptable; note it.
4. **A blind spot to state plainly.** If the Nest calls for heat (`heating`) but the furnace never fires, there's no alert. A room that keeps falling while the Nest reports `heating` is a separate case for later. Saying so keeps the alert from being read as cover for furnace faults.

### AC Validation Issues

None. The render test cases are concrete: today's readings are true, and heating, eco and a 1° gap are false.

### Test Coverage Gaps

- Add a render case where `temperature` is null (heat_cool): it must be false and must not raise an error.
- Add a structural assertion that the alert has no `climate_automations` condition (pins concern 1).

### Strengths

- The trigger is built from the exact signal seen on 2026-11-28 (heat, preset none, idle, 5° below for 3 hours). Four normal mornings show heating within seconds, so 30 minutes leaves plenty of margin.
- A template trigger fires once per false-to-true transition, which gives one push per incident without a cooldown helper.
- Eco is excluded, so bedtime (67) and away never false-alarm.

### Devil's Advocate

**If this fails, it will be because...** the push is lost or ignored at 5:30 am. `general_notification` blocks everything below `critical` when `input_select.notification_level` is `None`, and an overnight Focus mode might hold a time-sensitive push. The alert would fire and nobody would see it before waking up cold, which is today's outcome.

**The worst outcome would be...** a false sense of cover: a real fault on a frigid night (frozen pipes) goes unnoticed because everyone assumes "the Nest alert would have told us". This alert catches only the idle-thermostat failure, so the blind spot (concern 4) belongs in the docs.

### Verdict

- [ ] Approve
- [x] Approve with suggestions
- [ ] Approve pending pre-mortem
- [ ] Revise

### Suggested Changes

**Change 1**: Gate
- **What's wrong**: the alert is gated on the smart controller's master switch.
- **What to do**: remove the `climate_automations` condition, and add a test that it isn't there.
- **Where to fix**: plan Approach (the "Conditions" bullet) and Tasks 1–2.

**Change 2**: Risks
- **What's wrong**: three risks are missing: stale Pub/Sub state, the `for:` reset on reload, and the furnace-fault blind spot.
- **What to do**: add one line for each. The furnace blind spot also goes in the LEARNINGS line.
- **Where to fix**: plan Risks; Task 3.

**Change 3**: Tests
- **What's wrong**: there's no null-setpoint render case.
- **What to do**: add a `temperature: None` case that renders false.
- **Where to fix**: plan Task 2.

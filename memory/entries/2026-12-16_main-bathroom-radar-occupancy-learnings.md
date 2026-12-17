# Main bathroom radar occupancy: learnings (2026-12-16)

Hotfix, PR #252. Reviewer approved on the first round. Suite: 2650 passed, 4 tests new. Deployed with an automation reload.

## What changed
- `main_bathroom_not_occupied` now needs the radar target off; `main_bathroom_occupied` accepts radar on alone.

## Learnings
- A sensor listed as a trigger isn't necessarily honoured: the radar triggered both automations but appeared in neither's conditions, so the PIR occupancy going off cleared the room with the radar on.
- Of four clears that day, only one was wrong; the recorder's context ids (automation_triggered + call_service in the same context) named the trigger for each.
- BLE room presence in the bathroom only pulses a name for seconds at a time; it can't hold a room.

## Follow-ups
- A radar stuck on now holds the room until house empty/Away/restart. Watch the key-sensor health group.

# Nest not heating alert: learnings (2026-11-28)

Shipped with the full `/ship`, covering review, pre-mortem, build and review. There were 3 tasks, done in one developer pass, and the reviewer approved on the first round. The suite now passes with 2556 tests, 5 of them new.

## What changed
- `climate_nest_not_heating_alert` is a time-sensitive push sent when a Nest has been in heat, out of eco, idle, and 2° or more below its setpoint for 30 minutes.
- It came from 2026-11-28. HA took the main floor Nest out of eco at 05:00 and set it to 74. The Nest stayed idle for 3 hours, from 71° down to 69°.

## Learnings
- To find a climate failure, diff the same morning across several days of history. Four normal mornings showed heating within seconds, which pointed to the device rather than HA.
- A watchdog must not be gated on a feature switch. The review caught a `climate_automations` gate, which is the smart controller's master switch.
- In a template, guard numeric attributes with `is number`, not `float(0)` on both sides. Defaults on both sides can make a false comparison come out true.

## Follow-ups
- Blind spot: a Nest that reports `heating` while the furnace never fires is not caught.
- `heat_cool` and `unavailable` are silent by design.

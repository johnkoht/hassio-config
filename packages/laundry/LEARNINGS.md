# LEARNINGS — packages/laundry/

## Manual override latch (JK-1145)

`laundry_room_lights_motion_on` never checked `laundry_room_lighting_automations`, so the toggle did nothing; it now does (live value was on, so no change at deploy). The flag is hand-only. A hand change to `light.laundry_room_main_lights` sets `laundry_room_lights_manually_toggled` (`laundry_room_lights_manual_change`); `laundry_room_lights_reset_manual_toggle` clears it (empty 30 s, room Off, house empty). `laundry_room_not_occupied` no longer re-enables the flag.

Gated by the latch (on-type): `laundry_room_lights_motion_on`. `laundry_room_lights_off`: room Off bypasses both flags; vacancy needs the hand flag, and the house flag is now a condition (it was only a trigger). The room id is `laundry_room`; the package directory is `laundry`.

`laundry_room_lights_auto` is written by motion_on and lights_off but read nowhere, so manual_change does not touch it.

Left alone: `laundry_room_occupied` triggers on `switch.laundry_room_main_lights`, which may not exist (the lights are `light.`); not part of this change.

## Occupancy-off listeners (checked for JK-1219)

`laundry_room_mode_off` now also turns `laundry_room_occupied` off at house empty, Away, bedtime and restart. Listeners of occupancy going off: `laundry_room_lights_off` (lights already go off on the Off mode at those times), `laundry_room_lights_reset_manual_toggle`. The first-floor area sensors only read the state; washer/dryer automations do not use it.

## Price nightlight (JK-999)

`laundry_room_nightlight_price_color` colours `light.laundry_room_nightlight` by `sensor.energy_price_tier` only while the light is already on. The tier flaps with the 5-minute price feed, so the tier and negative triggers need `for: 10 min`. The tier sensor renders an unavailable price as `low` (green), so the automation also requires the price to be a number. The tier's `color` attribute is CSS variables; the RGB map lives in the automation's `tier_colors` variable, and the validity condition checks the tier is a key of it, so a new tier does nothing instead of erroring. The toggle `laundry_room_price_nightlight` is hand-only with no `initial:`.

## Walking in mid-fade (2026-12-06)

The Inovelli fades off in hardware while HA already shows `off`. Motion mid-fade relit it at the faded level, then the switch's own on→on brightness reports (fresh, parentless contexts, +5–7 s) set the manual latch, so it stayed dim. `motion_on` now asks for `brightness_pct: 100`; `manual_change` ignores brightness reports within 15 s of `lights_off`/`motion_on` running; `motion_on` skips the lux check for 2 min after a vacancy off (the motion sensor's lux is left over from the lights). Both guards read `last_triggered`, which a reload/restart clears, so they fail open. If latches still appear from off→on blips mid-fade, widen the 15 s window to the on/off triggers too.

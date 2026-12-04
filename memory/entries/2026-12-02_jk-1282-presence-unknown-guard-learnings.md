# JK-1282 presence unknown guard: learnings (2026-12-02)

Hotfix, from a Sentinel Hand security review via the Construct CoS. PR #229. The reviewer approved on the first round, with a sabotage check. The suite now passes with 2586 tests, 6 of them new.

## What changed
- `garage_entry_door_unlock_upon_arrival` and `garage_doors_unlock_remotes` now carry `not_from: [unknown, unavailable]` on their `person.*` triggers.
- `tests/test_presence_unlock_guard.py` covers every automation that unlocks, opens or disarms (lock, cover open/toggle, alarm, device actions) from a person, tracker or `sensor.*_person` state trigger.

## Learnings
- MQTT detect trackers aren't retained. A broker restart makes them, and any person that tracks only them, go unknown -> home for about 12 s. HA treats that as an arrival unless the trigger says otherwise.
- Audit second-order paths, not just direct triggers. `house_occupied` is safe only because `house_not_occupied` waits 1 minute on `group.all_people`. Katia and Nonna's garage openers need "Just Arrived", and a home-boolean flap maps Just Left -> Home.
- Recorder evidence in 7 days: no unknown -> home, and no broker restart since 11-02. The bug was latent and never fired.
- A live proof is meaningless unless a detect-only person is home and the door is locked. John chose to wait for that (queue 106); the runbook is on JK-1282.

## Follow-ups
- JK-1282 stays In Progress until the live mosquitto-restart proof.
- Not covered: a tracker that publishes unknown -> not_home -> home on reconnect. Check after the next broker restart.

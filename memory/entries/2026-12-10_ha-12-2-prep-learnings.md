# HA 12.2 prep (orjson): learnings (2026-12-10)

HA alert `orjson`: Core ≤ 12.1 ships orjson with critical CVEs and no upstream fix. 12.2 swaps in meteorjson. There's no 11.x backport, so the approved 11.3 upgrade was retargeted to 12.2 as one jump from 7.4. PR #237; the reviewer asked for one iteration (stale TTS test), then approved. Suite: 2607 passed.

## What changed
- Cloud TTS: `gender=female` → `voice=LibbyNeural`. The voice is the same. Both 7.4 and 12.2 accept `voice`; 12.2 accepts only `voice`.
- `lovelace: mode: storage` removed (default on 7.4; 12.x ignores it with an error).
- Runbook `plans/ha-upgrade-2026-11/plan.md` retargeted: A5, snapshot `pre-ha-2026-12-2`, 12.1 stopgap tag, vivint 2025.12.2, 12.x watch items.

## Learnings
- On 7.4, `gender` was effectively ignored: cloud TTS picks a voice first (the language default, LibbyNeural for en-GB) and only then looks at gender. Naming the voice changes nothing audible.
- A security fix can move the upgrade target outside the window that was researched. Re-run the delta (12.0–12.2) rather than reuse the old report's short 12.x section. Here the delta found nothing more to change in the repo, but it did change after-core versions (vivint).
- ZHA 12.0 child aging (zigpy-znp 1.1.2) doesn't exempt the Aqara P1 motion sensors. Watch them after the bump.

## Follow-ups
- Window B on John's go; ZHA child-device lookup hardening is optional (no device splits today).
- ESPHome container healthcheck has been failing for weeks on epicurus (not upgrade-related).

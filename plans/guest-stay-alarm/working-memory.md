# Working Memory — guest-stay-alarm

Cross-task knowledge. Every developer reads this before starting and updates it after completing.

## Discovered Patterns
- Vivint `async_alarm_disarm` silently no-ops on a wrong code (custom_components/vivint/alarm_control_panel.py on epicurus).
- Alarmo: `code_disarm_required: true`, arm needs no code; home entry 30 s, away exit 45 s.

## Active Gotchas
- `deploy.sh --reload` doesn't reload input_text or templates. Never restart HA.
- Automation entity ids come from the alias.

## Shared Utilities Created

## Context Corrections

## Decision Ledger
- [2026-12-27] Guests-only bedtime at 23:59, not 22:00 (John) — docs affected: packages/house/LEARNINGS.md — status: folded
- [2026-12-27] Vivint panel ↔ Alarmo sync is permanent until the panel is replaced (John) — docs affected: packages/security/CLAUDE.md — status: folded
- [2026-12-27] New arm/disarm automations push time-sensitive (John) — docs affected: packages/security/CLAUDE.md — status: folded

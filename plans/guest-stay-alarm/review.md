## Review: Guest Stay Alarm and Bedtime

**Type**: Plan (with pre-mortem)
**Review Path**: Full (9 tasks, 8+ files, security integration)
**Complexity**: Large
**Recommended Track**: full (/ship)

Context loaded: `packages/security/CLAUDE.md` and LEARNINGS, `packages/house/LEARNINGS.md`, `packages/holidays/LEARNINGS.md`, the Vivint integration source on epicurus, Alarmo's stored config (entry delay 30 s home, exit 45 s away). No expertise profiles exist.

### Concerns

1. **Arming mode from the panel**: Panel-initiated arms must match `script.alarm_arm_home` (`skip_delay: true`, `force: true`). Away from the panel should also skip Alarmo's 45 s exit delay, because the panel already ran its own.
   - Suggestion: Panel `armed_away` → `alarmo.arm` mode away, `skip_delay: true`, `force: true`, `code: !secret alarmo_code`, then one time-sensitive push.

2. **Away is not undone by the morning disarm**: `alarm_disarm_in_morning` requires `armed_home`. If a guest presses Away at night, the morning disarm skips it.
   - Suggestion: Accept for v1; the 09:30 "still armed" alert covers it. Say so in the alert text ("armed Away" vs "armed Stay").

3. **One definition of "only guests home"**: Tasks 1 and 5 each need it (three triggers). Three copies of the template drift.
   - Suggestion: Keep it inline (a new template entity needs a template reload that `deploy.sh --reload` doesn't do), but write it identically and add a test that every copy matches.

4. **Panel noise every night, permanently**: The sync is permanent, so every bedtime arm (including John's own) arms the Vivint panel. If the panel beeps an exit countdown or talks when armed remotely, that happens nightly.
   - Suggestion: Add to John's live test: "Does the panel beep or speak when Home Assistant arms it?" If it does, the fix is in the Vivint panel settings, not here.

5. **Cloud latency vs the 30 s entry delay**: The panel-to-Alarmo path rides Vivint's cloud. If it takes more than about 20 s, a guest who disarms at the panel during the entry delay still trips the alarm.
   - Suggestion: The live test times this. If it is slow, raise the Alarmo home entry time for the three entry doors (a UI setting, John's call).

### Test Coverage Gaps

- Task 8 (Christmas 22:00) needs a test: trigger 22:00, the three targets, the date guard.
- Task 2 needs a test for the new `cristina_home` condition.
- The echo guard (pre-mortem Risk 1) needs a rendered-template test, not just a structure test.

### Strengths

- Bedtime and alarm reuse the existing chain (bedtime → front door lock, morning disarm) instead of adding a parallel guest mode.
- The derived "only guests home" condition means nothing to turn on or forget.
- Christmas change is isolated, dated and easy to delete.
- Pre-mortem caught the fail-open echo and the silent wrong-code disarm, both real.

### Devil's Advocate

**If this fails, it will be because...** Vivint's cloud reports state late or out of order more often than one manual test shows, and the echo guard's 60 s window is either too short (stale echo flips Alarmo) or swallows a real keypad press of the same state. The guard only matches state, so a stale echo of the same state can't hurt, and a different state is always a real change or a much older stale echo. Out-of-order delivery beyond 60 s would still get through.

**The worst outcome would be...** The house disarms itself overnight with guests asleep (stale disarm echo), or the alarm trips with Noonlight dispatch because a guest's panel disarm arrived after the 30 s entry delay. The first is mitigated by Risk 1. The second needs the live latency test after the deploy.

### Verdict

- [ ] Approve
- [x] Approve with suggestions
- [ ] Approve pending pre-mortem
- [ ] Revise

No structural blockers. Concerns 1-3 and the test gaps go into the PRD; 4-5 go into John's live test checklist.

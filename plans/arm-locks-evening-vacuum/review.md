## Review: Lock doors on arming, and a temporary 9 PM vacuum

**Type**: Plan | **Review Path**: Quick | **Complexity**: Small | **Track**: standard (owner ran full /ship)

### Concerns
1. **Trigger source**: Alarmo rather than the panel is right; the panel mirrors Alarmo and can be offline.
2. **Existing lock automations**: bedtime and the empty house already lock both doors; this adds arming. The actions check `not locked` first, so overlapping runs are harmless. The front door script is `mode: single` with a silent drop, so a second caller just returns.
3. **Garage entry lock failure**: there's no retry script for this lock; one `lock.lock` with a 45 s wait and a push matches the evening auto lock.

### Test coverage
Each task has tests: triggers, door gating, push paths, vacuum rooms and conditions.

### Devil's advocate
**If this fails, it will be because** a door sensor reads open (or unavailable) when the door is shut, and nothing locks. The push names the door, so John sees it.
**The worst outcome would be** a door left unlocked with the alarm armed and no push. Covered: every not-locked path pushes.

### Verdict
- [x] Approve

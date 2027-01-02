# Guest stay alarm and wall panel sync — learnings

**Shipped:** guests-only bedtime and arming at 23:59, permanent two-way sync between the Vivint wall panel and Alarmo, guest alerts, `script.house_good_night`, and a temporary 22:00 Christmas lights off.

- **A cloud device echoes your own commands back late.** Guarding against only the newest command fails open: after a quick disarm and re-arm, the late `disarmed` echo would have disarmed the house. Keep every recent command, use each up when its echo arrives (or a real PIN soon after is ignored), and clear them on a real keypad press.
- **The pre-mortem named this risk and the mitigation still missed it.** The first tests checked the guard template alone and passed. Simulating event sequences through both automations is what exposes it.
- **`queued` automations evaluate top-level conditions at trigger time.** Checks that depend on the previous run belong in `actions`.
- **`alarmo.arm` and `alarmo.disarm` accept `target:` or a root `entity_id:`.** Checked against the live schema; the older automations use the root form.
- **A test that runs `git diff master` breaks in CI**, where the checkout has no master branch.

**Follow-ups:** a tracker blip for someone with unlock privilege can still disarm at night (existing behavior). (The temporary 22:00 Christmas lights off was removed early, on 2027-01-01; they go off at bedtime again.)

# arm-locks-evening-vacuum (2026-12-27)

**Metrics**: 3 tasks, 23 tests added, full suite 2745 passed / 9 skipped.

**What shipped**: arming Alarmo locks the front and garage entry doors (door sensors must read closed; pushes otherwise). Temporary 21:00 kitchen and family room vacuum while Nightly Cleaning is off.

**Pre-mortem**: restore-on-restart locking, open-door deadbolt, and the snooze relying on the nightly automation were the real risks; all three are handled in config and tested.

**Process**: small and time-boxed (needed before 21:00), so the orchestrator wrote the code and the reviewer subagent was the gate. Artifacts were committed on the feature branch, not on master, because this session can't write to the main checkout.

**Follow-ups**: done 2026-12-30: deleted `main_level_vacuum_nine_pm_temp.yaml` and turned Nightly Cleaning back on.

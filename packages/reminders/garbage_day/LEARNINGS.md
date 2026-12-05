# LEARNINGS — packages/reminders/garbage_day/

**Calendar `end` triggers can silently never fire.** On 12-04 the all-day Google event dropped out of `calendar.house_chores` hours before its midnight end, so HA had no end to schedule and `garbage_day` stayed on into the next day (11-21 too). `garbage_day_off` keeps the calendar trigger but also turns off at 23:59. Any calendar-driven boolean needs a time-based fallback like this (`tests/test_garbage_day_off.py`).

# ComEd — learnings

**Jinja `first`/`last` take no arguments.** `| list | first(6)` raised `sync_do_first() takes 2 positional arguments` (surfaced on 2026.12.2) and the cheapest-hours `hours` attribute never rendered. Slice instead: `(... | list)[:6]`. `tests/test_jinja_first_last_no_args.py` scans every YAML for it.

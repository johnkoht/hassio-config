# 3D printer

Tells Tars when to send the printer cleanup checklist.

- `sensor.bambu_printer_print_status`: the printer's status, from the Bambu Lab integration. Rename it to this after setup: the default entity ID contains the printer's serial number, which must not reach this public repo.
- `sensor.3d_printer_round`: `printing` or `done`, with the time the last print ended. Internal.
- `sensor.3d_printer_cleanup_due`: the end of the last print plus one hour, published once that hour passes with no new print. The only printer entity shared with Assist. It is `unknown` before the first round.

Failed and stopped prints count. Restarts, reloads and the printer going offline don't produce a new time for the same round.

If a print ends while Home Assistant can't see the printer, the hour starts when the printer is seen again. A print that starts and ends in that gap is missed.

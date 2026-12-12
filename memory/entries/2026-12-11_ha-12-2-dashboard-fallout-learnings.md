# HA 12.2 dashboard fallout: learnings (2026-12-11)

After the 2026.12.2 upgrade the iOS app's kohbo dashboard broke in three ways. PRs #242–#245, #247, #248; each one reviewed, then merged and deployed.

## What changed
- **Safe area (#242, #244).** The app now draws the page under the iOS status bar, and kiosk-mode pads `#view` by `--safe-area-inset-top`. The fixed page toolbar moved to `top: var(--safe-area-inset-top, 0px)`, and the six tabbed-header navbars moved to `top: calc(60px + var(--safe-area-inset-top, 0px))`.
- **Garage control (#243, #245, #248).** 12.x replaced the cover more-info slider with a drawing that is chosen by `device_class`.
  - `cover.garage_doors` (a group) had no device class, so it now gets `device_class: garage` through `homeassistant: customize`.
  - A `my-slider-v2` pill (#245) was tried and then replaced by the native drawing, tinted through the shared more-info card_mod (#248): door in the state colour, frame and gap in a light tint, every var `!important`.
- **card-mod (#247).** It now loads through `frontend: extra_module_url` (`?v=4.2.1`) and no longer as a dashboard resource, whose entry was deleted. It needs an HA restart, which John approved.

## Learnings
- The blurred band was our own fixed toolbar sitting under the status bar, not HA's header. Check our fixed elements before blaming kiosk-mode.
- When card-mod is skipped, every card_mod rule on a card is missing at once: the toolbar renders in-flow, chips are left-aligned. That pattern points at the loader, not at the CSS.
- The cover drawing redefines its `--cover-drawing-*` vars on `.control.dark`, so overrides need `!important` to win in dark mode.
- Cards from a bundle register under card-type names (`custom:my-slider-v2`), not the repo slug (`my-cards`). A slug grep said "unused" and a parallel session got the bundle uninstalled. Grep for card types before removing a Marketplace plugin.
- Two sessions deploying the same repo: ask the peer before merging, rebase onto its merge, and tell it when you're done.

## Follow-ups
- Bump the card-mod `?v=` on each update, and check whether the Marketplace re-adds its Resources entry.
- my-cards is unused again and can be uninstalled later. Do it in its own change.

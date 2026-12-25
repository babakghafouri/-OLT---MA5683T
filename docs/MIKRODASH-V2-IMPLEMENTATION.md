# MikroDash V2 UI work

Branch: `feature/olt-mikrodash-v2`

## Scope of this increment
- Upgraded the operator dashboard canvas from a 12-column to a 24-column CSS grid.
- Added four responsive widget width presets (6/12/18/24 columns = 25/50/75/100%).
- Retained the existing edit-mode workflow: reorder by drag/drop, hide/remove widgets, restore hidden widgets, reset, discard, and save layout to browser storage.
- Kept the current Flask API, OLT CLI session handling, and the management/FTTH pages unchanged.

## Safety boundary
This branch contains frontend-only work. It does not change OLT commands, authentication, API handlers, device sessions, or production service configuration. Do not deploy directly over the active service until review and browser testing are complete.

## Verification still required before deployment
1. Run the project's existing Python tests in a clean checkout.
2. Run JavaScript syntax validation on the inline script.
3. Browser-test drag/drop, all four widths, add/restore, reset/discard/save, RTL, dark mode, and mobile layout.
4. Verify the dashboard still renders real OLT values and that management/FTTH pages remain functional.
5. Deploy to a separate test service/port first; do not restart the production service as part of this branch review.

## Known difference from upstream MikroDash
This increment brings the OLT dashboard grid to a 24-column layout and four width presets while preserving its existing DOM-backed widgets. It is not a wholesale port of MikroDash's Go/TypeScript application or its server-side per-device layout system.

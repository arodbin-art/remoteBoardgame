# Release Notes

## v2.0

### Card UI
- Added per-card description popover using the 3rd field in deck definitions; toggles on double-click (mouse) / double-tap (touch) and moves with the card while dragging.
- Fixed bottom-row cards “disappearing” after small drags or selection changes by snapping/re-parenting cards immediately on drag end.

### Turn-in Queue
- Turn-in Queue panel is collapsible and remembers its collapsed state.
- Turn-in list shows human card names (from deck config) instead of internal ids.

### Local Turn-In Page
- Local UI now uses the same shared deck definitions as the main UI.
- Deck_2 (development card) images now load locally via `/static/<card_id>.png`.

### Shared Config
- Added shared deck definition source at `static/deck_config.js` used by both `templates/cardgui.html` and `templates/localgui.html`.


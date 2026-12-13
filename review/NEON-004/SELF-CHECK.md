# NEON-004 Self-Check — Honest cockpit glazing

## Done when
- **✓** The cockpit view reads like the target frame's layout: crew in front of a big framed canopy with sky and searchlights through it; no solid tube ahead.
  - Evidence: `cockpit-before.jpg` → `cockpit-after.jpg` (pilot left, flight engineer right foreground, instrument panel below, 3-panel windscreen + side windows with bulged blisters + 3-panel roof glazing above, night sky, searchlights, flak and coned bomber clearly visible through the glass), `cockpit-up.jpg` (roof glazing, 19 box frame bars, port side window and bulged blister with searchlights and flak).
- **✓** Budget met; other seats unchanged.
  - Forward inside geometry: **76,664 triangles** (budget: ~80k ± 10k; baseline `main` was 75,044).
  - Live lights / shadow maps: **3 live lights, 1 shadow map** (budget: 3 lights, 1 shadow map).
  - Draw calls: **53 total draws** in cockpit view (**5** inside draws, **+0** draw calls vs `main`'s 53; budget: +0–2 draw calls).
  - Total triangles on-screen readout: **414.5k** in cockpit view (`cockpit-up.jpg`), **413.0k** in nose view (`nose.jpg`, 51 draws).
  - JS file sizes: `src/scene/lanc-inside.js` = **11.5 KB**, `src/scene/lanc-glass.js` = **9.3 KB** (budget: each < 15 KB).
  - Single see-through canopy material (no refraction) with procedural **512×512** greyscale edge-frost `CanvasTexture` shared across all canopy panes, side blisters, and nose blister.
  - Other seats (`nose`, `aft`, `rear`) untouched; verified in `nose.jpg`.
- **✓** `node tools/check.mjs NEON-004` prints **PASS**, `review/NEON-004/SELF-CHECK.md` saved, branch `neon/004-cockpit-glazing` pushed.

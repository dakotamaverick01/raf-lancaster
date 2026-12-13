# NEON-006 / NEON-006c Self-Check (Push 2 — in the scene)

## Done when (`NEON-006` + `NEON-006c` fixes)
- [✓] Mock-up approved (`NEON-006c`), then the scene matches it: cramped rounded FN20 cupola with slim ≤ 1.8 cm curved strips, four slim .303 Brownings at lower-left/lower-right (receivers, cocking handles, brass belts, barrels through slots), hero 30×40 cm open clear-vision cut-out with thin metal rim and jagged crystalline frost/ice crust, clear pane centres with edge-only frost (no refraction), dark matt-camo 16 cm thick oval Lancaster tail fin with separate hinged rudder & trim tab, burning city/searchlights/markers behind — `review/NEON-006/rear-after.jpg`, `review/NEON-006/rear-side.jpg` (vs `review/NEON-006/rear-before.jpg`).
- [✓] `src/scene/lanc-rear.js` loads `assets/models/rear-turret.glb` (1,050 KB ≤ 2 MB), keeps `buildRearSection` export working with `lanc-inside.js`, uses one see-through edge-frosted perspex material (no refraction), and hooks both opaque and perspex materials into live `ctx.flash`.
- [✓] Budget met; other seats unchanged (`cockpit`, `nose`, `aft` untouched).
- [✓] `node tools/check.mjs NEON-006` PASS; no page/JS errors; Copy results button unobstructed.

## Readout & Budget (844×390, `?view=rear`, `load 1`)
- **Before (`main` stand-in, `rear-before.jpg`):** `fps 10  worst 10 | draws 33  tris 180.5k · pr 1 · gnight · sh · load 1 · rear`
- **After (`rear-after.jpg`):** `fps 13  worst 10 | draws 29  tris 185.3k · pr 1 · gnight · sh · load 1 · rear`
- **Side look (`rear-side.jpg`):** `fps 10  worst 10 | draws 29  tris 185.3k · pr 1 · gnight · sh · load 1 · rear`
- **Delta vs stand-in:** **-4 draws** (budget `≤ +4`), **+4.8k triangles** (budget `≤ +40k`), **3 live lights**, **1 shadow map**, **no new lights**.
- **File sizes:** `src/scene/lanc-rear.js` = 3.0 KB (`< 15 KB`); `assets/models/rear-turret.glb` = 1,050 KB (`≤ 2 MB`, 2 meshes, 11,998 tris); `rear-turret-atlas.jpg` = 2048×2048 (`≤ 2048²`); `rear-turret-frost.png` = 512×512.

## Notes for Claude
- `lanc-inside.js` needs **no required change**: `buildRearSection(mats)` reuses `mats.fuselage.onBeforeCompile` so `ctx.flash` is already live. Optionally, line 179 can be updated to `buildRearSection(mats, ctx)` for explicitness.
- `VIEWS.rear` (`{ x: 0.0, y: 1.14, z: 10.64, yaw: Math.PI, pitch: -0.14 }`) frames the 50° lens well as-is; optionally `{ x: 0.0, y: 1.17, z: 10.64, yaw: Math.PI, pitch: -0.16 }` reveals slightly more of the four Browning receivers and brass belts at the bottom of the frame.

# NEON-015 Self-Check

## Done when
- ✓ **Strips read instantly as foil glittering away behind us** — `window-1.jpg` (2 s: fresh burst spreading behind/below the tail between the Brownings), `window-2.jpg` (5 s: receding cloud catching a searchlight beam), `window-3.jpg` (12 s: multi-bundle glittering wake thinning out behind us). Fine silver-white sparkle, capped below hard bloom, not confetti.
- ✓ **Breath reads as breath, subtle** — `breath.jpg` (mid-puff: soft wispy mist just below and in front of the gunner's eyes, faintly lit by turret amber and `ctx.flash`, drifting forward/up and shearing away in under a second on half-res `GLOW_LAYER`).
- ✓ **API & view gating** — `src/scene/turret-air.js` exposes `ctx.turretFx = { window() }` (6 bundles × 460 strips = 2,760 ≤ 3,000 over ~20 s); `?windowtest` triggers `window()` 1 s after board; both effects are hidden and breath is skipped outside `ctx.view === 'rear'`; breath is positioned from `ctx.camera` each frame so it follows turret swing. Wired in `src/main.js` right after `lanc-air` (1 import + 1 line).
- ✓ **`?run` check (`run-window.jpg`)** — Captured in Beat 3 rear turret (`SKIPPER: OK.`, right after "Starting Window, skip."). No Window plays yet because `director.js` does not yet call `ctx.turretFx.window()` (Claude wires that cue); no page/console errors.
- ✓ **Budget met** — see below.
- ✓ **`node tools/check.mjs NEON-015`** — PASS.

## Budget vs readout (844×390 headless Chrome)
| Metric | Budget | Measured |
| --- | --- | --- |
| Extra draw calls | ≤ +2 draws | **+2 draws** max (+1 full-res instanced Window mesh when active, +1 half-res `GLOW_LAYER` instanced breath mesh when active; 0 draws outside rear view) |
| Triangles | — | +5.5k tris Window (2,760 × 2), +12 tris breath (6 × 2); rear readout: `draws 38, tris 209.0k` (breath) → `draws 39–40, tris 214.5k` (Window + breath) |
| CPU / frame | ≤ 0.5 ms | < 0.05 ms (Window physics in vertex shader; buffer upload only on bundle spawn every ~3.6 s; 6 breath sprites updated in JS) |
| Live lights | 0 | **0** |
| JS size (`src/scene/turret-air.js`) | < 15 KB | **14.0 KB** (14,033 B) |
| Review shots (`review/NEON-015/*.jpg`) | ≤ 300 KB each | 33–67 KB each |

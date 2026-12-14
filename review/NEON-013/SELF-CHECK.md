# NEON-013 / NEON-013b / NEON-013c — Self-Check (Push 1 + Push 2)

## Done when
- [✓] **Push 1 (013 / 013b):** `tools/blender/bombs.py` builds the 4,000 lb cookie (566 tris ≤ 600) and 250 lb SBC (64 tris ≤ 200), bakes one 512×512 texture into `assets/models/bombs.glb` (46.2 KB ≤ 200 KB), credit line in `assets/CREDITS.md`, and renders `mock-1.jpg` & `mock-2.jpg` over `nose-now.jpg` (approved by owner).
- [✓] **Push 2 (013c):** `src/scene/bomb-drop.js` (9.7 KB < 15 KB) loads `assets/models/bombs.glb`, exposes `ctx.drop = { release() }` (called by `director.js` at 155.3 s via `CUES`), drops the cookie + 10 staggered tumbling SBCs (0.12 s apart), uses `attachFlashShader` from `flash.js` with dark green / near-black silhouettes + thin orange underside fire rim + cold searchlight glint (no self-glow), supports `?droptest` (repeats every 8 s), hides once below 600 m or after 8 s, and is wired in `src/main.js` right after `bomb-bombers` (one import + one wiring line).
- [✓] **Visible in nose view, invisible from cockpit:**
  - `review/NEON-013/drop-1.jpg` (74 KB, `/?run&from=153` ~3 s after board / ~0.7 s after release): cookie + early SBCs dropping over the right side of the burning town, dark silhouettes with fiery orange undersides (`u=0.68, v=0.53`).
  - `review/NEON-013/drop-2.jpg` (64 KB, ~4.5 s after board / ~2.1 s after release): cookie (`y=-26.9, z=-58.9`) + 10 tumbling SBCs strung out descending into the fires (`u=0.65, v=0.58`).
  - `review/NEON-013/drop-3.jpg` (61 KB, ~6.5 s after board / ~3.9 s after release): cookie (`y=-74.8, z=-139.0`) & containers small and deep against the burning town (`u=0.63, v=0.57`).
  - Verified on cut to `cockpit` at 160 s: `bombDropGroup.visible === false` (invisible from cockpit, 0 draws).
- [✓] `node tools/check.mjs NEON-013` prints **PASS**, zero page errors and zero console errors.

## Readout & budget check
- **Idle (before release / after 8 s / outside nose view):** `draws 33 · tris 162.9k` (+0 draws, +0 tris, early-return in `update()`).
- **Falling (nose view):** `draws 37 · tris 165.4k`
  - `bomb-drop.js` adds **2 meshes** (`bombCookie` 566 tris + `bombSBCs` `InstancedMesh` × 10 = 640 tris → **+2 scene draws, +1,206 tris**).
  - Because `bombDropGroup` is a child of `ctx.plane`, `src/core/glow.js` `tagOccluders()` automatically enables `OCCLUDER_LAYER` on both opaque meshes so they punch clean dark silhouettes against the half-res additive city fires/searchlights (+2 half-res depth-only occluder passes, +1,206 depth-only tris = +2.4k tris total, within the ≤ 3k tris budget).
- **Lights:** 0 added.
- **File sizes:** `src/scene/bomb-drop.js` 9.7 KB (< 15 KB); `assets/models/bombs.glb` 46.2 KB (≤ 200 KB); all review JPGs 57–83 KB (≤ 300 KB).

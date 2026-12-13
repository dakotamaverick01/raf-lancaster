# NEON-005 — The real cockpit: Blender model, baked shading, clear frosted glass (two pushes)

**Branch:** `neon/005-cockpit-look` · Follow `AGENTS.md`. Runs alongside NEON-006 (rear turret) and NEON-007
(engine sound): no shared files.

## Goal
From the `cockpit` seat it looks like `reference/target-frames/cockpit.jpg` with the accuracy fixes in
`reference/target-frames/NOTES.md`: pilot left, flight engineer right, a curved framed greenhouse canopy with
**clear** glass frosted only at the pane edges, searchlights and flak through it, a **matt black** instrument
panel with **green UV-lit** dials, and soft shadowed depth everywhere (painted in, not live).

## Why
NEON-004 got the canopy's size and cost right but it is a stand-in: flat boxy roof, glass milky across whole
panes (`lanc-glass.js` `createCanopyMaterial`: opacity 0.62 + frost used as the alpha map), amber dials,
bubble-like blisters. Soft shading is the biggest free win we have: bake it once in Blender instead of paying
for it live every frame (Whiskey 7's lesson).

## Your task
**Push 1 = mock-up (stop after it).**
1. `tools/blender/cockpit.py`, run headless (`blender --background --python tools/blender/cockpit.py`), builds
   the cockpit section from `x ≈ -1.0..1.0`, `z ≈ -3.6..-1.25` in the scene's own units and axes (match
   `lanc-inside.js`: floor, sill height 1.04, seat positions, `VIEWS.cockpit`). Contents: curved canopy frame
   (real Lancaster shape: flat-panel windscreen, curved roof, side blisters as shallow bulges), cockpit walls
   and sill, instrument panel with ~30 dials (faces as one texture), control column and yoke, throttle
   quadrant, pilot's seat with armour plate, flight engineer's panel on the right wall. Interior **matt black**;
   metal edges worn to dark grey. Scale from the 3-view drawing in `reference/lancaster-dossier.md`.
2. Bake **ambient occlusion and soft fill light** into one colour texture atlas (≤ 2048², WebP or JPG) plus one
   emissive texture for the dial faces (green UV glow). Export `assets/models/cockpit.glb` (Draco, ≤ 2 MB total
   with textures).
3. Render 2 stills from Blender at the `cockpit` seat camera (the scene's lens: **50° vertical, 2.16 : 1**, e.g. 1688×780; about 90° across): `review/NEON-005/mock-cockpit.jpg`
   and `mock-cockpit-up.jpg` (looking up-left at the roof). Night sky behind the glass, one searchlight beam.
   Push. Write "Push 1 = mock-up" in your notes and **stop**: Claude and the owner reply before push 2.

**Push 2 = in the scene (after the go-ahead, same branch, same conversation).**
4. `src/scene/lanc-cockpit.js` (new) loads `cockpit.glb` into `ctx.plane`, material: unlit-ish baked colour
   (MeshLambert or MeshStandard with the bake as `map` and `aoMap` off), dials emissive so they glow through
   `post.js`. Keep receiving `ctx.flash` (see `flash.js`) so flak flashes still light the cockpit.
5. In `lanc-inside.js` remove the stand-in cockpit pieces the model replaces (canopy, frames, cockpit hull,
   panel, seats). **Keep the nose, the nose blister and everything aft unchanged** (NEON-008 does the nose).
6. **Re-aim `VIEWS.cockpit`** for the new 50° lens (changed 13 Dec, was 74°) so the framing matches the target
   frame: pilot's head and shoulder lower-left, engineer's shoulder right edge, panel lower middle, canopy above.
7. Glass: fix `createCanopyMaterial` in `lanc-glass.js` so panes are clear in the middle (opacity ~0.12) and
   frost only rims the edges (frost drives opacity up at the rim, never across the pane). Same one material.

## Allowed files
- `tools/blender/cockpit.py`
- `assets/models/cockpit.glb`, `assets/models/cockpit-*` (textures, if not embedded)
- `src/scene/lanc-cockpit.js` (new), `src/scene/lanc-inside.js`, `src/scene/lanc-glass.js`
- `assets/CREDITS.md`
- `review/NEON-005/*`

## Read first (don't change)
- `reference/target-frames/cockpit.jpg`, `NOTES.md`; `reference/lancaster-dossier.md` (matt black, UV dials)
- `src/scene/flash.js` (how flak lights things), `src/scene/lanc-crew.js` (where the pilot and engineer sit)
- `src/scene/meshy-man.js` (how a Draco `.glb` is loaded here)

## Budget (phone)
The cockpit is the **60 fps ride view and must be cost-neutral**: the owner's quick cockpit test reads
**13.5 ms** today, at full and at half load, so the sky isn't the cost. After push 2 it must read ≤ 13.5 ms. Make room
by **dropping the stand-in's live 2K colour/normal/roughness materials in the cockpit** (the bake replaces them). Inside line: ≤ 3.0 ms (the cockpit gets
the whole inside budget because we only ever see one crew position at a time). Cockpit seat after push 2:
≤ 60 draws total (now 53), ≤ 450k triangles total (now ~415k), still 3 live lights and 1 shadow map, no new
lights. Textures ≤ 2048². Each `.js` < 15 KB. `cockpit.glb` ≤ 2 MB.

## Look at it
Push 1: the two Blender stills. Push 2: `node tools/serve.mjs`, 844×390, save to `review/NEON-005/`:
1. `cockpit-after.jpg`: `http://localhost:8000/` · 2. `cockpit-up.jpg`: same seat looking up-left ·
3. `nose.jpg`: `?view=nose` (must be unchanged) · 4. readout line (draws, tris) in your notes.

## Done when
- Mock-up approved (push 1), then the scene matches it (push 2): curved canopy, clear glass with edge frost,
  matt black panel with green dials, soft baked depth; reads like the target frame's layout.
- Budget met; nose and other seats unchanged.
- `node tools/check.mjs NEON-005` PASS, `SELF-CHECK.md` saved, pushed, ≤ 5 lines.

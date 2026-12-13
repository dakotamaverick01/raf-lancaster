# NEON-010 — Fill the fuselage behind the cockpit: Blender kitbash, baked shading (two pushes)

**Branch:** `neon/010-fill-fuselage` · Follow `AGENTS.md`. Runs alongside NEON-009b (nose): no shared files.
You do **not** edit `lanc-inside.js`, `lanc-kit.js`, `lanc-cockpit-props.js` or `main.js`; Claude wires your module.

## Goal
Turn round in the pilot's seat (`?view=cockpit`, look back) and the fuselage behind you should feel **crammed and
lived-in**, like the owner's photos (`reference/target-frames/` and the long fuselage photo in the dossier): dark
interior-green walls, black equipment boxes everywhere, cable looms, pipes, the main spar you climb over, the rest
bunk, the astrodome above the navigator. It is dark and seen from 1–4 m away, so **many plausible shapes beat a few
accurate ones**. The owner: "doesn't need to be strictly historically accurate, just plausible".

## What's already there (don't duplicate, don't collide)
Aft section = `z -1.25 .. 2.38` (aft bulkhead at `z 2.38`), round hull radius 0.98 centred `y 1.02`, floor `y 0`.
- `lanc-kit.js` (code): formers with lightening holes at `z -0.92, -0.30, 0.32, 0.94, 1.56, 2.18`, pipe runs and
  cable looms along both walls, yellow rails at `y ≈ 0.52`, a flare-cartridge rack (starboard, `z -0.6..-0.1`),
  ammunition boxes (starboard floor, `z 1.6..2.0`), kit bag, first-aid box, axe.
- Meshy props (`lanc-cockpit-props.js`): navigator's table + seat (port, `z -0.6`), Gee box above it, wireless
  operator's radio stack (port desk, `z 0.65`), oxygen bottle rack (starboard floor, `z 1.0`), crew panels and fuse
  boxes on the walls (`z 0.6, 1.25, 1.9`).
- Two crew sit at `(-0.30, 0.24, -0.58)` and `(-0.30, 0.24, 0.65)` facing port. Keep a clear aisle `x -0.05..0.45`.

## Your task
**Push 1 = mock-up (stop after it).**
1. `tools/blender/fuselage_aft.py`, run headless, builds ONE dressing set for `z -1.25 .. 2.38` around the items above:
   - **Main spar** across the floor at `z ≈ 1.28` (replaces the plain step box; tell Claude): riveted web, flanges,
     step plates, and the hydraulic pipes that cross it.
   - **Astrodome** in the roof above the navigator (`z ≈ -0.3`), with its frame.
   - **Rest bunk** on the starboard side aft of the spar, folded down, with a rolled blanket.
   - **Overhead**: cable trays and looms along the roof, a roof escape hatch, a dim lamp or two (unlit fittings).
   - **Walls between the formers**: stowage straps, small boxes, a fire extinguisher, a thermos clip, oxygen hose
     reels, a flare-chute housing low on the starboard floor near the bulkhead, an Elsan-style can, junction boxes.
   - **Aft bulkhead** (`z 2.38`): a door with a small window and latch, placards (blank, no text), cables through it.
   Interior-green paint (≈ `#5d6a4b`) on structure, matt black on equipment, worn edges.
2. Bake ambient occlusion into one atlas (≤ 2048²), **plus a faint fill** so it reads at night (same idea as the
   cockpit walls). Export `assets/models/aft-fuselage.glb` (Draco, ≤ 2 MB).
3. Two Blender stills, **50° vertical, 2.16 : 1**: `mock-aft-from-seat.jpg` (from the cockpit seat
   `0.22, 1.36, -1.62`, looking straight back) and `mock-aft-forward.jpg` (from `0.2, 1.3, 2.2` looking forward).
   Night-dark like the scene. Push, write "Push 1 = mock-up", **stop**.

**Push 2 = in the scene (after the go-ahead).**
4. `src/scene/lanc-aft.js` (new): `create(ctx)` loads the GLB into `ctx.inside.forwardGroup` (fall back to
   `ctx.plane`), baked colour, `ctx.flash` via `attachFlashShader`; you may also call `attachWear` from
   `./lanc-wear.js` (read only) for paint grain. Draco decoder from the jsDelivr CDN (`three@0.169.0`), **never a
   local path**. Tell Claude in `SELF-CHECK.md` which stand-in pieces in `lanc-inside.js` you replace.

## Allowed files
- `tools/blender/fuselage_aft.py`, `assets/models/aft-fuselage.glb`, `assets/models/aft-*`
- `src/scene/lanc-aft.js` (new)
- `assets/CREDITS.md`, `review/NEON-010/*`

## Read first (don't change)
- `src/scene/lanc-inside.js` (aft hull, spar step, `VIEWS`), `src/scene/lanc-kit.js`, `src/scene/lanc-cockpit-props.js`
- `src/scene/flash.js`, `src/scene/lanc-wear.js`, `reference/lancaster-dossier.md`, `tools/blender/cockpit.py` (style)

## Budget (phone, steady 30 fps)
Cockpit view is 19.6 ms warm of 26. This pass: **≤ 2 draws, ≤ 30k triangles, ≤ 1.5 ms**, no new lights, 1 shadow
map, textures ≤ 2048², `.js` < 15 KB. Nothing in the aisle.

## Done when
- Mock-up approved, then the scene matches it. `node tools/check.mjs NEON-010` PASS, `SELF-CHECK.md`, pushed,
  **one line** ("Pushed neon/010-fill-fuselage"). No Walkthrough.

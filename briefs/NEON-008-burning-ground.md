# NEON-008 — The burning target: a Blender-painted town below, live fires on top (two pushes)

**Branch:** `neon/008-burning-ground` · Follow `AGENTS.md`. Runs alongside NEON-005 and NEON-006: no shared files.

## Goal
Looking down from the nose (and back from the rear turret), the target **Swordfish** reads as a real place on
fire at night, like `reference/target-frames/nose.jpg` and `nose-wide.jpg` with the fixes in `NOTES.md`: a
blacked-out German industrial town and a river, its streets, factory sheds, rail yard and chimneys shown **only
by the light of fires, incendiary carpets and target markers**. Dark, with bright patches. No lit windows, no
street lights.

## Why
`src/scene/bomb-ground.js` is a stand-in: one procedural ground shader with ~400 fire sprites and ~40 smoke
columns. It carries the right cost but reads as a glowing blob. Decided 13 Dec: **live 3D fires/smoke/markers on
top of a ground picture painted once in Blender** (the video ground was dropped: it saved nothing).

## Your task
**Push 1 = mock-up (stop after it).**
1. `tools/blender/target_ground.py`, run headless, builds the town as low 3D blocks (factory sheds with saw-tooth
   roofs, a rail yard with tracks, a river with one bridge, terraced streets, a gasometer, chimneys) over an area the
   size of `GROUND_SIZE` in `bomb-ground.js`, and bakes it **top-down** into: `assets/textures/ground/ground-color.jpg`
   (night: dark roofs, faint moonlit river, scorched black burned areas) and `ground-glow.jpg` (greyscale: where fire
   light falls: burning blocks, the incendiary carpet as a speckled sheet of white-orange dots, the two big blazes
   at `BLAZE_A`/`BLAZE_B`). Each ≤ 2048², ≤ 2 MB.
2. One still from Blender using the `nose` seat camera height and angle (50° vertical, 2.16 : 1): the baked ground
   on a plane with fire glow, no smoke: `review/NEON-008/mock-ground.jpg`. Plus the two textures side by side:
   `mock-maps.jpg`. Push, write "Push 1 = mock-up", **stop** until Claude and the owner reply.

**Push 2 = in the scene (after the go-ahead).**
3. `bomb-ground.js` uses the two maps instead of its procedural pattern: colour as the base, glow drives emissive
   brightness with a slow flicker (one shader, no extra draw). Re-place the existing fire sprites and smoke columns
   **on the glow map's bright spots** (sample it once at load) so the 3D fires sit on the painted fires.
   Keep counts scaled by `ctx.load` and keep `ctx.flash` working.

## Allowed files
- `tools/blender/target_ground.py`
- `assets/textures/ground/*`
- `src/scene/bomb-ground.js`
- `assets/CREDITS.md`
- `review/NEON-008/*`

## Read first (don't change)
- `reference/target-frames/nose.jpg`, `nose-wide.jpg`, `NOTES.md`; `reference/script/SHOT-LIST.md` (beats over the target)
- `src/scene/bomb-markers.js` (markers sit on this ground), `src/core/glow.js` (the half-res glow layer)
- `tools/blender/city_video.py` (NEON-003's Blender town: reuse what works, it's ours)

## Budget (phone)
Ground line: **≤ 2.5 ms** warm (now 0.1–1.3). Same or fewer draws than now, fires ≤ 400 and smoke ≤ 40 at load 1,
2 textures ≤ 2048². `.js` < 15 KB.

## Look at it
Push 2: `node tools/serve.mjs`, 844×390, save to `review/NEON-008/`: `nose-before.jpg` (from `main`),
`nose-after.jpg` (`?view=nose`), `rear-after.jpg` (`?view=rear`), readout line in your notes.

## Done when
- Mock-up approved, then the scene matches it: a dark blacked-out town lit only by fires, markers and incendiaries;
  3D fires sit on the painted fires.
- Budget met; nothing else changed.
- `node tools/check.mjs NEON-008` PASS, `SELF-CHECK.md` saved, pushed, ≤ 5 lines.

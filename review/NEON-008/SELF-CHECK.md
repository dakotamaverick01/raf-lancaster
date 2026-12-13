# NEON-008 / NEON-008b Self-Check (Push 2 — Target "Rudd" in scene)

## Target Works centre (for `bomb-markers.js`)
- Target Works (600 × 400 m industrial plant on south river bank): **`x = 20, z = -920`** in Three.js (`(20, 920)` in Blender), exposed as `ctx.ground.worksCenter = [20, -920]`. Existing `bomb-markers.js` cascades (`[-210,-760]`, `[185,-880]`, `[-45,-1040]`, `[290,-680]`, `[-310,-960]`, `[60,-580]`) already fall on and around the plant.

## Done when
- [✓] **Target Works added** (`tools/blender/target_ground.py`): 600 × 400 m industrial plant on the river bank with long saw-tooth-roofed factory sheds, power house with 4 tall chimneys, 2 gasometers + tanks, and 4 rail sidings off the adjacent rail yard; `BLAZE_A` (`[-160, -760]`), `BLAZE_B` (`[210, -1040]`) and densest incendiary carpet sit on and just past the plant with creep-back along the approach (`mock-maps.jpg`, `mock-ground.jpg`).
- [✓] **German town, not a grid** (`tools/blender/target_ground.py`): twisty old-town core (`Altstadt`) across the single river bridge with curving medieval streets, Market Square, and Gothic church with spire; dense curving radial/ring terraces around it; newer straighter streets only at the outer edges; river and rail yard kept (`mock-maps.jpg`, `mock-ground.jpg`).
- [✓] **Scene matches mock-up** (`src/scene/bomb-ground.js`): dark blacked-out town lit only by fires, markers and incendiaries; one ground shader using `ground-color.jpg` + flickering `ground-glow.jpg`; 3D fire sprites and smoke columns sampled from `ground-glow.jpg` once at load so they sit on painted bright spots and drift in lockstep; counts scaled by `ctx.load`; `ctx.flash` untouched (`nose-before.jpg`, `nose-after.jpg`, `rear-after.jpg`).
- [✓] **Budget met; nothing else changed**:
  - Draws: same as before (3 draws from `bomb-ground.js`: 1 ground plane + 1 instanced fires + 1 instanced smoke).
  - Counts at load 1: fires ≤ 400 (400), smoke ≤ 40 (40).
  - Textures: `ground-color.jpg` 2048² (203 KB), `ground-glow.jpg` 2048² (426 KB) — both ≤ 2048², ≤ 2 MB.
  - JS size: `src/scene/bomb-ground.js` 12.6 KB (< 15 KB).
  - Readout (`844×390`, headless SwiftShader, `&nosound`, zero page errors):
    - `nose-after.jpg`: `fps 15  worst 10 | draws 33  tris 261.5k · pr 1 · gnight · sh · load 1 · nose`
    - `rear-after.jpg`: `fps 15  worst 10 | draws 34  tris 184.7k · pr 1 · gnight · sh · load 1 · rear`
- [✓] `node tools/check.mjs NEON-008` PASS; `assets/CREDITS.md` updated; all review JPGs ≤ 300 KB.

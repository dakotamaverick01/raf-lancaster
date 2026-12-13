# NEON-010 Self-Check — Push 1 = mock-up

**Status:** Push 1 = mock-up (stopping here for approval before Push 2 / `src/scene/lanc-aft.js`).

## Push 1 Checklist
- [✓] `tools/blender/fuselage_aft.py` runs headless (`blender --background --python tools/blender/fuselage_aft.py -- --render`) and builds one aft dressing set for `z -1.25 .. 2.38` around existing `lanc-kit.js` formers/rails and `lanc-cockpit-props.js` Meshy props, keeping aisle `x -0.05..0.45` clear (`mock-aft-from-seat.jpg`, `mock-aft-forward.jpg`).
- [✓] **Main spar** at `z = 1.28`: riveted web, vertical stiffeners, protruding top/bottom boom flanges, non-slip ribbed step plates across the aisle, and hydraulic pipes with brass unions crossing both sides (`mock-aft-from-seat.jpg`).
- [✓] **Astrodome** in roof above navigator (`z = -0.30`): bolted interior-green frame ring, inner clamp ring, toggle lugs, grab handles, and Perspex bubble dome (`mock-aft-from-seat.jpg`).
- [✓] **Rest bunk** on starboard aft of spar (`z = 1.44..2.30`, `y = 0.68`, `x = 0.48..0.88`, clear of aisle, above ammo boxes, below aft crew panel): folded down tubular frame, diagonal struts, canvas sling, folded pillow, and strapped rolled wool blanket (`mock-aft-from-seat.jpg`).
- [✓] **Overhead**: port & starboard longitudinal cable trays with sagging looms, trim control rods, roof escape hatch with red emergency jettison handle, and two unlit caged ceiling dome lamps (`mock-aft-from-seat.jpg`, `mock-aft-forward.jpg`).
- [✓] **Walls between formers**: varied matt-black equipment & junction boxes with conduit stubs and brass knobs, canvas stowage pouches & straps with buckles, red fire extinguisher (port aft `z = 1.72`), thermos flask in spring clip (port near nav `z = -1.08`), two oxygen hose reels (port & starboard), flare-chute housing low on starboard floor near bulkhead (`x = 0.60, z = 2.22`), and Elsan-style can with retaining strap on port floor (`x = -0.58, z = 2.02`) (`mock-aft-from-seat.jpg`, `mock-aft-forward.jpg`).
- [✓] **Aft bulkhead** (`z = 2.34`): interior-green stiffened wall, aisle door with small inspection window, lever latch & hinges, blank dark metallic placards (no text), and cable/pipe pass-through grommets (`mock-aft-from-seat.jpg`).
- [✓] Baked AO + worn edges + faint night fill into one 2048×2048 atlas (`assets/models/aft-atlas.jpg`, 332 KB) and exported `assets/models/aft-fuselage.glb` (1.2 MB, ≤ 2 MB; note: Ubuntu apt Blender 4.0.2 lacks `libextern_draco.so` so export fell back to uncompressed GLB at 1.2 MB — still well inside the 2 MB cap; `export_draco_mesh_compression_enable=True` is set in the script).
- [✓] Two Blender stills at 50° vertical FOV, 2.16 : 1 (`1296×600`, night-dark): `review/NEON-010/mock-aft-from-seat.jpg` (59 KB) and `review/NEON-010/mock-aft-forward.jpg` (41 KB).
- [✓] `assets/CREDITS.md` updated.
- [✓] `node tools/check.mjs NEON-010` PASS.

## Budget Check (Push 1 Asset)
| Metric | Budget | Actual |
| --- | --- | --- |
| Draws (meshes/materials in GLB) | ≤ 2 | **2** (`AftFuselage` 1 baked mat + `AftGlass` 1 Perspex mat) |
| Triangles | ≤ 30,000 | **14,500** (`AftFuselage` ~14.2k + `AftGlass` 302) |
| Atlas texture | ≤ 2048² | **2048×2048** (`aft-atlas.jpg`, 332 KB) |
| GLB file size | ≤ 2 MB | **1.2 MB** |
| New live lights | 0 | **0** |
| Clear aisle (`x -0.05..0.45`) | Clear | **Clear** (only main spar step at floor `y ≤ 0.43`) |

## Stand-in pieces in `src/scene/lanc-inside.js` to replace (for Push 2 / Claude)
- **Main spar step box**: `src/scene/lanc-inside.js` line 116 (`addBox(floorGeos, 1.66, 0.42, 0.28, 0, 0.18, 1.28, 0, 0, 0, 12, 5, 4);`) is replaced by the detailed riveted main spar + step plates + hydraulic pipes in `aft-fuselage.glb`.
- The aft bulkhead slab at `z = 2.38` (`lanc-inside.js` line 100) can remain as a dark backing behind our detailed bulkhead face at `z = 2.34` (no z-fighting).

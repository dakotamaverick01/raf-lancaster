# NEON-010 / NEON-010b Self-Check — Push 2 (in the scene)

## NEON-010b Fixes & Push 2 Checklist
- [✓] **1. Stringers + baked panel seams/rivets**: Added 22 longitudinal hat-section stringers (~13.8° spacing round the hull, `z = -1.25..2.33`, broken cleanly at all 6 `lanc-kit.js` formers and clear of astrodome/escape hatch) plus procedural panel seams and rivet lines baked into the 2048² atlas (`mock-aft-from-seat.jpg`, `mock-aft-forward.jpg`, `scene-from-seat.jpg`, `scene-aft.jpg`).
- [✓] **2. No floating boxes / no antenna stalks**: Removed all protruding conduit rods; every wall box, pouch, extinguisher, thermos clip, and oxygen hose reel sits flush against the inner hull skin/stringers on a visible mounting rail or backing plate (`mock-aft-from-seat.jpg`, `mock-aft-forward.jpg`, `scene-from-seat.jpg`).
- [✓] **3. Clustered, varied equipment**: Grouped equipment into working clusters near the navigator & radio stations (port `z -1.1..0.9`), around the main spar, and by the aft bulkhead door, with varied shapes (long low switch strips, tall narrow distribution boxes, compact junction boxes, flush skin-hugging jumper cables) and plain stringer-lined stretches between clusters (`mock-aft-from-seat.jpg`, `mock-aft-forward.jpg`, `scene-from-seat.jpg`, `scene-aft.jpg`).
- [✓] **4. Bulkhead door darkness**: Switched door leaf & bulkhead wall to darker interior green and pulled aft bake fill forward/lower so the bulkhead door matches wall darkness (`mock-aft-from-seat.jpg`, `scene-from-seat.jpg`).
- [✓] **5. Third still `mock-aft-up.jpg`**: Rendered from navigator seat area `(-0.30, 1.10, -0.40)` looking up at the astrodome (moved to `z = -0.58`, centered cleanly between formers `z = -0.92` and `-0.30` with overhead trim rods shifted clear; `mock-aft-up.jpg`, `scene-aft.jpg`).
- [✓] **6. Push 2 module `src/scene/lanc-aft.js`**: Loads `assets/models/aft-fuselage.glb` into `ctx.inside.forwardGroup` (fallback `ctx.plane`), uses jsDelivr CDN Draco decoder (`three@0.169.0`), applies baked atlas + `attachWear` + `attachFlashShader(mat, ctx, 'lanc_aft_baked')`, and shares `ctx.inside.mats.canopy` for `AftGlass`. Verified live at `?view=cockpit` (turned around) and `?view=aft` with zero collisions against `lanc-kit.js` or `lanc-cockpit-props.js` (`scene-from-seat.jpg`, `scene-aft.jpg`).
- [✓] `assets/CREDITS.md` updated.
- [✓] `node tools/check.mjs NEON-010` PASS.

## Budget Check
| Metric | Budget | Actual |
| --- | --- | --- |
| Draws added | ≤ 2 | **2** (`AftFuselage` baked + `AftGlass` Perspex) |
| Triangles added | ≤ 30,000 | **15,054** (`AftFuselage` 14,752 + `AftGlass` 302) |
| Atlas texture | ≤ 2048² | **2048×2048** (`aft-atlas.jpg`, 268 KB) |
| GLB file size | ≤ 2 MB | **1.2 MB** (uncompressed, accepted per NEON-010b) |
| `src/scene/lanc-aft.js` size | < 15 KB | **2.6 KB** |
| New live lights | 0 | **0** |
| Clear aisle (`x -0.05..0.45`) | Clear | **Clear** (only main spar step at floor `y ≤ 0.43`) |
| Scene readout (`?view=cockpit` turned back, 844×390) | — | `draws 55 tris 469.5k` (desktop SwiftShader; +2 draws / +15.1k tris over base) |

## Stand-in pieces in `src/scene/lanc-inside.js` to replace (for Claude when wiring `main.js`)
- **Main spar step box**: `src/scene/lanc-inside.js` line 116 (`addBox(floorGeos, 1.66, 0.42, 0.28, 0, 0.18, 1.28, 0, 0, 0, 12, 5, 4);`) is replaced by the riveted main spar + step plates + hydraulic pipes in `aft-fuselage.glb` (a tiny edge of the old box is visible on the starboard side in `scene-from-seat.jpg` until line 116 is removed).
- The aft bulkhead slab at `z = 2.38` (`lanc-inside.js` line 100) stays as dark backing behind our bulkhead face at `z = 2.34`.
- Wire `import * as lancAft from './scene/lanc-aft.js'` and `['lanc-aft', lancAft]` after `['lanc-inside', lancInside]` in `src/main.js`.

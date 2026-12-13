# NEON-005 — Self-Check (Push 1 = Mock-up)

| Requirement | Status | Evidence / Notes |
| --- | --- | --- |
| `tools/blender/cockpit.py` runs headless, matches scene units/axes (`x ≈ -1..1`, `z ≈ -3.6..-1.25`, sill `1.04`, `VIEWS.cockpit`) | ✓ | Runs cleanly with `blender --background --python tools/blender/cockpit.py`; exported `export_yup=True` |
| Curved canopy frame (flat windscreen, curved roof, shallow side blisters), walls/sill, panel (~32 dials), yoke, throttle quadrant, pilot seat + armour plate, engineer wall panel | ✓ | `review/NEON-005/mock-cockpit.jpg`, `review/NEON-005/mock-cockpit-up.jpg` |
| Interior matt black, worn dark-grey metal edges, green UV dials, clear glass with edge-only frost | ✓ | `review/NEON-005/mock-cockpit.jpg`, `review/NEON-005/mock-cockpit-up.jpg` |
| Baked AO + soft fill atlas (≤ 2048²) + emissive dial texture; `assets/models/cockpit.glb` ≤ 2 MB | ✓ | `cockpit-bake.jpg` (2048², 267 KB), `cockpit-dials.jpg` (1024², 107 KB), `cockpit.glb` (1.15 MB; 13,676 tris, 3 meshes). Note: Draco enabled in script, fell back to uncompressed on Linux Blender 4.0.2 without `libextern_draco.so` (still well under 2 MB). |
| 2 Blender stills at `cockpit` seat (78° wide, 16:9), night sky + 1 searchlight beam | ✓ | `mock-cockpit.jpg` (80 KB), `mock-cockpit-up.jpg` (75 KB) |
| Push 2 scene integration (`lanc-cockpit.js`, `lanc-inside.js`, `lanc-glass.js`, browser shots) | ? | Pending Push 1 approval (brief instructs to stop after Push 1) |
| `node tools/check.mjs NEON-005` PASS | ✓ | Verified before push |

## Model & Asset Budget
- Triangles in `cockpit.glb`: **13,676** (`CockpitInterior`: 12,308, `CockpitDials`: 528, `CockpitGlass`: 840) — well inside the 450k total scene budget.
- Meshes / materials: **3** (interior baked, emissive dials, edge-frosted glass) — fits easily inside the ≤ 60 total draw call budget.
- File size: `assets/models/cockpit.glb` = **1.15 MB** (budget ≤ 2 MB); textures ≤ 2048².

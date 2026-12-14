# NEON-013 / NEON-013b — Push 1 Self-Check (Mock-up 2)

## Done when (NEON-013b)
- [✓] **Look down, as the director does:** re-took `review/NEON-013/nose-now.jpg` (844×390, 71 KB) from `origin/main` at `/?run&from=157&nosound&subs=0` (Beat 8 nose tilt: `pos=(0.10, 0.436, -4.28)`, `yaw=0.082`, `pitch=-0.358 rad ≈ -20.5°`, looking down into the searchlight cones and burning town). Matched the Blender camera in `tools/blender/bombs.py` to that exact pose.
- [✓] **Where they are:** all bombs sit well below the horizon inside the clear lower-right nose-blister glass, completely clear of the Mk XIV sight and opaque nose floor shelf, dropping away and down into the fiery glow.
- [✓] **How they look:** darkened the baked 512×512 RAF bomb paint & muted ochre stencil band (no glowing yellow), removed compositor glare, and lit for dark green / near-black silhouettes against the bright searchlight/fire haze with only a thin orange underside rim and a brief subtle cool-white searchlight glint.
- [✓] `review/NEON-013/mock-1.jpg` (844×390, 69 KB): cookie just gone, low in the clear glass, large (~1/6 of frame height at ~14 m).
- [✓] `review/NEON-013/mock-2.jpg` (844×390, 69 KB): ~2 s later, cookie small and deep below (~62 m) with 10 tumbling SBC containers strung out above it in a falling line below the horizon.
- [✓] `assets/models/bombs.glb` re-exported with the darker baked 512×512 texture: **46.2 KB** (≤ 200 KB), Cookie 566 tris (≤ 600), SBC 64 tris (≤ 200).
- [ ] Push 2 (`src/scene/bomb-drop.js`, `src/main.js`, `drop-1..3.jpg`): waiting for Claude's and the owner's OK.

## Budget check (asset & geometry)
- Cookie: **566 tris** (≤ 600) · SBC: **64 tris** (≤ 200) · 1+10 total: **1,206 tris** (≤ 3,000)
- `assets/models/bombs.glb`: **46.2 KB** (≤ 200 KB), single 512×512 baked texture embedded
- Stills: `nose-now.jpg` 71 KB, `mock-1.jpg` 69 KB, `mock-2.jpg` 69 KB (each ≤ 300 KB)

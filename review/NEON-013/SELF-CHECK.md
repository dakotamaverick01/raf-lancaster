# NEON-013 — Push 1 Self-Check (Mock-up)

## Done when (Push 1)
- [✓] `tools/blender/bombs.py` builds the 4,000 lb "cookie" (2.4 m × 0.8 m, dull dark green, yellow stencil band + red nose ring, plain blunt drum, 566 triangles ≤ 600) and the 250 lb SBC incendiary container (1.5 m × 0.29 m box with end caps, 64 triangles ≤ 200).
- [✓] Single `assets/models/bombs.glb` containing both meshes (`Cookie`, `SBC`), one shared material with one embedded 512×512 baked AO+albedo JPEG texture, **48.9 KB** (≤ 200 KB). Credit line added to `assets/CREDITS.md`.
  - Note on Draco: Ubuntu's headless Blender 4.0.2 build omits `libextern_draco.so`, so `bombs.py` passes `export_draco_mesh_compression_enable=True` (level 6) and Blender falls back to standard GLB encoding; total file size is still 48.9 KB (under a quarter of the 200 KB cap) and loads via standard `GLTFLoader` + `DRACOLoader`.
- [✓] `review/NEON-013/nose-now.jpg` (844×390, 60 KB) captured from `/?view=nose&nosound`.
- [✓] `review/NEON-013/mock-1.jpg` (844×390, 58 KB) composited from `VIEWS.nose` over `nose-now.jpg`: cookie ~15–17 m away, just dropped, lit orange from the fires below with a cool searchlight rim.
- [✓] `review/NEON-013/mock-2.jpg` (844×390, 59 KB) composited from `VIEWS.nose` over `nose-now.jpg`: ~2 s later, cookie ~70 m down/away shrinking into the burning town, 10 tumbling SBC containers strung out after it.
- [ ] Push 2 (`src/scene/bomb-drop.js`, `src/main.js`, `drop-1..3.jpg`): waiting for Claude's and the owner's OK.

## Budget check (asset & geometry)
- Cookie triangles: **566** (budget ≤ 600)
- SBC triangles: **64** (budget ≤ 200)
- Total if 1 cookie + 10 SBCs live in Push 2: `566 + 10 × 64 = 1,206` triangles (budget ≤ 3,000), 1 shared material (≤ 2 draw calls: 1 cookie + 1 `InstancedMesh` of 10 SBCs, 0 when idle), 0 lights.
- `assets/models/bombs.glb`: **48.9 KB** (budget ≤ 200 KB), single baked 512×512 texture embedded.
- Review stills: `nose-now.jpg` 60 KB, `mock-1.jpg` 58 KB, `mock-2.jpg` 59 KB (each ≤ 300 KB).

## Note for Claude before Push 2
In `VIEWS.nose` (`x: 0.10, y: 0.30, z: -4.28, yaw: 0.07, pitch: -0.20, fov: 50°`), the bottom edge of the camera frustum is `-36.5°` below horizontal looking forward (`-Z`). Anything starting at literal bomb-bay coordinates (`z = -1.0..+2.0`) and lagging aft (`+Z`) sits behind/below the default nose camera frustum and is invisible unless the viewer drags steeply down. For the Push 1 mock-ups we placed the drop arc forward in the clear lower-right nose-blister frustum so it reads through the glass; please confirm whether Push 2 should use a forward-biased visual drop trajectory (so `?view=nose&droptest` shows the bombs dropping cleanly in the default nose view) or literal `z = -1..+2` coordinates.

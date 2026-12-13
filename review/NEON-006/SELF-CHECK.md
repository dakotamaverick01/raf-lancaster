# NEON-006 Self-Check (Push 1 = mock-up)

- [✓] `tools/blender/rear_turret.py` runs headless in Blender 4.0 and builds the FN20 rear turret, gunner's seat, GM2 reflector sight, twin control handles, four slim .303 Brownings with ammo feed chutes, and tail fuselage + horizontal tailplane + twin elliptical fins in scene coordinates matching `VIEWS.rear` (`0, 1.14, 10.64`) — `review/NEON-006/mock-rear.jpg`, `review/NEON-006/mock-rear-side.jpg`.
- [✓] Baked AO + soft fill into one 2048×2048 colour atlas (`assets/models/rear-turret-atlas.jpg`, 441 KB) and generated a separate 512×512 greyscale edge-frost texture (`assets/models/rear-turret-frost.png`, 88 KB).
- [?] `assets/models/rear-turret.glb` exported at **1,016 KB (0.99 MB, ≤ 2 MB)** with **2 meshes (2 draw calls)** and **8,394 triangles** (7,060 opaque + 1,334 perspex). Note: Blender's system package lacks `libextern_draco.so`, so the GLB is currently uncompressed (still well under the 2 MB limit).
- [✓] Two Blender night mock-up stills from `VIEWS.rear` (78° vertical FOV, 16:9, orange city glow below): `review/NEON-006/mock-rear.jpg` (170 KB) and `review/NEON-006/mock-rear-side.jpg` (146 KB).
- [?] Push 2 (scene integration in `src/scene/lanc-rear.js`, live readout, `rear-before/after/side.jpg`) — waiting for mock-up approval before starting Push 2.
- [✓] `node tools/check.mjs NEON-006` PASS; no disallowed files touched; other seats unchanged.

## Geometry & Asset Budget (Push 1)
- Meshes / draw calls: **2** (`RearTurret_Opaque` + `RearTurret_Perspex`) vs stand-in's 4 (projected delta: -2 draws, budget ≤ +4).
- Triangles: **8,394** total (projected delta well under ≤ +40k).
- Textures: colour atlas 2048×2048 (≤ 2048²), frost map 512×512.
- Asset size: `rear-turret.glb` = 1,016 KB (≤ 2 MB).

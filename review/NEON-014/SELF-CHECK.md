# NEON-014 Self-Check (Push 1 — Model + Stills)

## Done when
- ✓ Push 1: the turret is its own part (`Turret_Opaque` + `Turret_Perspex`, origin at turret ring centre `[0, 0.45, 10.68]`), turning on its ring while `Tail_Opaque` stays fixed, with no holes at ±70° (closed curved rear fairing/sliding doors on the turret; closed dark recessed bulkhead, fairing bezel, and lower plinth on the fuselage end). Shown in `swing-0.jpg`, `swing-left.jpg`, `swing-right.jpg`, `inside-70.jpg`.
- ? Push 2: `src/scene/lanc-rear.js` pivot & `?turret=0.8` pending Claude's OK on Push 1.
- ✓ `node tools/check.mjs NEON-014` PASS.

## Budget & counts
- Geometry: `Turret_Opaque` 6,764 tris + `Tail_Opaque` 3,362 tris + `Turret_Perspex` 1,302 tris = **11,428 tris** (budget: ≤ 12,000 tris).
- Textures: 1 shared 2048×2048 colour atlas (`assets/models/rear-turret-atlas.jpg`) + 1 512×512 frost alpha map (`assets/models/rear-turret-frost.png`).
- GLB: `assets/models/rear-turret.glb` = **1,044.7 KB** (budget: ≤ 2 MB).
- Stills (`844×390`, JPG ≤ 300 KB): `swing-0.jpg` (37.5 KB), `swing-left.jpg` (35.3 KB), `swing-right.jpg` (32.9 KB), `inside-70.jpg` (31.3 KB).
- Note: Blender 4.0.2 from Ubuntu apt lacks `libextern_draco.so`, so the GLB exported uncompressed at 1.02 MB (still well under the 2 MB budget).

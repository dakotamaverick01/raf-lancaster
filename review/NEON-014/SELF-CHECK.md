# NEON-014 Self-Check (Push 1 + Push 2)

## Done when
- ✓ Push 1: the turret is its own part (`Turret_Opaque` + `Turret_Perspex`, origin at turret ring centre `[0, 0.45, 10.68]`), turning on its ring while `Tail_Opaque` stays fixed, with no holes at ±70° (closed curved rear fairing/sliding doors on the turret; closed dark recessed bulkhead, fairing bezel, and lower plinth on the fuselage end). Shown in `swing-0.jpg`, `swing-left.jpg`, `swing-right.jpg`, `inside-70.jpg`.
- ✓ Push 2: `src/scene/lanc-rear.js` mounts `Turret_Opaque`, `Turret_Perspex`, and the four Meshy Browning .303 guns under one pivot group at `[0, 0.45, 10.68]` while `Tail_Opaque` stays fixed; exposes `ctx.rearTurret = { pivot, setYaw(rad) }` (+ = to gunner's left, clamped ±1.55); `?turret=0.8` sets yaw at load without moving the camera. Shown in `rear-0.jpg` (unchanged at 0) and `rear-turret-08.jpg` (`?view=rear&turret=0.8`, turret + guns swung left).
- ✓ `node tools/check.mjs NEON-014` PASS.

## Budget & readout (844×390 headless Chrome)
- Rear view readout (`?view=rear` and `?view=rear&turret=0.8`): **36 draws, 187.2k tris** (+1 draw for the `Turret_Opaque`/`Tail_Opaque` split; shared single baked `MeshLambertMaterial`; 0 new lights; 0 page/console errors).
- `src/scene/lanc-rear.js`: **6.3 KB** (budget: < 15 KB).
- Model geometry: `Turret_Opaque` 6,764 tris + `Tail_Opaque` 3,362 tris + `Turret_Perspex` 1,302 tris = **11,428 tris** (budget: ≤ 12,000 tris).
- Textures: 1 shared 2048×2048 colour atlas (`assets/models/rear-turret-atlas.jpg`) + 1 512×512 frost alpha map (`assets/models/rear-turret-frost.png`).
- GLB: `assets/models/rear-turret.glb` = **1,044.7 KB** (budget: ≤ 2 MB).
- Stills (`844×390`, JPG ≤ 300 KB): `swing-0.jpg` (38 KB), `swing-left.jpg` (36 KB), `swing-right.jpg` (33 KB), `inside-70.jpg` (32 KB), `rear-0.jpg` (50 KB), `rear-turret-08.jpg` (52 KB).

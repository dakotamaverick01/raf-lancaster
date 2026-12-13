# NEON-006b Self-Check (Push 1b = mock-up, round 2)

## Fix list (NEON-006b)
1. **Lens (50° vertical, 2.16:1, 1688×780):** ✓ — Both `review/NEON-006/mock-rear-2.jpg` (148 KB) and `review/NEON-006/mock-rear-side-2.jpg` (169 KB) rendered at 1688×780, 50° vertical FOV (~91° horizontal).
2. **Night, not dusk:** ✓ — Near-black midnight navy sky with sparse stars, zero sunset horizon band, warm orange fire glow strictly from below/behind on undersides, far searchlight beams, and one distant flak flash (`mock-rear-2.jpg`). Matt black/dark charcoal turret interior picked out by underglow.
3. **Nothing chunky near the eye:** ✓ — Slim 2 cm metal frame strips; cradles, hydraulic rams and feed chutes tucked low/outboard; four slim .303 Brownings positioned at lower-left and lower-right with receivers, cocking handles, brass ammo belts, perforated cooling jackets and slim barrels running away from the eye (`mock-rear-2.jpg`, `mock-rear-side-2.jpg`).
4. **The open cut-out:** ✓ — Hero 30×40 cm clear-vision opening straight ahead of the face with no perspex and jagged frost/ice crusted around its inner rim (`mock-rear-2.jpg`).
5. **Frost, not speckle:** ✓ — Pane centres strictly 0.0 in `rear-turret-frost.png` (pure transparent BSDF, zero centre speckle); crystalline dendritic frost builds from frame edges/corners; 48-sample adaptive Cycles render (`mock-rear-2.jpg`, `mock-rear-side-2.jpg`). Note: system Blender 4.0.2 has no OpenImageDenoise compiled in (`DENOISERS: []`), so clean output comes from adaptive 48 samples + clamped indirect + pure transparent pane centres.
6. **Side view:** ✓ — Aft fuselage, horizontal tailplane and tall oval Lancaster vertical fin & rudder rendered in dark matt camouflage lit strictly by orange fire glow from below, never white (`mock-rear-side-2.jpg`).

## Asset & Budget Check (Push 1b)
- `assets/models/rear-turret.glb`: **903 KB** (≤ 2 MB), **2 meshes (2 draws)**, **9,258 triangles** (7,808 opaque + 1,450 perspex).
- Textures: `rear-turret-atlas.jpg` 2048×2048 (≤ 2048²), `rear-turret-frost.png` 512×512.
- `node tools/check.mjs NEON-006`: **PASS**.
- Push 2 (scene integration in `src/scene/lanc-rear.js`, live readout) pending mock-up approval.

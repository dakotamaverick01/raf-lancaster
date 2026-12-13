# NEON-005 / NEON-005b — Self-Check (Push 2 = In Scene)

| Requirement | Status | Evidence / Notes |
| --- | --- | --- |
| Push 1 mock-up approved, Push 2 scene matches it: curved canopy, clear glass with edge frost, matt black panel with green dials, soft baked depth, target-frame layout | ✓ | `review/NEON-005/cockpit-after.jpg`, `review/NEON-005/cockpit-up.jpg` |
| 005b #1: Re-aim `VIEWS.cockpit` for 50° vertical lens (pilot lower-left, engineer right, panel lower-middle, canopy top half) | ✓ | `review/NEON-005/cockpit-after.jpg` (`x: 0.22, y: 1.36, z: -1.62, yaw: 0.14, pitch: 0.06`) |
| 005b #2 & #3: Re-baked matt black near-black AO (~4–6% base, ~12% worn edges) + baked green UV dial spill on panel, yoke, throttle levers (no extra live light) | ✓ | `assets/models/cockpit-bake.jpg` (2048², 140 KB), `assets/models/cockpit.glb` (1.02 MB), `review/NEON-005/cockpit-after.jpg` |
| 005b #4: Clear pane middles (~0.08 opacity) with visible crystalline frost crusting edges & corners of every pane (same one lightweight glass material, no refraction) | ✓ | `src/scene/lanc-glass.js`, `review/NEON-005/cockpit-after.jpg`, `review/NEON-005/cockpit-up.jpg` |
| 005b #5: Side blisters as shallow perspex bulges with connecting frame bars & rim flange, same glass material | ✓ | `tools/blender/cockpit.py`, `review/NEON-005/cockpit-after.jpg`, `review/NEON-005/cockpit-up.jpg` |
| 005b #6: Scene searchlights, flak (`ctx.flash`), bombers preserved; stand-in cockpit hull/canopy/panel/seats removed; nose & aft unchanged | ✓ | `review/NEON-005/cockpit-after.jpg`, `review/NEON-005/nose.jpg` |
| Budget met (≤ 60 draws, ≤ 450k tris, 3 live lights, 1 shadow map, `.glb` ≤ 2 MB, `.js` < 15 KB); warm phone quick test ≤ 13.5 ms | ? | Readouts pass: cockpit `51 draws, 353.0k tris` (down from 53 / 415k), cockpit-up `49 draws, 327.5k tris`, nose `39 draws, 261.4k tris`; 3 lights / 1 shadow map; dropped stand-in 2K PBR in cockpit; `cockpit.glb` 1.02 MB. Warm iPhone ms marked `?` for owner's quick test. |
| `node tools/check.mjs NEON-005` PASS | ✓ | Verified before push |

## On-Screen Readouts (844×390, load 1)
- `cockpit-after.jpg`: `draws 51  tris 353.0k · pr 1 · g1 · sh · load 1 · cockpit`
- `cockpit-up.jpg`: `draws 49  tris 327.5k · pr 1 · g1 · sh · load 1 · cockpit`
- `nose.jpg`: `draws 39  tris 261.4k · pr 1 · g1 · sh · load 1 · nose`

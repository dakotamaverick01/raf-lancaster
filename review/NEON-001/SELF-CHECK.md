# NEON-001 Self-Check

## Done when
- ✓ **All four views open with no errors in the console, and show the inside and crew stand-ins moving.**
  - `cockpit.jpg`: pilot (left), flight engineer (right), bomb aimer below, instrument panel & canopy frames, 0 console/page errors.
  - `nose.jpg`: bomb aimer lying prone facing forward into the nose blister, 0 errors.
  - `aft.jpg`: navigator & wireless operator looking forward toward the cockpit, 0 errors.
  - `rear.jpg`: FN20 rear turret looking aft past four .303 Browning barrels and perspex frames, 0 errors.
- ✓ **Readout: triangles and draw calls in the budget above; exactly ≤ 3 live lights; `ctx.flash` visibly lights the crew and panel.**
  - Live lights counted by traversing `ctx.scene` (`?debug` -> `window.__lanc.scene.traverse(o => o.isLight)`): **3 live lights**, **1 shadow map (1024²)**:
    1. `moonLight` (`DirectionalLight`, `castShadow = true`, `1024×1024`, redraws every 2nd frame)
    2. `instrumentGlow` (`PointLight`, `castShadow = false`)
    3. `cockpitLamp` (`PointLight`, `castShadow = false`)
  - `ctx.flash` slow warm/cold flicker visibly lights the fuselage walls, panels, and crew shoulders/helmets (`cockpit.jpg`, `aft.jpg`, `load2.jpg`).
  - `load2.jpg`: readout displays `load 2`.
- ✓ **`?bench=short` finishes and shows the result line with Copy.**
  - `bench.jpg`: completes all 23 phases (`inside-lights`, `shadow`, `textures`, `crew`, `post`, plus part-2 placeholders `fires`, `smoke`, `searchlights`, `flak`, `markers`, `bombers` interleaved with `all`), ends with `all ... ms / 26`, Copy button only (no Save link).
- ✓ **`node tools/check.mjs NEON-001` prints PASS, `review/NEON-001/SELF-CHECK.md` saved, branch pushed.**

## Readout vs Budget (844×390)

| View | Draws (budget ≤ 60) | Triangles (budget 120–180k) | Live lights (budget ≤ 3) | Shadow maps (budget 1) |
| --- | --- | --- | --- | --- |
| `cockpit` | 28 | 166.0k | 3 | 1 |
| `nose` | 27 | 165.3k | 3 | 1 |
| `aft` | 28 | 166.0k | 3 | 1 |
| `rear` | 28 | 100.4k | 3 | 1 |
| `load=2` (`cockpit`) | 28 | 166.0k | 3 | 1 |

- All JS files under 15 KB; all assets under 2 MB; all review JPGs ≤ 85 KB (under 300 KB).
- Headless SwiftShader draw ms in `bench.jpg` is software-rendered and not representative of phone GPU speed; real ms will be measured on the owner's warm iPhone.

# NEON-009 Self-Check (Push 1 = mock-up)

## Push 1 deliverables
- ✓ `tools/blender/nose.py` runs headless (`blender --background --python tools/blender/nose.py`) and builds the Lancaster nose section (`z ≈ -3.55..-5.88`), blister ring & dome, optically flat aiming panel + floor window, Mk XIV sighting head on its port mount with tilted reflector glass, starboard bomb selector/fuzing panel, bomb-release "tit" on coiled cable, prone quilted cushion, and FN5 front turret base + `.303` ammo feed chutes above.
- ✓ Baked ambient occlusion + worn matt-black paint into one 2048×2048 atlas (`assets/models/nose-atlas.jpg`, 417 KB) + 512×512 amber-green sword reticle (`assets/models/nose-reticle.png`, 41 KB) + 512×512 crystalline edge-only frost (`assets/models/nose-frost.png`, 356 KB).
- ✓ Exported `assets/models/nose.glb` (1,358 KB / 1.33 MB, uncompressed — well under 2 MB; Ubuntu Blender 4.0.2 lacks `libextern_draco.so`).
- ✓ `review/NEON-009/mock-nose.jpg` (1688×780, 129 KB): 50° vertical, 2.16 : 1 lens, looking down-forward through the Mk XIV sight and frosted blister at the burning blacked-out town below, lit only by glow from below and the sight's amber-green line.
- ✓ `review/NEON-009/mock-nose-side.jpg` (1688×780, 89 KB): same 50° lens looking right at the starboard bomb selector & fuzing panel (14 guarded toggles, 3 rotary knobs, master switch, conduits), dark matt black lit only by fire glow through the blister.
- ? Push 2 (`src/scene/lanc-nose.js`, live scene readout, replacing stand-ins in `lanc-inside.js`) intentionally deferred until Push 1 mock-up is approved.

## Budget check (model, Push 1)
| Metric | Budget | Measured | Status |
| --- | --- | --- | --- |
| Model triangles | ≤ 30,000 | **13,870** (`opaque`: 12,208, `glass`: 1,660, `reticle`: 2) | ✓ |
| Draw calls (meshes/materials) | ≤ +4 | **3** (`nose_opaque`, `nose_glass`, `nose_reticle`) | ✓ |
| Textures | ≤ 2048² | 2048² atlas, 512² frost, 512² reticle | ✓ |
| `assets/models/nose.glb` | ≤ 2 MB | **1.33 MB** (1,358 KB) | ✓ |
| Review stills | ≤ 300 KB | `mock-nose.jpg` 129 KB, `mock-nose-side.jpg` 89 KB | ✓ |
| Live lights | no new lights | 0 exported (render-only lights in `RenderEnv` excluded from GLB) | ✓ |

## Notes for Push 2
- Recommended `VIEWS.nose` for the 50° vertical lens: `{ x: 0.10, y: 0.30, z: -4.28, yaw: 0.07, pitch: -0.20, area: 'forward' }` (frames circular blister ring, Mk XIV sight + reticle, flat aiming window, prone cushion, and bomb-release "tit").
- Stand-in pieces in `src/scene/lanc-inside.js` this model will replace: `noseHull` (lines 99–102), nose blister metal ribs & Mk XIV stand-in (lines 125–132), nose step-down floor & prone cushion (lines 157, 161), and `blisterDome` (lines 165–172).

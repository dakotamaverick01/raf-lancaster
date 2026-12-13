# NEON-009 / NEON-009b Self-Check (Push 2 = in the scene)

## Push 1 (approved mock-up)
- ✓ `tools/blender/nose.py` builds the Lancaster nose (`z ≈ -3.55..-5.88`), blister ring & dome, optically flat aiming panel + floor window, Mk XIV sighting head on port mount, starboard bomb selector/fuzing panel, bomb-release "tit" on coiled cable, prone cushion, and FN5 front turret base + `.303` ammo chutes.
- ✓ `review/NEON-009/mock-nose.jpg` (129 KB, 1688×780) and `review/NEON-009/mock-nose-side.jpg` (89 KB, 1688×780) at 50° vertical, 2.16 : 1.

## Push 2 (`NEON-009b`)
- ✓ `tools/blender/nose.py` updated to split the Mk XIV sighting head and its glowing aiming line into their own named meshes (`Mk14Head`, `Mk14Line`), sharing the single 2048×2048 baked AO atlas (`assets/models/nose-atlas.jpg`, 415 KB). Re-baked and re-exported `assets/models/nose.glb` (1,229 KB / 1.20 MB).
- ✓ Verified `nose.glb` JSON structure: 4 nodes/meshes (`nose_opaque`, `Mk14Head`, `nose_glass`, `Mk14Line`, 1 primitive each), 3 materials (`NoseBakedAtlas`, `NosePerspexGLB`, `NoseReticleGLB`), 3 images (`nose-atlas`, `nose-frost`, `nose-reticle`).
- ✓ `src/scene/lanc-nose.js` (4.0 KB, < 15 KB budget) exports `create(ctx)` (and `NOSE_VIEW`), loads `assets/models/nose.glb` into `ctx.plane` (hidden in `rear` view), applies shared `MeshStandardMaterial` (`emissiveIntensity: 0.1`, `roughness: 0.5`, `metalness: 0.45`, `ctx.flash`) to `nose_opaque` and `Mk14Head`, edge-frosted `MeshLambertMaterial` (`emissiveIntensity: 0.12`, `opacity: 0.62`, `ctx.flash`, clear center) to `nose_glass`, and HDR additive emissive `MeshBasicMaterial` to `Mk14Line`. Exposes `ctx.nose = { group, root, head, line }` for easy swapping of `Mk14Head` / `Mk14Line`.
- ? Live in-scene screenshot with `lanc-nose.js` wired: `src/main.js` and `src/scene/lanc-inside.js` are outside `Allowed files` (Claude wires `lanc-nose.js` in `main.js` and removes the stand-ins after merge). Verified baseline `?view=nose&nosound` at 844×390 (33 draws, 259.4k tris, 0 JS errors) and validated `src/scene/lanc-nose.js` syntax/imports via `node tools/check.mjs NEON-009`.

## Wiring notes for Claude
- **Wire in `src/main.js`:** import `* as lancNose from './scene/lanc-nose.js'` and add `['lanc-nose', lancNose]` to `SCENE_MODULES` (right after `lanc-inside`).
- **Recommended `VIEWS.nose` (50° vertical lens, also exported as `NOSE_VIEW`):**
  `nose: { x: 0.10, y: 0.30, z: -4.28, yaw: 0.07, pitch: -0.20, area: 'forward' }`
- **Stand-in pieces in `src/scene/lanc-inside.js` replaced by `nose.glb`:**
  - `noseHull` (lines 93–97)
  - Nose blister metal ribs & Mk XIV bombsight stand-in (lines 112–120)
  - Nose step-down floor (`addBox(floorGeos, 1.38, 0.08, 2.2, 0, -0.34, -4.55, ...)`) and prone cushion (`addBox(floorGeos, 0.68, 0.10, 1.25, -0.14, -0.24, -4.55, ...)`)
  - `blisterDome` in `glassGeos`
- **Swapping the Mk XIV sighting head later:** `Mk14Head` (centered around `[-0.02, 0.06, -4.96]` in aircraft coords) and `Mk14Line` (tilted reflector reticle plane) are separate named meshes under `noseGlbRoot` (also referenced at `ctx.nose.head` and `ctx.nose.line`).

## Budget check
| Metric | Budget | Measured | Status |
| --- | --- | --- | --- |
| Model triangles | ≤ 30,000 | **13,866** (`nose_opaque`: 10,592, `Mk14Head`: 1,616, `nose_glass`: 1,656, `Mk14Line`: 2) | ✓ |
| Draw calls added | ≤ +4 | **+4** (4 meshes, 1 primitive each) | ✓ |
| `assets/models/nose.glb` | ≤ 2 MB | **1.20 MB** (1,229 KB) | ✓ |
| Textures | ≤ 2048² | 2048² atlas (415 KB), 512² frost (115 KB), 512² reticle (41 KB) | ✓ |
| `src/scene/lanc-nose.js` | < 15 KB | **4.0 KB** | ✓ |
| Live lights | no new lights | **0** | ✓ |
| `node tools/check.mjs NEON-009` | PASS | **PASS** | ✓ |

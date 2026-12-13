# NEON-009 — The bomb aimer's nose and the Mk XIV sight: Blender model, baked shading (two pushes)

**Branch:** `neon/009-nose-look` · Follow `AGENTS.md`. Runs alongside NEON-005b, NEON-006c and NEON-008: no shared
files (you do **not** edit `lanc-inside.js`; Claude removes the stand-in nose after your merge).

## Goal
From `?view=nose` you lie prone in the Lancaster's nose, like `reference/target-frames/nose.jpg` with the fixes in
`NOTES.md`: the big frosted perspex blister wrapping below and ahead of you, the **Mk XIV bombsight head** right in
front of your face with its tilted reflector glass and the glowing sword-shaped aiming line, the bomb-release
"tit" on its cable in your gloved reach, the selector panel on the right wall, the front turret's floor and guns'
feed above. Matt black, cramped. Through it: the burning town far below.

## Your task
**Push 1 = mock-up (stop after it).**
1. `tools/blender/nose.py`, run headless, builds the nose section from the cockpit floor forward (`z ≈ -3.6..-5.2`,
   match `lanc-inside.js` `noseHull`, `blisterDome` and `VIEWS.nose`): blister frame and glazing, the optically
   flat aiming panel at the bottom of the blister, the Mk XIV sighting head on its mount (follow wartime photo
   CH12283 linked in `reference/lancaster-dossier.md`), the bomb selector/fuzing panel, the prone cushion, the
   front turret's base above. Matt black paint, worn edges.
2. Bake ambient occlusion on near-black paint into one atlas (≤ 2048²); the reflector line as an emissive texture
   (amber-green). Export `assets/models/nose.glb` (≤ 2 MB).
3. Two Blender stills at the `nose` seat camera, **50° vertical, 2.16 : 1** (the scene's lens): `mock-nose.jpg`
   (through the sight, looking down-forward), `mock-nose-side.jpg` (looking right at the selector panel). Dark,
   only glow from below and the sight's line. Push, write "Push 1 = mock-up", **stop**.

**Push 2 = in the scene (after the go-ahead).**
4. `src/scene/lanc-nose.js` (new) loads `nose.glb` into `ctx.plane`, baked colour + emissive line, keeps `ctx.flash`.
   Tell Claude which stand-in pieces in `lanc-inside.js` it replaces and the `VIEWS.nose` numbers for the new lens.
   Claude wires it in `main.js` and removes them.

## Allowed files
- `tools/blender/nose.py`, `assets/models/nose.glb`, `assets/models/nose-*`
- `src/scene/lanc-nose.js` (new)
- `assets/CREDITS.md`, `review/NEON-009/*`

## Read first (don't change)
- `reference/target-frames/nose.jpg`, `NOTES.md`, `reference/lancaster-dossier.md`
- `src/scene/lanc-inside.js` (nose stand-in, `VIEWS.nose`), `src/scene/flash.js`, `src/scene/meshy-man.js`

## Budget (phone)
The nose is the heaviest view (bomb run, ≤ 26 ms; measured 13.5). Inside line ≤ 3.0 ms, ≤ +4 draws, ≤ 30k
triangles for the model, 3 live lights, 1 shadow map, no new lights. Textures ≤ 2048². `.js` < 15 KB.

## Done when
- Mock-up approved, then the scene matches it. `node tools/check.mjs NEON-009` PASS, `SELF-CHECK.md`, pushed, ≤ 5 lines.

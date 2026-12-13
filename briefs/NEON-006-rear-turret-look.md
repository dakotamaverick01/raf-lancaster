# NEON-006 — The real FN20 rear turret: Blender model, four .303s, frost (two pushes)

**Branch:** `neon/006-rear-turret` · Follow `AGENTS.md`. Runs alongside NEON-005 and NEON-007: no shared files.

## Goal
From `?view=rear` you are the rear gunner in a **tiny** Frazer-Nash FN20 turret: four slim .303 Browning barrels,
two either side of your head, poking out through slots; perspex all round with **frost and ice at the edges**;
the clear-vision **cut-out panel open** in front of your face; the twin tail fins either side; the burning city
behind and below. Cramped, cold, exposed. Feel: `reference/target-frames/rear.jpg`. Accuracy: `NOTES.md`
(the picture's guns are too big and the turret too roomy: follow the photos, not the picture).

## Why
`src/scene/lanc-rear.js` is a stand-in (boxes and cylinders). The rear gunner's look back at the burning city
is two of our beats (shot list), so it needs to be one of the best frames in the piece.

## Your task
**Push 1 = mock-up (stop after it).**
1. `tools/blender/rear_turret.py`, run headless, builds the FN20 turret, the gunner's seat and the tail end of
   the fuselage around it, in the scene's own units and axes (match `lanc-rear.js` and `VIEWS.rear` in
   `lanc-inside.js`). Real proportions from the wartime photo TR187 and the Duxford detail photo linked in
   `reference/lancaster-dossier.md`: the gunner's head is almost touching the perspex; four Brownings with
   ammunition feed chutes; reflector gunsight ahead of the face; the open cut-out panel.
2. Bake ambient occlusion + soft fill into one colour atlas (≤ 2048²); frost as a separate small greyscale
   texture for the perspex. Export `assets/models/rear-turret.glb` (Draco, ≤ 2 MB).
3. Two Blender stills from the `rear` seat camera (50° vertical, 2.16 : 1: the scene's lens since 13 Dec): `review/NEON-006/mock-rear.jpg` (looking back),
   `mock-rear-side.jpg` (looking left at the tail fin and guns). Night, orange glow below. Push, write
   "Push 1 = mock-up", **stop** until Claude and the owner reply.

**Push 2 = in the scene (after the go-ahead).**
4. Rewrite `lanc-rear.js` to load the `.glb` (keep `buildRearSection`'s export so `lanc-inside.js` still works,
   or say in notes exactly which one line in `lanc-inside.js` Claude must change). Re-aim `VIEWS.rear` for the 50° lens if needed (say which numbers in notes; Claude changes `lanc-inside.js`). Perspex uses one see-through
   material with edge-only frost (no refraction). Keep `ctx.flash`.

## Allowed files
- `tools/blender/rear_turret.py`
- `assets/models/rear-turret.glb`, `assets/models/rear-turret-*`
- `src/scene/lanc-rear.js`
- `assets/CREDITS.md`
- `review/NEON-006/*`

## Read first (don't change)
- `reference/target-frames/rear.jpg`, `NOTES.md`, `reference/lancaster-dossier.md` (TR187, Duxford photos)
- `src/scene/lanc-inside.js` (`VIEWS.rear`, how `buildRearSection` is called), `src/scene/flash.js`,
  `src/scene/meshy-man.js` (Draco loading)

## Budget (phone)
Rear view is shown in the bomb run (≤ 26 ms) and possibly the ride (≤ 12 ms): design for 12. Inside line
≤ 3.0 ms (whole inside budget: one position on screen at a time). Rear seat after push 2: ≤ +4 draws,
≤ +40k triangles versus now, 3 live lights, 1 shadow map, no new lights. Textures ≤ 2048². `.js` < 15 KB.

## Look at it
Push 2: `node tools/serve.mjs`, 844×390, save to `review/NEON-006/`: `rear-after.jpg` (`?view=rear`),
`rear-side.jpg` (same seat, look left), `rear-before.jpg` (from `main`), and the readout line in your notes.

## Done when
- Mock-up approved, then the scene matches it: cramped FN20, four slim guns by the head, open cut-out, frosted
  edges, tail fins, city behind.
- Budget met; other seats unchanged.
- `node tools/check.mjs NEON-006` PASS, `SELF-CHECK.md` saved, pushed, ≤ 5 lines.

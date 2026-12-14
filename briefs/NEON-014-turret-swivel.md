# NEON-014 — The rear turret swings: split it from the tail

**Branch:** `neon/014-turret-swivel` · Follow `AGENTS.md`. Push and stop: no walkthrough, no summary.
Two pushes in the same chat: **push 1** = parts 1–2 (model + stills), **push 2** = part 3 after Claude's OK.

## Goal
In the rear-gunner shots the owner's drag should **swing the whole turret**: perspex, frame, ammunition chutes,
the four Brownings and the gunner's view, round the turret ring, while the tail fins, rudders and fuselage stay put.
The real FN20 traversed about **±90°** either side of straight back. Today the turret and the tail are one baked mesh
(`RearTurret_Opaque` in `assets/models/rear-turret.glb`), so nothing can move on its own.

## Your task
**Push 1**
1. In `tools/blender/rear_turret.py`, split the export into separate objects: **`Turret_Opaque`** + **`Turret_Perspex`**
   (everything that turns with the turret) and **`Tail_Opaque`** (aft fuselage, fins, rudders, tailplane stubs: everything
   that stays). The turret's origin = the **centre of the turret ring** (its vertical turning axis). Close any hole the
   split leaves: with the turret swung 90° you must not see through the fuselage end or into empty space; the
   fuselage end gets a dark ring/bulkhead behind the turret. Re-bake as needed; keep one atlas if you can.
   Same budget: ≤ 12k triangles for both parts together, same texture sizes, one `.glb` ≤ 2 MB.
2. Stills (Blender is fine, or the scene): `swing-0.jpg`, `swing-left.jpg`, `swing-right.jpg`: the turret at 0, +70°
   and −70°, seen **from outside** behind and above the tail, so the split and the closed fuselage end are visible.
   And `inside-70.jpg`: from the gunner's seat with the turret at +70°, looking out sideways past the tailplane.

**Push 2** (after OK)
3. In `src/scene/lanc-rear.js`: load the new parts; put `Turret_*` and the four Browning guns (`addGuns`) under one
   pivot group at the ring centre; expose `ctx.rearTurret = { pivot, setYaw(rad) }` (+ = to the gunner's left, clamp
   ±1.55). `?turret=0.8` sets it once at load, for screenshots. Don't move the camera: Claude wires the gunner's
   view to follow the turret.

## Allowed files
- `tools/blender/rear_turret.py`, `assets/models/rear-turret.glb`, `assets/models/rear-turret-atlas.jpg`,
  `assets/models/rear-turret-frost.png`
- `src/scene/lanc-rear.js`
- `review/NEON-014/*`

## Read first (don't change)
- `src/scene/lanc-inside.js` (`VIEWS.rear`: the gunner's eye at x 0, y 1.17, z 10.64), `reference/lancaster-dossier.md`
  (FN20), `src/scene/lanc-rear.js` (`GUN_CUTS`, `addGuns`: the Meshy guns are cut into the baked mesh's gun slots)

## Budget (phone)
Same as today in the rear view (34 draws, ~180k tris headless): +1 draw max for the split. No new lights. JS < 15 KB.

## Done when
- Push 1: the turret is its own part, turning on its ring, with no holes at ±70°; stills show it.
- Push 2: `?view=rear&turret=0.8` shows the turret and guns swung, tail fixed; today's rear view unchanged at 0.
- `node tools/check.mjs NEON-014` PASS, `SELF-CHECK.md`, pushed, one line "Pushed neon/014-turret-swivel".

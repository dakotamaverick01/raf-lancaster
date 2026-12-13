# NEON-010b — Fill the fuselage: fixes + push 2 (in the scene)

**Same branch, same chat:** `neon/010-fill-fuselage`. Follow `AGENTS.md` and the original `NEON-010` brief
(allowed files, budget, Draco from the jsDelivr CDN, never a local path). Claude still wires `main.js`.

## Mock-up verdict
Good: the main spar step, the bunk with its blanket, the bulkhead door, the overhead trays.
Not yet good: the walls read as a **bare tube with boxes floating on stalks**, evenly spaced round the ring like a
clock face. It looks like a model kit, not a worn aircraft. Fix these in `fuselage_aft.py`, then do push 2:

1. **Stringers.** Add longitudinal stringers along the skin (hat or Z section, about every 12–15° round the hull,
   `z -1.25 .. 2.34`, broken where formers cross them) plus rivet lines and panel seams baked into the atlas.
   This is the single biggest "real aircraft" cue. Keep it cheap (low-poly profiles, the detail is in the bake).
2. **No floating boxes.** Every box sits flush on the skin, a stringer or a bracket you can see. Remove the thin
   rods that pierce the boxes (they read as antennae).
3. **Cluster, don't scatter.** Group equipment where people work: near the navigator and radio station (port, `z -0.9..0.9`),
   around the spar, by the bulkhead door. Leave some stretches of wall plain between clusters. Vary box sizes
   (some long and low, some tall and thin) instead of one repeated shape.
4. **Bulkhead door** is brighter than everything else: same darkness and fill as the walls.
5. Add a third still, `mock-aft-up.jpg`, from the navigator's seat area (`-0.3, 1.1, -0.4`) looking up at the
   **astrodome** (it does not show in the first two stills).
6. **Push 2 as in NEON-010:** `src/scene/lanc-aft.js`. Check in the scene at `?view=cockpit` (turn round) and `?view=aft`
   that nothing collides with the Meshy props or `lanc-kit.js` pieces listed in NEON-010; move your items, not theirs.
   Screenshots `review/NEON-010/scene-from-seat.jpg` and `scene-aft.jpg` (844×390).
   Note: the Blender here lacks the Draco library, so an uncompressed `.glb` ≤ 2 MB is accepted.

## Done when
- The three stills and two scene shots show the fixes above; budget as NEON-010 (≤ 2 draws, ≤ 30k triangles, ≤ 1.5 ms).
- `node tools/check.mjs NEON-010` PASS, `SELF-CHECK.md` updated, pushed, **one line** ("Pushed neon/010-fill-fuselage").

# NEON-006b — Rear turret mock-up, round 2 (same branch, push 1 again)

**Branch:** `neon/006-rear-turret` (keep working on it) · Follow `AGENTS.md` and `NEON-006`.

Claude's review of push 1: the pipeline is right and the cost is excellent (2 draws, 8.4k triangles, 1 MB;
uncompressed `.glb` is fine while it stays under 2 MB). The dimensions in the script are about right. The
**look** isn't there yet. Fix these, re-render both stills, push, and stop again.

## Fix list
1. **Lens.** You rendered at 78° *vertical* (about 110° across): everything looks far away and the turret looks like
   a room. Render at **50° vertical, 2.16 : 1** (e.g. 1688×780): the phone held sideways, and about 90° across,
   like the target frames. (Claude is asking the owner to use the same lens in the scene.)
2. **Night, not dusk.** No sunset band on the horizon. Sky near-black navy with a few stars; light comes only from
   **below and behind**: the orange glow of the burning city on the undersides of things, a few far searchlight
   beams, one flak flash. The turret interior is matt black/dark grey, mostly in shadow, picked out by that glow.
3. **Nothing chunky near the eye.** The big dark slabs at the left and right edges of `mock-rear.jpg` read as
   furniture, not a turret. Perspex frames are **slim metal strips (2–3 cm)**; rails, cradles and chutes sit low
   and to the sides. The four Brownings should read like the target frame's guns, at **lower-left and lower-right**
   with their receivers, cocking handles and ammunition belts visible, barrels running away from you.
4. **The open cut-out.** The clear-vision panel straight ahead of the face (about 30 × 40 cm) has **no perspex**:
   the night and the city are seen through a hole, with frost and ice crusted on its rim. That hole is the hero
   of this shot.
5. **Frost, not speckle.** Frost is crystalline and builds up from the frame edges and corners; pane centres stay
   clear. No noise spread across whole panes. Turn the render denoiser on (or more samples) so the stills are
   clean.
6. **Side view.** The fuselage and tail fin are **dark matt camouflage** lit only by fire glow from below, never
   white. The fin is the Lancaster's tall oval fin and rudder, seen forward and to the side.

## Same as before
Allowed files, budget and push 2 are unchanged from `NEON-006`. Save `review/NEON-006/mock-rear-2.jpg` and
`mock-rear-side-2.jpg`, update `SELF-CHECK.md` (each fix above ✓/✗/? with the picture), `check.mjs NEON-006` PASS,
push, write "Push 1b = mock-up", stop.

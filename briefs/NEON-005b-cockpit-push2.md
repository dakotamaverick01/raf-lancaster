# NEON-005b — Cockpit: go-ahead for push 2, with fixes (same branch, same chat)

**Branch:** `neon/005-cockpit-look` · Follow `AGENTS.md` and `NEON-005` (pull `main` first: the brief changed).

Claude's review of push 1: **the shape is approved.** Canopy layout, panel with green dials, yoke, throttle quadrant,
engineer's panel and the cost (3 meshes, 13.7k triangles, 1.15 MB; uncompressed is fine under 2 MB) are right.
Do push 2 (parts 4–7 of `NEON-005`) with these fixes:

1. **New lens.** The scene's camera is now **50° vertical** (was 74°; `src/main.js`). Re-aim `VIEWS.cockpit` so the
   framing matches `reference/target-frames/cockpit.jpg`: behind and right of the pilot at the engineer's
   shoulder; pilot's head and shoulder lower-left, panel lower middle, windscreen and roof filling the top half.
2. **Matt black, not blue-grey.** The mock-up is lit evenly like dusk. Re-bake so the bake is mostly **ambient
   occlusion on near-black paint** (base ~4–6 % grey, worn edges ~12 %), with only a faint fill. The light in the
   scene comes from the green dials, flak flashes (`ctx.flash`) and searchlights, not from the bake.
3. **Green dial spill.** The dial faces stay emissive; add a soft green glow baked onto the panel face, the yoke
   and the throttle levers right around the dials (in the bake, not a live light).
4. **Frost.** None shows in the stills. Frost must visibly crust the **edges and corners of every pane** (clear
   middles), same one glass material, no refraction.
5. **Side blisters.** They render as thin floating rings. Make them shallow perspex bulges in the side windows with
   a frame around the rim, the same glass material.
6. Keep the stand-in's searchlights, flak and bombers from the scene (don't bake the white beam).

Budget unchanged: the owner's quick cockpit test must read **≤ 13.5 ms** after this (drop the stand-in's live 2K
materials in the cockpit). Screenshots, self-check and push as in `NEON-005` part "Look at it". One line "Pushed …".

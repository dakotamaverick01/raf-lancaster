# NEON-008b — Burning town: add the target works, then build it in (same branch, same chat)

**Branch:** `neon/008-burning-ground` · Follow `AGENTS.md` and `NEON-008` (pull `main` first). The target's code name
is now **Rudd** (was Swordfish).

Claude's review of push 1: the method is right (colour map + glow map, river, rail yard, dark blacked-out
streets, incendiary speckle). Two changes, then do push 2 (part 3 of `NEON-008`) in the same go:

1. **The target works.** Add a big industrial plant as the aiming point: a cluster of long saw-tooth-roofed sheds,
   a power house with 3–4 tall chimneys, gasometers, sidings off the rail yard, on the river bank, about
   600 × 400 m. The two big blazes (`BLAZE_A`/`BLAZE_B`) and the densest incendiary carpet sit **on and just past
   it** (bombing creep-back runs back along the approach). `bomb-markers.js` reads the plant's centre: put it
   at the point the markers already fall on, or tell Claude its x/z.
2. **A German town, not a grid.** Replace the neat rectangular blocks with a twisty old-town core (curving
   streets, a market square, a church), denser terraces round it and the newer straighter streets only at the edges.
   Keep the river and rail yard.

Re-bake both maps, then build it into the scene (part 3). Screenshots and budget as in `NEON-008`. One line "Pushed …".

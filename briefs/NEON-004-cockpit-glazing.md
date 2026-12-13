# NEON-004 — Honest cockpit glazing: see the sky from the pilot's seat (stand-in at final cost)

**Branch:** `neon/004-cockpit-glazing` · Follow `AGENTS.md`. Can run alongside SCOUT-001 and SCOUT-002.

## Goal
From the `cockpit` seat you see what `reference/target-frames/cockpit.jpg` shows: the pilot and flight engineer
in front of a big framed greenhouse canopy with the night sky, searchlights and flak through it, and the nose below.
Still a stand-in (simple shapes), but at the **final cost**: the glass covers as much of the screen as the real
canopy will, so the speed test measures the cockpit honestly.

## Why
NEON-001's cockpit is a solid tube with a small window ahead (`src/scene/lanc-inside.js`: `lowerHull`,
`aftRoof`, `noseHull`, canopy glass at lines ~78–175). From the cockpit seat it hides almost all of the outside,
so the cockpit reading is too cheap. The real Lancaster canopy is glazed on the front, both sides and the roof.

## Your task
1. **Reshape the forward fuselage around the cockpit**: solid hull below the window line (about shoulder height of
   the seated pilot), then a framed glass canopy above it: flat-panel windscreen ahead, side windows with the small
   bulged blister windows, roof panels. Around 12–20 frame bars, each a simple box. Keep the nose and the bomb
   aimer's blister as they are. Real Lancaster proportions roughly (canopy about 2.4 m long, about 0.9 m tall
   above the sills); `reference/lancaster-dossier.md` will refine this later.
2. **Glass at final cost**: one see-through material for all panels (no refraction), with a **frost texture at the
   panel edges** (one small greyscale texture, ≤ 512², painted in code or a CC0 file), as in the target notes.
3. **Re-aim the `cockpit` seat** if needed so the view matches the target frame: behind and right of the pilot,
   at the engineer's shoulder, looking forward and slightly up; sky fills roughly the top half of the screen.
   Don't change the other seats.

## Allowed files
- `src/scene/lanc-inside.js`
- `src/scene/lanc-glass.js` (new, if `lanc-inside.js` would pass 15 KB)
- `assets/textures/frost/*` (only if you use a CC0 file; credit it)
- `assets/CREDITS.md`
- `review/NEON-004/*`

## Read first (don't change)
- `reference/target-frames/cockpit.jpg` and `NOTES.md`; `src/scene/bomb-sky.js`, `bomb-beams.js` (what's outside)

## Budget (phone)
Inside stays about 80k triangles (± 10k), still 3 live lights and 1 shadow map, +0–2 draw calls. Each `.js` < 15 KB.

## Look at it
Run `node tools/serve.mjs`, browser at 844×390. Screenshot **artifacts** in your Walkthrough, same files in
`review/NEON-004/`:
1. `cockpit-before.jpg` and `cockpit-after.jpg`: `http://localhost:8000/` (before = `main` as you found it)
2. `cockpit-up.jpg`: same seat, look up and left (roof and side glazing, searchlights)
3. `nose.jpg`: `http://localhost:8000/?view=nose` (unchanged)

## Done when
- The cockpit view reads like the target frame's layout: crew in front of a big framed canopy with sky and
  searchlights through it; no solid tube ahead.
- Budget above met; other seats unchanged.
- `node tools/check.mjs NEON-004` prints PASS, `review/NEON-004/SELF-CHECK.md` saved, branch pushed, ≤ 5 lines.

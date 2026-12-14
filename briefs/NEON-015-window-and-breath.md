# NEON-015 — Rear turret: Window glittering away behind us, and the gunner's frozen breath

**Branch:** `neon/015-window-breath` · Follow `AGENTS.md`. Runs alongside NEON-014 (no shared files except one
wiring line in `src/main.js`). Two pushes in the same chat: **push 1** = stills of both effects, **push 2** = timing
polish after Claude's OK (usually small). Push and stop: no walkthrough, no summary.

## Goal
Two small, real details that make the rear turret the coldest, loneliest seat (`reference/script/SHOT-LIST.md`, beat 3
and beat 10; the turret's centre panel is cut out, so the slipstream howls in):

1. **Window.** At 0:44 the engineer says "Starting Window, skip." From the turret we then see bundles of **Window**
   (thin strips of black paper with aluminium foil on one side, ~27 cm × 2 cm, dropped in bundles of a few thousand
   from a chute in the fuselage) **burst open behind and below us** into clouds of strips that tumble, spread and
   fall away in our wake. Each strip is dark until it **flickers silver-white** as it turns: a glitter, strongest where a
   searchlight beam or flak flash lights it (`ctx.flash`). A new bundle every ~4 s for ~20 s, each cloud receding and
   thinning out. Never bright enough to bloom hard; a fine sparkle, not confetti.
2. **Breath.** Every 3–4 s the gunner breathes out: a small soft puff of frozen breath just below and in front of
   his eyes, drifting forward and up a little and torn away by the wind in under a second. Faintly lit by the turret's
   amber glow and by flak (`ctx.flash`), barely visible in the dark until a flash catches it.

## Your task
1. New module `src/scene/turret-air.js` (module contract). Exposes `ctx.turretFx = { window() }`: `window()` starts one
   ~20 s Window sequence. The director (Claude) will call it at 0:44; you don't touch `director.js`.
   `?windowtest` calls `window()` 1 s after board, for your screenshots.
2. Window strips: one instanced draw, ≤ 3,000 strips alive, simple physics (drift back at our speed relative to the
   bundle, gravity, flutter, spin), glitter from a per-strip spin phase × `ctx.flash` + the cold searchlight sweep.
   Placed in the world behind the tail (they leave us), not stuck to the camera.
3. Breath: ≤ 6 soft sprites alive, on the half-res `GLOW_LAYER` (`src/core/glow.js`, big soft see-through rule),
   positioned from `ctx.camera` (so it follows the gunner's head and the coming turret swing, NEON-014).
   Only visible and updated when `ctx.view === 'rear'` (the director switches views at runtime).
4. Wire it in `src/main.js` after `lanc-air`.

## Allowed files
- `src/scene/turret-air.js` (new), `src/main.js` (one import + one wiring line)
- `review/NEON-015/*`

## Read first (don't change)
- `src/scene/lanc-air.js` (how the cabin dust/haze is lit by `ctx.flash` and the lamps), `src/scene/flash.js`,
  `src/core/glow.js`, `src/scene/lanc-inside.js` (`VIEWS.rear`), `reference/bomb-run-facts.md`

## Budget (phone)
Rear view today: 34 draws, ~180k tris (headless). Allowed: **+2 draws**, ≤ 0.5 ms. No lights. JS < 15 KB.

## Look at it
`node tools/serve.mjs`, 844×390. Save to `review/NEON-015/`:
1. `window-1.jpg`, `window-2.jpg`, `window-3.jpg`: `/?view=rear&windowtest` at ~2, 5 and 12 s after board.
2. `breath.jpg`: `/?view=rear` caught mid-puff (freeze the time or retake until you catch one).
3. `run-window.jpg`: `/?run&from=40` about 8 s after board (once Claude wires the cue it will play there; if
   nothing happens yet, say so).

## Done when
- Strips read instantly as foil glittering away behind us; breath reads as breath, subtle.
- Budget met. `node tools/check.mjs NEON-015` PASS, `SELF-CHECK.md`, pushed, one line "Pushed neon/015-window-breath".

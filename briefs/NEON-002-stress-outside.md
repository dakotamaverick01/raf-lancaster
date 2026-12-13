# NEON-002 — Stress test, part 2: the bomb run outside, at full density

**Branch:** `neon/002-stress-outside` · Follow `AGENTS.md`. **Start only after NEON-001 is merged into `main`.**

## Goal
From the NEON-001 cockpit, the worst moment of the bomb run: a burning industrial target far below,
coloured target markers falling, a carpet of incendiaries, dozens of searchlights (one bomber coned
ahead of us), heavy flak bursting close, other Lancasters around us, and the final film grade on top.
All stand-ins, **at the counts and costs the finished scene will use, plus headroom**, so the phone test
tells us the truth. `?load=` scales the counts so we can find where the phone gives up.

## Why
See NEON-001 and `PLAN.md`. This is the part that broke Whiskey 7's budget (flak + beams + glow).

## Your task
Every system is its own file in `src/scene/`, registered in `src/main.js`, can be switched off by the bench
(`fires`, `smoke`, `searchlights`, `flak`, `markers`, `bombers`), and multiplies its counts by `ctx.load`.
No new live lights: drive NEON-001's `ctx.flash` (warm, cold, direction) from what's happening outside.
0. **Fix the `nose` seat first** (NEON-001 left it behind the bomb aimer, looking at his back): put the camera
   low in the blister beside his head, looking forward and down through the perspex, so the target fills most
   of the screen. He lies **flat on his stomach** on a cushion, not kneeling. See `reference/target-frames/nose.jpg`.
1. **Ground target** (`bomb-ground.js`; NEON-003 builds a video version alongside, so keep the ground in this
   one file with `create(ctx)` and nothing else depending on it): a dark town and factory area about 4 × 4 km, 5–6 km below.
   One ground shader (port the approach of Whiskey 7's `outside-land-shader.js`) with glowing burning blocks.
   **Fires:** ~400 flickering fire sprites, instanced (1–2 draw calls). **Smoke:** ~40 tall smoke columns lit
   orange from below, soft see-through, instanced. Two big blazes.
2. **Markers and incendiaries** (`bomb-markers.js`): 6 target-indicator cascades (red and green, falling
   sparks, then burning on the ground) and ~2,000 twinkling incendiary points, 1 draw call each.
3. **Searchlights and flak** (`bomb-sky.js`, plus a second file if needed): port Whiskey 7's `flak.js`,
   `flak-bursts.js`, `flak-beams.js`, `flak-tracers.js`. **24 searchlight cones** (Whiskey 7 had 6), one
   blue-white master beam with a cone of 4 holding a bomber ahead. Heavy flak at **3× Whiskey 7's peak
   burst rate**, some within ~150 m (the plane jolts, `ctx.flash` warm flashes), plus light-flak streams.
4. **Other bombers** (`bomb-bombers.js`): ~30 Lancaster-shaped stand-ins (~3k triangles each, instanced),
   faint exhaust glow; one is hit and goes down burning. Plus a photoflash burst under us every ~20 s.
5. **Low-resolution glow layer** (`src/core/post.js`, plus `src/core/glow.js` if needed): every big soft
   see-through effect (searchlight cones and haze, smoke, fire glow sprites) goes on one layer that is drawn
   into a **half-resolution** buffer and blended over the sharp scene in `post.js` (the standard game trick:
   soft things don't need full sharpness, and they're what fills the screen many times over). `?glow=full`
   draws them at full resolution instead, so the bench can compare. Small sharp things (tracer cores, sparks,
   bomber exhausts) stay full resolution.
6. **Bench:** fill in the six placeholder phases from NEON-001 so each really switches its system off, and add
   `glowfull` (the same scene with `?glow=full`).

**Pile-up rule (from Whiskey 7):** at any point on screen no more than 3 see-through layers overlap; big
soft shapes (smoke, searchlight haze) cover ≤ 25% of the screen at once. Fixed maximum counts for everything.

## Allowed files
- `src/main.js`
- `src/core/bench.js`
- `src/core/post.js`
- `src/core/glow.js`
- `src/scene/*`
- `assets/*`
- `review/NEON-002/*`

## Read first (don't change)
- `reference/target-frames/` (the pictures and `NOTES.md`): the mood to aim for, and what in them is wrong
- `AGENTS.md`, `PLAN.md`, NEON-001's files in `src/scene/`
- Whiskey 7: `src/scene/flak*.js`, `outside-land-shader.js`, `outside-formation*.js`, `src/core/post.js`

## Budget (phone)
Set on purpose, at final cost. Whole scene after this job at `?load=1`: ≤ 150 draw calls, ≤ 600k
triangles, still **3 live lights and 1 shadow map**, each `.js` under 15 KB. Per-frame JavaScript light:
no new objects or arrays created every frame.

## Look at it
Run `node tools/serve.mjs`, browser at 844×390. Save to `review/NEON-002/`:
1. `cockpit.jpg`: `http://localhost:8000/` (searchlights, flak, fires below through the canopy)
2. `nose.jpg`: `http://localhost:8000/?view=nose` (the target, markers and incendiaries below)
2b. `rear.jpg`: `http://localhost:8000/?view=rear` (the burning city behind and below, searchlights)
3. `load2.jpg`: `http://localhost:8000/?load=2` (heavier, readout visible)
4. `load05.jpg`: `http://localhost:8000/?load=0.5`
5. `bench.jpg`: `http://localhost:8000/?bench=short` after it finishes

## Done when
- `?glow=full` looks almost the same as the default but the readout or bench shows it costs more.
- The cockpit view reads as "a bomb run at night" even with stand-ins: cones, bursts, fires, markers, bombers.
- Readout at `?load=1` within the budget above; `?load=2` clearly heavier, `?load=0.5` clearly lighter.
- `?bench=short` lists all 12 phases, each with a number.
- `node tools/check.mjs NEON-002` prints PASS, `review/NEON-002/SELF-CHECK.md` saved, branch pushed,
  ≤ 5 lines of notes.

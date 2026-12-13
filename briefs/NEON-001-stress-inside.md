# NEON-001 — Stress test, part 1: the engine, the inside and the crew (stand-ins at final cost)

**Branch:** `neon/001-stress-inside` · Follow `AGENTS.md` (how a job runs, never-list, hard rules).

## Goal
A page that opens on the phone and shows the **forward part of a Lancaster at night** during the bomb run:
nose and bomb aimer's position, cockpit with canopy, flight engineer's panel, navigator and wireless
operator behind, with **seven animated crewmen**. Everything is a **stand-in**: rough shapes, borrowed
textures, borrowed men. It is ugly on purpose. What matters is that it **costs what the finished scene
will cost** (triangles, materials, texture sizes, lights, shadow, animation), so we can measure it.
Part 2 (NEON-002) adds the world outside. Then the owner measures both on his warm iPhone.

## Why
Whiskey 7 grew piece by piece and ended over budget in its heaviest moment. Here we build the heaviest
moment first, at full cost, and let the measurement set the budgets (`PLAN.md`, "The key lesson").

## Your task
1. **Engine.** Make the page run, reusing Whiskey 7 (clone `https://github.com/dakotamaverick01/whiskey-7`
   next to this repo if it isn't on the computer; read only, never push to it).
   - `index.html`, `src/style.css`, `src/main.js`: start from Whiskey 7's, trimmed to what this brief
     needs. Title "RAF Lancaster". Keep the import map (three r169 from the CDN), the start button, the
     on-screen readout, `?pr=`, autores and the frame loop. No `?story` yet.
   - `src/core/` already holds Whiskey 7's core files. Use them as they are, except `bench.js` (part 3).
   - **Four fixed camera seats**, picked with `?view=` (the finished piece cuts between these):
     `cockpit` (default: behind the pilot at the flight engineer's shoulder, looking forward and down into the
     nose), `nose` (bomb aimer's blister, looking down and forward), `aft` (by the navigator's table looking
     forward at the crew), `rear` (rear gunner's turret at the tail, looking back and down). For `rear`,
     add a rough tail turret and a simple stand-in rear fuselage and tail (≤ 15k triangles). Look around by
     dragging, as in Whiskey 7; no walking. Only the inside parts visible from the chosen seat are drawn.
2. **Inside stand-in** (`src/scene/lanc-inside.js`, split into a second file if it passes 15 KB):
   - Rough Lancaster forward fuselage, real-ish size (fuselage about 1.9 m wide inside, nose blister,
     cockpit canopy glass, main spar step, seats, instrument panel, nav table, curtains). Built from simple
     shapes, **but sized to final cost: about 80k triangles in the inside**, add subdivisions where needed.
     (At night the inside is mostly dark silhouettes; the outside is the star, so it gets the bigger share.)
   - **Materials at final cost:** 3 physical materials with colour, normal and roughness maps at 2K
     (copy Whiskey 7's CC0 textures from its `assets/textures/` with their credit lines), plus one
     see-through canopy/blister material.
   - **Lights, the hard limit for the whole scene: 3 live lights, 1 shadow map (1024²)**:
     moonlight (casts the shadow), instrument glow, one dim red/amber cockpit lamp. Shadow redraws every
     2nd frame, as in Whiskey 7. (Whiskey 7's biggest cost was 11 live lights on every pixel.)
   - **Flashes are not lights.** Fires, flak and searchlights light the inside through one shared value,
     `ctx.flash` = `{ warm: Color, warmStrength, cold: Color, coldStrength, dir: Vector3 }`, that every
     inside and crew material adds in its shader (`onBeforeCompile`, a simple facing-the-direction term).
     Part 2 drives it; for now give it a slow test flicker so we can see it works.
   - The plane gently rolls and shakes (port Whiskey 7's `motion.js`/`shake.js` behaviour, simplified).
3. **Crew stand-ins** (`src/scene/lanc-crew.js`, plus a second file if needed):
   - Seven men in their places: pilot, flight engineer, bomb aimer (lying prone in the nose), navigator,
     wireless operator, mid-upper gunner, rear gunner. The two gunners are out of sight but **must still
     animate** (they still cost time).
   - Use Whiskey 7's skinned men (`assets/men/rig/`, `assets/men/meshy/`, clips in `assets/men/anims/`)
     and its code layer (`crew-layer.js`: breathing, sway, flinch). Copy what you need into this repo
     with credit lines. US paratrooper kit is fine for a stand-in.
   - Every man plays an idle clip on his own rhythm plus the code layer, near men at full detail.
4. **Bench.** Adapt `src/core/bench.js` (and `src/core/ridetest.js` only if needed) so `?bench` soaks
   3 minutes, then switches each system off in turn: `inside-lights`, `shadow`, `textures`, `crew`,
   `post` (film look), and the part-2 systems as placeholders (`fires`, `smoke`, `searchlights`, `flak`,
   `markers`, `bombers`), which do nothing until NEON-002. Run the bench from `?view=cockpit` by default and
   accept `&view=` so the owner can bench each seat. Result: one line with a **Copy** button (drop the
   Whiskey 7 review-page Save link). Keep its "between two 'all' readings" method. The bench runs **unlocked** (no 30 cap) so it reports real
   milliseconds; the result line ends with the total against the bomb-run budget, e.g. `all 21.4 ms / 26`.
5. **Load dial.** `?load=0.5|1|1.5|2` stored as `ctx.load` (default 1). Part 2 multiplies its counts by it;
   you only need to create it and show it in the readout.

## Allowed files
- `index.html`
- `src/main.js`
- `src/style.css`
- `src/core/bench.js`
- `src/core/ridetest.js`
- `src/scene/*`
- `assets/*`
- `review/NEON-001/*`

## Read first (don't change)
- `AGENTS.md`, `PLAN.md` ("Budgets" and "Hard rules")
- Whiskey 7: `src/main.js`, `src/core/bench.js`, `src/scene/crew.js`, `crew-layer.js`, `motion.js`,
  `shake.js`, `lighting.js`, `assets/CREDITS.md`

## Budget (phone)
This job **sets** cost on purpose, it doesn't save it. Inside + crew together: about 120–180k triangles,
≤ 60 draw calls, **≤ 3 live lights in the whole scene, 1 shadow map**, each `.js` under 15 KB, each asset ≤ 2 MB.

## Look at it
Run `node tools/serve.mjs`, browser at 844×390. Save to `review/NEON-001/`:
1. `cockpit.jpg`: `http://localhost:8000/` (pilot and engineer in view, nose below, readout visible)
2. `nose.jpg`: `http://localhost:8000/?view=nose` (bomb aimer, blister)
3. `aft.jpg`: `http://localhost:8000/?view=aft` (crew from behind)
4. `rear.jpg`: `http://localhost:8000/?view=rear` (rear turret, looking back)
5. `load2.jpg`: `http://localhost:8000/?load=2` (readout shows load 2)
6. `bench.jpg`: `http://localhost:8000/?bench=short` after it finishes (the result line)

## Done when
- All four views open with no errors in the console, and show the inside and crew stand-ins moving.
- Readout: triangles and draw calls in the budget above; you count exactly ≤ 3 live lights (say how); `ctx.flash` visibly lights the crew and panel.
- `?bench=short` finishes and shows the result line with Copy.
- `node tools/check.mjs NEON-001` prints PASS, `review/NEON-001/SELF-CHECK.md` saved, branch pushed,
  ≤ 5 lines of notes (see AGENTS.md).

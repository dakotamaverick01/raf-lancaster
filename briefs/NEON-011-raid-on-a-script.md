# NEON-011 — The raid on a script: the town approaches, and the sky takes cues

**Branch:** `neon/011-raid-script` · Follow `AGENTS.md`. Runs alongside NEON-012 and NEON-013: no shared files except one wiring line each in `src/main.js` (Claude merges those).
Two pushes in the same chat: **push 1** = parts 1–2, **push 2** = part 3 after Claude's OK. Push and stop: no
walkthrough, no summary.

## Goal
Today the raid is one endless loop: town under us, everything at full blast, a photoflash every 20 s. Stage 4
turns it into a 3 min 45 s story (`reference/script/SHOT-LIST.md`). Claude's new director (`src/scene/director.js`,
being built in parallel) will **drive** the raid through one small control panel, `ctx.raid`. Your job: build that
panel so the town can be far ahead on the horizon, pass under us and fall away behind, the raid can be dim or
raging, and the big moments (markers going down, the coning, a close burst, the photoflash) happen **on cue**.

## The control panel (exact shape; the director calls only this)
```js
ctx.raid = {
  scripted: false,       // director sets true: built-in timers stop (20 s photoflash, any auto coning)
  setTravel(metres),     // distance from the aiming point (Works centre) along our track. +12000 = town 12 km
                         // AHEAD, 0 = right under us, -4000 = 4 km BEHIND. Moves ground, fires, smoke, markers,
                         // incendiaries, searchlights, flak and tracers together. Other bombers stay with us.
  setTurn(radians),      // swing the whole town round us (we bank away after the photo): + = town moves to our right
  setLevel(0..1),        // how hot the raid is. 1 = today. 0.15 = run-in: a few lazy beams, rare far flak, no tracers.
  markers(colour),       // 'red' | 'green': one new cascade bursts at ~1,200 m above the aiming point and drips down
  cone(),                // start the coning (see part 2), ~25 s long, then it's done
  closeBurst(side),      // 'left' | 'right' | 'below': one heavy burst ~60 m away (uses the existing onCloseBurst path:
                         // flash, jolt, rattle). The director calls it on beat 7.
  photoflash(),          // one big cold-white flash from below (today's photoSpike), on cue
};
```
With **no director** (today's URLs, `?bench`, every hub test) nothing changes: travel 0, level 1, today's timers.
That keeps every bench number comparable. Put the panel in a new file `src/scene/bomb-raid.js` that owns one
`THREE.Group` (`ctx.raidRoot`, added to `ctx.scene`); `setTravel` and `setTurn` move/rotate only that group around
the aircraft (the world origin). Wire it in `main.js` **before** the other bomb modules so they can parent into it.

## Your task
**Push 1**
1. **One moving town.** Ground, fires, smoke (`bomb-ground.js`), markers + incendiaries (`bomb-markers.js`),
   searchlights, flak, tracers (`bomb-sky.js`, `bomb-beams.js`, `bomb-bursts.js`, `bomb-tracers.js`) parent into
   `ctx.raidRoot` instead of `ctx.scene`. When scripted, the ground's slow texture drift (`SCROLL_SPEED`) stops:
   travel replaces it. Flak bursts and tracers should still mostly happen **around our height and near us**
   (they're aimed at the bomber stream), so keep their spawn area tied to the aircraft, scaled by level and by
   how close the town is (no heavy flak when the town is 10 km off).
2. **Town on the horizon.** Camera far plane is 4,000 m and the ground is 3.8 km square. From 12 km out the
   town must read as **an orange smudge low on the horizon with a few beams standing up**, then grow. Build a
   cheap far stand-in (one or two glow cards on the half-res `GLOW_LAYER`, see `src/core/glow.js`) that fades out
   as the real ground comes inside the far plane (~4 km). No pop: cross-fade over ~1 km. Same when it falls
   away behind (rear view, `?view=rear`).

**Push 2** (after Claude's OK of push 1)
3. **Cues.** `setLevel`, `markers`, `cone`, `closeBurst`, `photoflash`. The coning (`bomb-bombers.js` already has
   a coned bomber and a doomed bomber; `bomb-beams.js` has the master beam + 4): from quiet, the blue-white
   master beam swings across the sky and **locks** onto a Lancaster ahead-left (~3 s), four more snap on (~2 s),
   flak converges round him, he twists and dives, a burst and a flicker of fire (~14 s in), he goes down burning;
   two small white parachutes drift down. Beams then let go and wander off. Without `cone()` he isn't coned.

## Allowed files
- `src/scene/bomb-raid.js` (new)
- `src/scene/bomb-ground.js`, `src/scene/bomb-markers.js`, `src/scene/bomb-sky.js`, `src/scene/bomb-beams.js`
- `src/scene/bomb-bursts.js`, `src/scene/bomb-tracers.js`, `src/scene/bomb-bombers.js`, `src/scene/bomb-bomber-geo.js`
- `src/main.js` (only: import + wire `bomb-raid.js`, and the `?raidtest` line below)
- `review/NEON-011/*`

## Read first (don't change)
- `reference/script/SHOT-LIST.md` beats 2, 4, 5, 7, 9, 10 (what each moment looks like)
- `src/scene/flash.js` (`ctx.flash`: how flak/fires/searchlights light the inside), `src/core/glow.js` (half-res layer)
- `PLAN.md` Budgets and hard rules (≤ 3 lights, half-res for big soft see-through things, ≤ 150 draws)

## Test switch for your screenshots
`?raidtest=<travel>,<level>` sets `scripted`, travel and level once at load (e.g. `?raidtest=12000,0.15`).
`?raidtest=0,1,cone` also fires `cone()` 2 s after "board"; `...,markers` fires red then green 3 s apart.

## Budget (phone)
Today, full blast: bomb-run line items in PLAN.md (ground 2.5, searchlights 2.0, flak 1.5, markers 1.0, bombers
1.5 ms). **At level 1 and travel 0 the cost must not rise** (same draws ±2, same triangles ±5k). Far stand-in:
+2 draws max, half-res. Coning adds no new draws except the parachutes (+1). Each `.js` < 15 KB (split into
`bomb-raid-*.js` new files if needed; list them in SELF-CHECK).

## Look at it
`node tools/serve.mjs`, browser 844×390. Save to `review/NEON-011/`:
1. `far.jpg`: `/?raidtest=12000,0.15` (smudge on the horizon, a few beams, cockpit view)
2. `mid.jpg`: `/?raidtest=5000,0.6` (town filling the lower windscreen)
3. `over.jpg`: `/?view=nose&raidtest=0,1` (must look like today's nose view)
4. `behind.jpg`: `/?view=rear&raidtest=-3000,0.8` (town burning behind and below)
5. Push 2: `cone-1.jpg`, `cone-2.jpg`, `cone-3.jpg` at ~3, 8 and 16 s after board with `/?raidtest=4000,0.8,cone`
6. Push 2: `markers.jpg` `/?raidtest=3000,0.8,markers`

## Done when
- The four distance shots read as one town approaching and falling behind, no pop; today's URLs unchanged.
- Cues work on the test switch; the coned bomber is unmistakable and goes down.
- Budget met (readout numbers in SELF-CHECK). `node tools/check.mjs NEON-011` PASS, `SELF-CHECK.md`, pushed,
  one line "Pushed neon/011-raid-script".

# NEON-012 — Sound effects for the bomb run (code-made)

**Branch:** `neon/012-sound-fx` · Follow `AGENTS.md`. Runs alongside NEON-011 and NEON-013: no shared files except one wiring line each in `src/main.js` (Claude merges those).
Push and stop: no walkthrough, no summary.

## Goal
The bomb run's key moments get their own sounds, made in code like the engines (`src/scene/sound-bed.js`), no
audio files. Claude's director (being built in parallel) plays them on cue through one call:
`ctx.sound.fx.play(name, { gain, pan })`. Each must sound right **on an iPhone speaker** (energy above ~120 Hz;
a sub-bass boom alone is silent on a phone).

| name | when | what |
| --- | --- | --- |
| `doorsOpen` | beat 6 | hydraulic whine + clunk, then the slipstream **roar** rises and **stays up** (a new loop) |
| `doorsClose` | beat 9 | whine + clunk, the roar fades out over ~2 s |
| `release` | beat 8 "Bombs gone!" | a heavy mechanical clunk-clunk under the floor, then a long airframe creak/groan as the aircraft leaps up |
| `rattle` | beat 7 close burst | shrapnel on the skin: like gravel thrown on a tin roof, ~0.8 s, scattered, panned to the burst side |
| `photo` | beat 9 | a small camera shutter-whirr (the F24 camera), quiet, under the engines |
| `sight` | beats 6–8 | a faint electrical hum of the bombsight, loop on/off: `fx.loop('sight', true/false)` |
| `wind` | rear turret | air roaring through the cut-out panel; `fx.loop('wind', true/false)` (director turns it on in the rear view) |

## Your task
1. New module `src/scene/sound-fx.js` (module contract, `create(ctx)`): builds the sounds on the **same**
   `AudioContext` and output as the engines: `ctx.sound.context` and `ctx.sound.output` (both appear after
   the first tap; build lazily). Don't change `sound-bed.js`. The wind loop should **add** to the rear seat's
   existing wind, not replace it. Adds `ctx.sound.fx`
   `{ play(name, opts), loop(name, on) }`. Each `play` call ducks the engines a little where it helps
   (`ctx.sound.duck`).
2. Wire it in `src/main.js` right after `sound-radio` (inside the `!q.has('nosound')` block).
3. `?fxtest` shows a small row of buttons at the bottom-left of the scene, one per sound (loops toggle).
   Without `?fxtest` there are no buttons. Keep it in `sound-fx.js`.

## Allowed files
- `src/scene/sound-fx.js` (new; split into `sound-fx-*.js` if near 15 KB)
- `src/main.js` (only the import + one wiring line)
- `review/NEON-012/*`

## Read first (don't change)
- `src/scene/sound-bed.js`, `src/scene/sound-flak.js` (how the engines and flak are built; iOS fixes)
- `reference/script/SHOT-LIST.md` beats 6–10, `reference/bomb-run-facts.md`

## Budget (phone)
≤ 0.3 ms per frame, ≤ 25 extra audio nodes while idle, ≤ 8 overlapping one-shots, 0 MB of files, no HRTF,
no per-frame allocations, parameter updates ≤ 10 per second.

## Look at it
No audio headless: mark the sound itself `?`. Save `review/NEON-012/levels.md`: for each sound, peak level and
its top three frequency peaks (AnalyserNode), node count at rest and with doors open + wind + sight on, and a
screenshot `fxtest.jpg` of `/?fxtest`.

## Done when
- All seven sounds exist, play on their buttons, and the loops start and stop cleanly with no clicks.
- Budget met. `node tools/check.mjs NEON-012` PASS, `SELF-CHECK.md`, pushed, one line "Pushed neon/012-sound-fx".

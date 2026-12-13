# NEON-007 — Four Merlins: the engine sound bed (code-made, from Whiskey 7)

**Branch:** `neon/007-engine-sound` · Follow `AGENTS.md`. Runs alongside NEON-005 and NEON-006: no shared files.

## Goal
Press "board" and you are inside a Lancaster: the deep, throbbing drone of **four Rolls-Royce Merlin V12s**,
with the slow "wow-wow" beat of engines a few rpm apart, airframe rattle and the hiss of the slipstream. It
changes with where you sit: loudest and most mechanical in the cockpit, thinner and windier in the rear
turret (wind through the open cut-out), muffled with a closer engine rumble in the nose. Flak bursts already
in the scene (`bomb-bursts.js`) get a crack-and-boom and a rattle, as in Whiskey 7.

## Why
Sound is half the experience and the owner judges looks with sound on from now on (PLAN.md Decisions).
Whiskey 7 already has a proven code-made sound bed (no audio files to download): reuse it, retuned.

## Your task
1. Copy Whiskey 7's `src/scene/sound-bed.js` and its flak sound (`sound.js` in whiskey-7; read it at
   `github.com/dakotamaverick01/whiskey-7`, or `../whiskey-7` if it's next to this repo) into
   `src/scene/sound-bed.js` and `src/scene/sound-flak.js` here. Keep its iPhone fixes: silent `<audio>`
   keep-alive, `navigator.audioSession.type = 'playback'`, resume on tap/visibility, plays on the silent switch.
2. Retune for Merlins: 4 engines, 12-cylinder 4-stroke at about 2,650 rpm cruise (firing rate ≈ 265 Hz;
   energy in 80–400 Hz so the phone speaker carries it), the four engines 0.5–2 % apart so they beat slowly,
   inner engines louder and panned near centre, outer wider. Exhaust crackle as filtered noise bursts.
3. Seat mix by `ctx.view` (`cockpit`, `nose`, `aft`, `rear`) as in the Goal. Expose `ctx.sound` with
   `setView(name)` and `duck(db, secs)` (for the intercom voices later) and list it in AGENTS.md's module
   contract line (Claude does the AGENTS edit; just say so in notes).
4. Wire both modules in `src/main.js`. Add `&nosound` to switch all sound off (for the speed test A/B).

## Allowed files
- `src/scene/sound-bed.js`, `src/scene/sound-flak.js` (new)
- `src/main.js`
- `review/NEON-007/*`

## Read first (don't change)
- Whiskey 7: `src/scene/sound-bed.js`, `src/scene/sound.js`, its PLAN.md lines on NEON-056/058 (what worked on iOS)
- `src/scene/bomb-bursts.js` (where flak bursts happen; read its events, don't change it)
- `reference/lancaster-dossier.md`, `reference/bomb-run-facts.md` (the BBC 'F for Freddy' recording note)

## Budget (phone)
Sound line: from the "Spare" in PLAN.md's table, **≤ 0.5 ms** per frame. ≤ 40 running audio nodes, ≤ 12
overlapping one-shot sounds, 0 MB of audio files, no 3D (HRTF) panning, zero per-frame allocations,
parameter updates ≤ 10 per second. Each `.js` < 15 KB.

## Look at it
No audio headless: be honest and mark the sound itself `?`. Save `review/NEON-007/levels.md`: per seat, the
measured output level and the top three frequency peaks (use an `AnalyserNode` in the browser), node counts at
rest and at the busiest flak moment, and the readout line with and without `&nosound`.

## Done when
- Four beating Merlins, seat-dependent mix, flak sounds; `&nosound` works; iOS fixes kept.
- Budget met (node counts, no files).
- `node tools/check.mjs NEON-007` PASS, `SELF-CHECK.md` saved, pushed, ≤ 5 lines.

# NEON-011b — Raid: fix the horizon and the town's edges, then push 2 (cues)

**Branch:** `neon/011-raid-script` (same branch, same chat) · Follow `AGENTS.md` and `NEON-011`. Pull `main` first
(the director, `src/scene/director.js` + `src/scene/run-script.js`, is now on main; it already calls `ctx.raid`).
Push and stop: no walkthrough, no summary.

Claude's review of push 1: the moving town and the panel are right, budgets fine. Three look problems, then push 2.

1. **The dome (`mid.jpg`).** At 5 km the far stand-in reads as a dark round **hill/planet** with a hard rim. The town
   is flat ground: from the air it is a **wide, low, flat band of orange glow hugging the horizon**, much wider than
   tall (about 8:1), soft on every edge, brightest along its bottom, fading up into lit smoke. No dark disc behind it,
   nothing that silhouettes against the sky.
2. **The far smudge (`far.jpg`) is too faint.** At 12 km it should be clearly seen at a glance on a phone: a thin
   dull-orange line on the horizon with a soft glow above it, plus the few beams. About twice as bright and twice
   as wide as now; still small.
3. **The square town (`behind.jpg`).** At 3 km behind, the ground shows as a bright **rectangle with hard edges**.
   Fade the ground, fires and incendiaries to black over the outer ~600 m of the 3.8 km square (radial or edge
   fade in the ground shader and the fire placement), so the town is a soft-edged blaze in a black land.
4. **Push 2** = part 3 of `NEON-011` (cues: `markers`, `cone` + parachutes, `closeBurst`, check `photoflash`).
   The director's cue times are in `src/scene/run-script.js` (`CUES`): cone at 1:28 with the camera turned a
   little left (`SHOTS` beat 5), so put the coned bomber **ahead and 15–25° left**, a little above the horizon.

## Allowed files
Same as `NEON-011` (`src/scene/bomb-*.js`, `src/main.js` wiring only), plus `review/NEON-011/*`.
Don't change `director.js` or `run-script.js`; if a cue time is wrong for your effect, say so in SELF-CHECK.

## Look at it
Re-shoot `far.jpg`, `mid.jpg`, `behind.jpg` (same URLs) and the push 2 shots from `NEON-011`. Also
`run-cone.jpg`: `/?run&from=96` about 4 s after board (the director plays the cone; that's what the owner sees).

## Done when
As `NEON-011`, plus: no dome, a readable smudge at 12 km, no hard town edges. `node tools/check.mjs NEON-011`
PASS, `SELF-CHECK.md` updated, pushed, one line "Pushed neon/011-raid-script".

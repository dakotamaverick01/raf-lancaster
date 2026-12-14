# NEON-013c — Bombs away: build it in (push 2)

**Branch:** `neon/013-bombs-away` (same branch, same chat) · Follow `AGENTS.md` and `NEON-013`. Pull `main` first
(the director and the moving town are on main). Push and stop: no walkthrough, no summary.

The owner OK'd the 013b mock-up (dark bomb, orange fire rim). Do **part 3–4 of `NEON-013`** (push 2), with these:

1. Keep the 013b look: dark green, near-black silhouettes with a thin orange underside rim from `ctx.flash`
   warm light and a white glint on cold flashes. No glow of their own.
2. The director already calls `ctx.drop.release()` at 2:35 (`CUES` in `src/scene/run-script.js`, "drop.release")
   with the nose camera tilted down. At release the aiming point is ~1.5 km ahead and 950 m below
   (`ctx.raid` travel): our bombs keep our forward speed (~72 m/s) so they stay **under and just ahead of the
   panel**, falling away; they should still be in view ~4 s later, small, against the fires.
3. Hide them (and stop updating) once below ~600 m under us or after 8 s.

## Allowed files
As `NEON-013`: `src/scene/bomb-drop.js` (new), `src/main.js` (one import + one wiring line), `assets/models/bombs.glb`,
`tools/blender/bombs.py`, `assets/CREDITS.md`, `review/NEON-013/*`.

## Look at it
`drop-1.jpg`, `drop-2.jpg`, `drop-3.jpg`: `/?run&from=153`, about 3, 4.5 and 7 s after board (release at 155.3).

## Done when
As `NEON-013` push 2. `node tools/check.mjs NEON-013` PASS, `SELF-CHECK.md`, pushed, one line "Pushed neon/013-bombs-away".

# NEON-013b — Bombs away: redo the mock-up (looking down, dark against the fire)

**Branch:** `neon/013-bombs-away` (same branch, same chat) · Follow `AGENTS.md` and `NEON-013`.
Push and stop: no walkthrough, no summary. Still **push 1 only** (stills), then wait.

Claude's review: the models are fine (≤ 200 KB, low poly, good). The stills don't read as bombs falling: a small
yellow pill floats beside the sight, level with the horizon, like a light in the sky.

1. **Look down, as the director does.** At "Bombs gone" the camera tilts down to about **24° below** the nose view
   (`VIEWS.nose` pitch −0.20 plus `SHOTS` beat 8's −0.22 in `src/scene/run-script.js`). Re-take `nose-now.jpg` that
   way: `/?run&from=157` (it's on main), screenshot ~2 s after board.
2. **Where they are.** Bombs leave the bay behind and below the camera, so they enter at the **bottom edge of the
   frame** and fall **away and down** into the burning town, shrinking. They never rise above the horizon.
3. **How they look.** Dark green, near-black **silhouettes against the bright burning ground**, with only a thin
   orange rim of firelight on their undersides and a brief white glint if a searchlight crosses. No yellow glow.
   The cookie fills about 1/6 of the frame height at 15 m.
4. Same two stills: `mock-1.jpg` (cookie just gone, low in frame, large), `mock-2.jpg` (~2 s later: cookie small and
   deep below, ten containers strung out above it in a falling line).

## Allowed files
Same as `NEON-013`.

## Done when
Two stills that read instantly as "our bombs dropping away into the fires". Pushed, one line "Pushed neon/013-bombs-away".

# NEON-003 — Stress test, part 3: the burning city as a pre-rendered video (A/B against live 3D)

**Branch:** `neon/003-video-ground` · Follow `AGENTS.md` (Blender route included). **Start after NEON-001 is
merged.** Can run at the same time as NEON-002: the files don't overlap; Claude wires it into `main.js`.

## Goal
`?ground=video` swaps the live 3D burning city for a **looping video of it, rendered in Blender** and played on
a big flat ground plane 5–6 km below. From that height the ground barely shifts as we move, so a flat video
should look right, and the phone's video chip plays it almost for free. The point is a fair A/B: does it look
better, and how many milliseconds does it save, compared with NEON-002's live ground?

## Why
The ground is where the bomb run's look lives (fires, smoke, glow) and where the live version costs most.
Blender can render fire and smoke at film quality that the phone could never draw live.

## Your task
1. **Blender scene, built by script** (`tools/blender/city_video.py`, headless, re-runnable): a fictional
   industrial town about 4 × 4 km seen straight down at night: factory blocks, rail yard, river, streets.
   About 25 blocks burning with flickering orange fire, smoke drifting with the wind and lit from below,
   red and green target-marker fires on the ground, a scattering of white incendiary sparkles. Moody and
   dark, not bright. Original work only: no real town.
2. **Render a seamless loop:** straight-down (top) view, **1536 × 1536, 20 s at 24 fps, seamless loop**
   (fire and sparkle cycles that repeat cleanly). Eevee is fine if Cycles is too slow. Encode to **H.264 MP4,
   ≤ 8 MB**, plus a **single-frame JPG** of the same view (for Safari's first frame) into `assets/video/`.
   If the loop can't be seamless, use a 1-s crossfade at the loop point.
3. **Module** `src/scene/bomb-ground-video.js` (`create(ctx)` per the contract): a `<video>` element (muted,
   `playsinline`, loop), started on the start-button tap, as a `THREE.VideoTexture` on one large plane at the
   same place and size as NEON-002's ground. It also sets `ctx.flash` warm strength from the video's average
   brightness if that's cheap (sample a tiny copy a few times a second), otherwise a steady warm glow.
   Expose `ctx.groundMode = 'video'`. Don't register it in `main.js`; say in your notes how it should be
   switched on and Claude will wire it.

## Allowed files
- `tools/blender/*`
- `assets/video/*`
- `assets/CREDITS.md`
- `src/scene/bomb-ground-video.js`
- `review/NEON-003/*`

## Read first (don't change)
- `reference/target-frames/` (the pictures and `NOTES.md`): the mood to aim for, and what in them is wrong
- `AGENTS.md` (Blender route), `PLAN.md` (budgets), NEON-002's brief for where the ground sits
- Whiskey 7's `tools/blender/` scripts for how a headless Blender script is laid out

## Budget (phone)
1 draw call, 1 texture (the video), no live lights. Video ≤ 8 MB, JPG ≤ 300 KB. `.js` under 15 KB.

## Look at it
Save to `review/NEON-003/`:
1. `blender-frame.jpg`: one rendered frame at full size.
2. `loop-seam.jpg`: the last and first frames side by side (they should match).
3. `video-test.jpg`: the module running in the browser. Test it with a temporary local copy of `main.js`
   that imports your module, then **don't commit that change**.

## Done when
- The video reads as a burning industrial town at night from straight above, and loops without a visible jump.
- It plays in the browser on a plane, starting on the tap, with no console errors.
- `node tools/check.mjs NEON-003` prints PASS, `review/NEON-003/SELF-CHECK.md` saved, branch pushed,
  ≤ 5 lines of notes, including the Blender render time.

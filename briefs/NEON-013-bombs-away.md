# NEON-013 — Bombs away: the cookie and the incendiaries falling below the nose

**Branch:** `neon/013-bombs-away` · Follow `AGENTS.md`. Runs alongside NEON-011 and NEON-012: no shared files except one wiring line each in `src/main.js` (Claude merges those).
Two pushes in the same chat: **push 1 = mock-up stills only** (Blender), **push 2** = in the scene after
Claude's and the owner's OK. Push and stop: no walkthrough, no summary.

## Goal
Beat 8 (`reference/script/SHOT-LIST.md`): through the bomb aimer's flat panel we see the **4,000 lb "cookie"**
(a fat, plain drum, not streamlined, no fins worth mentioning) drop away beneath us, followed by a stream of
**incendiary containers**. They fall below and slowly lag behind, tumbling a little, lit orange from the fires
below and flashing white in searchlights, and shrink into the burning town. Small, quick, believable: 4–6 seconds.

## Your task
**Push 1: mock-up**
1. A Blender script `tools/blender/bombs.py` (run headless, as the other `tools/blender/*.py`) that builds:
   the cookie (~2.4 m long, 0.8 m wide, dull dark green, stencil band, very low poly: ≤ 600 triangles) and a
   small incendiary container (SBC, ~1.5 m box with end caps, ≤ 200 triangles). One `.glb` with both,
   Draco, ≤ 200 KB, `assets/models/bombs.glb`, one baked texture ≤ 512².
2. Two mock-up stills from the nose camera position (`VIEWS.nose` in `src/scene/lanc-inside.js`) composited
   over `review/NEON-013/nose-now.jpg` (a screenshot of `/?view=nose` you take first): `mock-1.jpg` the cookie
   ~15 m below, just dropped; `mock-2.jpg` ~2 s later, the cookie ~80 m below and behind, ten containers
   strung out after it. Push and stop.

**Push 2: in the scene** (after OK)
3. `src/scene/bomb-drop.js`: loads `bombs.glb`; exposes `ctx.drop = { release() }`. `release()` drops the
   cookie, then 10 containers 0.12 s apart, from the bomb bay (plane coords ≈ x 0, y −0.9, z −1.0 to +2.0),
   with simple physics: our forward speed kept (so they fall **beneath** us and lag only slowly), gravity,
   a little tumble. Lit by `ctx.flash` (use `attachFlashShader` from `flash.js`); visible to camera only
   while in front of the nose view. Hidden (and not updated) when idle. `?droptest` calls `release()`
   every 8 s.
4. Wire it in `src/main.js` after `bomb-bombers`.

## Allowed files
- `tools/blender/bombs.py` (new), `assets/models/bombs.glb` (new) + a line in `assets/CREDITS.md` (own work)
- `src/scene/bomb-drop.js` (new), `src/main.js` (only the import + one wiring line)
- `review/NEON-013/*`

## Read first (don't change)
- `src/scene/lanc-nose.js`, `src/scene/lanc-inside.js` (`VIEWS.nose`, how the nose sees down),
  `src/scene/flash.js`, `tools/blender/` (how the other models are built), `reference/lancaster-dossier.md`

## Budget (phone)
+2 draw calls max while falling, 0 when idle; ≤ 3k triangles total; no lights; ≤ 0.2 ms. Each `.js` < 15 KB.

## Look at it
`node tools/serve.mjs`, 844×390. Push 2 screenshots to `review/NEON-013/`: `drop-1.jpg`, `drop-2.jpg`,
`drop-3.jpg` at 0.5, 2 and 4 s after a release with `/?view=nose&droptest`.

## Done when
- Push 1: `bombs.glb` + two mock-up stills that read as "bombs falling away beneath us".
- Push 2: the drop works in the nose view and is invisible from the cockpit; budget met.
- `node tools/check.mjs NEON-013` PASS, `SELF-CHECK.md`, pushed, one line "Pushed neon/013-bombs-away".

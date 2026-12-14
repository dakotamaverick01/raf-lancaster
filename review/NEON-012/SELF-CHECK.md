# NEON-012 Self-Check

## Done when

- ✓ All seven sounds exist (`doorsOpen`, `doorsClose`, `release`, `rattle`, `photo`, `sight`, `wind`), built lazily on `ctx.sound.context` / `ctx.sound.output`, exposed via `ctx.sound.fx` `{ play(name, opts), loop(name, on) }`, with `?fxtest` buttons at bottom-left (`fxtest.jpg`, `levels.md`).
- ✓ Without `?fxtest`, no test buttons are added (`barOnDefault: false`); `#report` ("Copy results") is uncovered (`fxtest.jpg`).
- ✓ Loops (`doors` roar, `sight`, `wind`) start and stop cleanly with linear ramps and no clicks (`levels.md`).
- ? Subjective audio quality on a real iPhone speaker (headless browser has no audible playback; all spectral peaks verified > 160 Hz in `levels.md` for phone speaker clarity).
- ✓ Budget met (table below).
- ✓ `node tools/check.mjs NEON-012` prints **PASS**.

## Budget check

| Metric | Measured | Budget | Status |
| --- | --- | --- | --- |
| Extra idle audio nodes (`sound-fx`) | 11 (11 sustained with doors+wind+sight on) | <= 25 | ✓ |
| Overlapping one-shots cap | 8 (verified with 12 rapid triggers) | <= 8 | ✓ |
| Audio files size | 0 MB (100% code-made) | 0 MB | ✓ |
| Spatializer | `StereoPannerNode` (no HRTF) | no HRTF | ✓ |
| Per-frame allocations & update rate | 0 allocs in `update()`, throttled to 10 Hz (`0.1 s`), < 0.05 ms/frame | <= 0.3 ms/frame, <= 10 Hz, 0 allocs | ✓ |
| Scene draws / tris (`/?fxtest`, cockpit) | 63 draws, 551k tris (0 added by `sound-fx`) | unchanged | ✓ |
| JS file size (`src/scene/sound-fx.js`) | 14.95 KB (15,308 bytes) | <= 15 KB | ✓ |
| Screenshot (`review/NEON-012/fxtest.jpg`) | 81.4 KB (844×390 JPG) | <= 300 KB | ✓ |

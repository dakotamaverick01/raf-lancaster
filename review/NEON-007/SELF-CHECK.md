# NEON-007 Self-Check

## Done when

- **Four beating Merlins, seat-dependent mix, flak sounds; `&nosound` works; iOS fixes kept:**
  - `✓` **4 Merlins & frequency band (80–400 Hz):** 4 quarter-order oscillators (65.75 / 66.25 / 66.60 / 67.05 Hz → 263.0–268.2 Hz V12 firing, 0.5–2 % apart with slow wander, inner louder & ±0.22 pan, outer ±0.68 pan) + filtered exhaust crackle bursts. Measured top peaks at 269.2 / 129.2 / 333.8 Hz (`review/NEON-007/levels.md`).
  - `✓` **Seat-dependent mix & `ctx.sound` API:** distinct `cockpit`, `nose`, `aft`, `rear` mixes verified via `AnalyserNode` (`review/NEON-007/levels.md`); `ctx.sound.setView(name)` and `ctx.sound.duck(db, secs)` verified (duck drops cockpit −19.6 → −22.5 dBFS).
  - `✓` **Flak sounds:** `src/scene/sound-flak.js` listens to `bomb-bursts`/`bomb-sky` close bursts via `ctx.motion.bumpId` + `ctx.flash.dir` (stereo pan, distance delay/lowpass, crack+boom, persistent fuselage rattle, close shrapnel ticks, close −3 dB duck) and exposes `ctx.sound.thump()`.
  - `✓` **`&nosound` works:** skips both sound modules in `src/main.js` — 0 audio nodes, no `ctx.sound`, no `"Sound on"` button (`review/NEON-007/cockpit-nosound.jpg`).
  - `✓` **iOS fixes kept:** silent 8 kHz WAV `<audio playsinline loop>` keep-alive, `navigator.audioSession.type = 'playback'`, tap/visibility/`pageshow`/`statechange` resume, click-free fade-in on `#go` tap.
  - `?` **Subjective sound quality & iPhone silent-switch playback:** cannot hear audio headless or test on real iOS hardware; owner to judge on iPhone.
- **Budget met (node counts, no files):**
  - `✓` Running audio nodes: **30 at rest**, **38 peak** at busiest flak moment (budget **≤ 40**).
  - `✓` Overlapping one-shot sounds: **2 peak** (budget **≤ 12**).
  - `✓` Audio files: **0 MB** (100 % Web Audio code-made).
  - `✓` Panning: `StereoPannerNode` only (no HRTF).
  - `✓` Per-frame allocations / update rate: zero per-frame allocations in `update()`; param updates throttled to **10 Hz** (`UPDATE_INTERVAL = 0.1`).
  - `✓` File sizes: `sound-bed.js` 13.4 KB, `sound-flak.js` 8.0 KB, `main.js` 4.8 KB (all **< 15 KB**).
  - `✓` Render impact: **45 draws / 352.3k tris** both with sound and with `&nosound` (+0 draws, +0 tris; `cockpit-sound-on.jpg`, `cockpit-nosound.jpg`).
  - `?` Warm iPhone sound CPU time (≤ 0.5 ms budget): headless desktop cannot prove warm iPhone ms; owner to confirm with `?bench` vs `?bench&nosound`.
- **`node tools/check.mjs NEON-007` PASS, `SELF-CHECK.md` saved, pushed, ≤ 5 lines:** `✓` (verified before push).

## Note for Claude (AGENTS.md edit)
Per the brief, please add `ctx.sound` (`setView(name)`, `duck(db, secs)`, `thump(strength, delay, pan)`) to `AGENTS.md`'s module contract line (`AGENTS.md` is outside NEON-007's allowed files).

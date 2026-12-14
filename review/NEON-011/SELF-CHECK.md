# NEON-011 / NEON-011b Self-Check (Push 1 + Push 2 Complete)

## Done when
- [✓] **The four distance shots read as one town approaching and falling behind, no pop; today's URLs unchanged.**
  - `far.jpg` (`/?raidtest=12000,0.15`): readable thin dull-orange line on the horizon with soft glow above and 4 lazy searchlight beams (about 2× wider and brighter than push 1, still compact).
  - `mid.jpg` (`/?raidtest=5000,0.6`): wide, low, flat ~8:1 horizontal band of orange glow hugging the horizon, brightest along its bottom, fading softly up into crimson-lit smoke; no dome or dark disc.
  - `over.jpg` (`/?view=nose&raidtest=0,1`): matches today's nose view (far stand-in hidden at travel 0 = +0 draws).
  - `behind.jpg` (`/?view=rear&raidtest=-3000,0.8`): ground, fires, smoke, and incendiaries fade smoothly to true black over the outer ~600 m of the 3.8 km square; no hard rectangular ground edges.
  - Default URLs (`/` and `/?view=nose`): `ctx.raid.scripted` is `false`, `travel = 0`, `level = 1`, built-in timers and auto-coning unchanged.
- [✓] **Cues work on the test switch; the coned bomber is unmistakable and goes down.**
  - `cone-1.jpg`, `cone-2.jpg`, `cone-3.jpg` (`/?raidtest=4000,0.8,cone`): master beam swings in and locks onto the Lancaster ahead-left (~22° left, above the horizon glow) (`cone-1.jpg`), four more beams snap on forming a 5-beam tent as he banks/evades with flak converging around him (`cone-2.jpg`), then at 12 s a flak burst hits him, fire trails behind him as he dives burning, and two small white parachutes open and drift down (+1 draw only while active) (`cone-3.jpg`); beams release at 21–24.5 s.
  - `markers.jpg` (`/?raidtest=3000,0.8,markers`): red then green target-marker cascades burst high above the aiming point and drip down unmistakably above the horizon glow (projected inside the 4 km far plane when distant so beat 4 markers at 5–7 km never clip).
  - `closeBurst('left'|'right'|'below')` and `photoflash()` verified on `ctx.raid` with zero errors (using existing `onCloseBurst` flash/jolt path and `photoSpike`).
  - `run-cone.jpg` (`/?run&from=87.8`, director beat 5): shows the coned Lancaster ahead-left with converging flak under the director's left-turned camera.
    - **Director cue timing note:** `/?run&from=96` skips `[88, 'raid.cone']` because `director.js` line 50 skips cues with `t < startAt`, so `run-cone.jpg` was captured with `/?run&from=87.8` (firing `raid.cone` at `t = 88` as in the full run).
- [✓] **Budget met (`node tools/check.mjs NEON-011` PASS).**

## Readout numbers (844×390, SwiftShader headless; draws & tris are exact)
| Shot / View | Draws | Tris | Notes |
| --- | --- | --- | --- |
| Default cockpit (`/?nosound`) | 63 | 551.3k | Baseline (far stand-in hidden = +0 draws) |
| Default nose (`/?view=nose&nosound`) | 33 | 163.3k | Baseline |
| `over.jpg` (`/?view=nose&raidtest=0,1`) | 33 | 163.1k | Same draws (±0), tris -0.2k (budget: ±2 draws, ±5k tris) |
| `far.jpg` (`/?raidtest=12000,0.15`) | 60 | 549.8k | +2 half-res far stand-in draws, offset by quiet flak/tracers |
| `mid.jpg` (`/?raidtest=5000,0.6`) | 65 | 550.3k | +2 half-res far stand-in draws (within +2 max) |
| `behind.jpg` (`/?view=rear&raidtest=-3000,0.8`) | 38 | 208.8k | Well under ≤ 150 draws, ≤ 600k tris |
| `markers.jpg` (`/?raidtest=3000,0.8,markers`) | 65 | 550.9k | +0 extra draws (cued cascades share `qGeo`) |
| `cone-1.jpg` / `cone-2.jpg` | 65 | 550.6k | +0 extra draws before parachutes open |
| `cone-3.jpg` (parachutes open) | 66 | 550.7k | +1 draw for the 2 white parachutes (within +1 budget) |
| `run-cone.jpg` (`/?run&from=87.8`) | 65 | 543.3k | Full director run, within budget |

- Phone warm draw ms: `?` (not measured on iPhone; desktop SwiftShader fps not reported).
- Live lights: unchanged (≤ 3).
- File sizes (all < 15 KB): `bomb-raid.js` 10.1 KB, `bomb-bursts.js` 15.1 KB (15,118 B), `bomb-ground.js` 13.6 KB, `bomb-markers.js` 12.6 KB, `bomb-bombers.js` 12.5 KB, `bomb-beams.js` 11.7 KB, `bomb-tracers.js` 9.6 KB, `bomb-sky.js` 3.3 KB.
- Zero page errors / JS errors across all tested views.

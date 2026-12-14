# NEON-011 Self-Check (Push 1: Parts 1–2)

## Done when
- [✓] **The four distance shots read as one town approaching and falling behind, no pop; today's URLs unchanged.**
  - `far.jpg` (`/?raidtest=12000,0.15`): orange smudge low on the horizon above the coaming with 4 lazy blue-white searchlights standing up, dark quiet cockpit, no tracers.
  - `mid.jpg` (`/?raidtest=5000,0.6`): deep crimson-orange fire-lit canopy filling the lower windscreen with ~9 swaying searchlights rising above it and moderate flak.
  - `over.jpg` (`/?view=nose&raidtest=0,1`): matches today's nose view (far stand-in hidden at travel 0, 0 extra draws).
  - `behind.jpg` (`/?view=rear&raidtest=-3000,0.8`): burning town, markers, incendiaries, searchlights and flak behind and below the rear turret.
  - Cross-fade: far stand-in fades smoothly over 1.2 km (`3.1 km` to `4.3 km`), real ground/fires/smoke/beams fade smoothly near the `4.0 km` far plane (`3.15 km` to `3.95 km`) so there is no pop approaching or receding.
  - Default URLs (`/` and `/?view=nose`): `ctx.raid.scripted` is `false`, `travel = 0`, `level = 1`, built-in timers and auto-coning unchanged.
- [ ] **Cues work on the test switch; the coned bomber is unmistakable and goes down.**
  - Deferred to **Push 2** (Part 3: `markers()`, `cone()` + parachutes, `closeBurst(side)`), per brief ("push 1 = parts 1–2, push 2 = part 3 after Claude's OK"). `setTravel`, `setTurn`, `setLevel`, `photoflash`, and `?raidtest=<travel>,<level>` are live in Push 1.
- [✓] **Budget met (`node tools/check.mjs NEON-011` PASS).**

## Readout numbers (844×390, SwiftShader headless; draws & tris are exact)
| View | Draws | Tris | Budget / Baseline |
| --- | --- | --- | --- |
| Default cockpit (`/?nosound`) | 63 | 551.3k | Baseline (travel 0, level 1; far stand-in hidden = +0 draws) |
| Default nose (`/?view=nose&nosound`) | 33 | 163.3k | Baseline |
| `over.jpg` (`/?view=nose&raidtest=0,1`) | 33 | 163.1k | Same draws (±0), tris -0.2k (within ±2 draws, ±5k tris) |
| `far.jpg` (`/?raidtest=12000,0.15`) | 60 | 549.8k | +2 half-res far stand-in draws, offset by quiet flak/tracers |
| `mid.jpg` (`/?raidtest=5000,0.6`) | 65 | 550.4k | +2 half-res far stand-in draws (within +2 max) |
| `behind.jpg` (`/?view=rear&raidtest=-3000,0.8`) | 38 | 209.0k | Well under ≤ 150 draws, ≤ 600k tris |

- Phone warm draw ms: `?` (not measured on iPhone yet; desktop SwiftShader fps not reported).
- Live lights: unchanged (≤ 3).
- New file: `src/scene/bomb-raid.js` (9.6 KB, < 15 KB). Largest edited file: `src/scene/bomb-bursts.js` (14.4 KB, < 15 KB).
- Zero page errors / JS errors across all tested views.

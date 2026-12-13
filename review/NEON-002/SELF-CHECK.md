# NEON-002 Self-Check

## Done when
- `?glow=full` looks almost the same as the default but the readout or bench shows it costs more: **?** — Visually `cockpit.jpg` (half-res) and `glowfull_cmp.jpg` (`?glow=full`) look virtually identical, with clean occlusion of the pilot and engineer in both. Under headless SwiftShader software WebGL the bench numbers are noisy (`glowfull` saved 509.7 ms vs default, while `draws` dropped from 53 to 41 and `tris` from 411.6k to 301.5k because `glow=full` skips the half-res depth prepass while shading every big soft transparent pixel at 4x resolution); warm iPhone `?bench` will give the real GPU timing.
- The cockpit view reads as "a bomb run at night" even with stand-ins: cones, bursts, fires, markers, bombers: **✓** — `cockpit.jpg`, `nose.jpg`, and `rear.jpg` show crisscrossing searchlight cones (with the master cone holding the coned Lancaster ahead), flak bursts and rising tracers, glowing ground fires/smoke, red/green target markers + incendiaries, parachute flares, and other bombers including one going down burning.
- Readout at `?load=1` within the budget above; `?load=2` clearly heavier, `?load=0.5` clearly lighter: **✓** — See table below.
- `?bench=short` lists all 12 phases, each with a number: **✓** — `bench.jpg` lists all 12 phases (`inside-lights`, `shadow`, `textures`, `crew`, `post`, `fires`, `smoke`, `searchlights`, `flak`, `markers`, `bombers`, `glowfull`), each with a number.
- `node tools/check.mjs NEON-002` prints PASS, `review/NEON-002/SELF-CHECK.md` saved, branch pushed, ≤ 5 lines of notes: **✓**

## Readout vs budget (844×390, headless Chrome)
| View / Query | Draws (budget ≤ 150) | Tris (budget ≤ 600k) | Live lights (budget = 3) | Screenshot |
| --- | ---: | ---: | ---: | --- |
| Cockpit (`?load=1`) | 53 | 411.6k | 3 | `cockpit.jpg` |
| Nose (`?view=nose`) | 51 | 410.0k | 3 | `nose.jpg` |
| Rear (`?view=rear`) | 52 | 284.9k | 3 | `rear.jpg` |
| Heavy (`?load=2`) | 53 | 546.8k | 3 | `load2.jpg` |
| Light (`?load=0.5`) | 53 | 343.8k | 3 | `load05.jpg` |
| Full glow (`?glow=full`) | 41 | 301.5k | 3 | `glowfull_cmp.jpg` |

## Extra notes
- Nose seat moved low into the blister beside the bomb aimer (`x: 0.34, y: 0.36, z: -4.82, yaw: 0.12, pitch: -0.34`); bomb aimer lowered flat onto the prone cushion (`pitch: 1.50, y: -0.06`).
- All 3 live lights and 1 shadow map preserved; external flashes drive `ctx.flash` (`ctx.flashControlled = true`).
- `bomb-ground.js` is stand-alone for NEON-003 A/B comparison.

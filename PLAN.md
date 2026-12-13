# RAF Lancaster — Plan

**Keep this file short** (under ~8 KB). Whiskey 7's plan grew past 100 KB; history goes in git, not here.

**Finish line:** a public link that runs smoothly on John's iPhone: a few minutes aboard a Lancaster at
night, ending with the bomb run on a fictional industrial target. Same visual bar as Whiskey 7
(AAA-trailer look). Smooth on a **warm** iPhone is non-negotiable.

## Status (overwrite every session; a new chat resumes from here)
- **13 Dec:** repo seeded: plan, helper rules, Whiskey 7's engine core (`src/core/`) and tools
  (`tools/`). Not runnable yet: NEON-001 builds the first page.
- **13 Dec 23:15:** briefs tightened (3 lights, `ctx.flash`, half-res glow). Ideas below sent to John;
  frame rate decided (60 ride / locked 30 bomb run). GitHub Pages still to switch on (John: Settings → Pages → main).
- **Next:** John starts **NEON-001** (stress test part 1). Then NEON-002 (part 2), then John's warm-phone
  `?bench`, then Claude writes the budget table below from the result.

## The key lesson from Whiskey 7
We built something basic, kept adding looks, and then had to claw back speed (the bomb-run equivalent,
flak, ended at a locked 30 fps). This time: **build the heaviest moment first with stand-in models at
final cost, measure it on a warm iPhone, set hard budgets, then build everything inside them.**

## Stages
Each stage ends with something on the phone. Don't start the next until the current one is done.
1. **S1 Stress test** (now). The bomb run at full density: searchlights, flak, fires, markers, other
   bombers, full crew, final film grade, all as stand-ins. Two Neon briefs (NEON-001, NEON-002), then
   John's warm `?bench`. *Done when* the budget table below has real numbers and John has agreed them.
2. **S2 The look** (mock-up first): film grade check, then the real Lancaster interior.
3. **S3 The crew:** seven men, animated, using Whiskey 7's crew system.
4. **S4 The night outside:** the flight in, clouds, the bomber stream.
5. **S5 The bomb run** for real, inside the S1 budgets. Then ship.
Later stages get re-cut after S1; the budget decides what fits.

## Budgets (warm iPhone; filled in after S1)
Target (John, 13 Dec): **steady 60 for the ride, a deliberate locked 30 for the bomb run**, switched at a
camera cut so nobody sees it. Measured as drawing time per frame on a phone that has run the scene for 3
minutes: **ride ≤ 12 ms; bomb run ≤ 26 ms** (33 ms is the 30 fps limit; the gap is heat margin). Never a
40-ish judder. The table below is the bomb run's 26 ms.

| System | Budget ms | Measured ms (S1) |
| --- | --- | --- |
| Inside (cockpit, nose, lights, shadow) | – | – |
| Crew (7 men) | – | – |
| Ground fires + smoke | – | – |
| Searchlights | – | – |
| Flak | – | – |
| Target markers + incendiaries | – | – |
| Other bombers | – | – |
| Film look | – | – |
| Spare (heat + future ideas) | ≥ 4.0 | – |
| **Total** | **26.0** | – |

Hard rules that apply from day one: **≤ 3 live lights, 1 shadow map** (flashes from fires, flak and
searchlights are a cheap shader value, `ctx.flash`, not lights); pixel ratio 1.5; **big soft see-through
effects drawn at half resolution** (searchlights, smoke, haze); no more than 3 see-through layers overlapping; draw calls ≤ 150; triangles ≤ 600k;
download ≤ 40 MB; each JS file ≤ 15 KB; each asset ≤ 2 MB. Every brief states its ms cost; over budget
means a fix brief, not a merge.

## Decisions
| Date | Decision |
| --- | --- |
| 13 Dec | Same tech and route as Whiskey 7: Three.js r169 from a CDN, plain files, GitHub Pages, Neon builds on branches, Claude reviews and merges, Scout researches. |
| 13 Dec | Stress test first (project instructions). Stand-ins are ugly on purpose: they carry the final cost, not the final look. |
| 13 Dec | Frame rate: 60 for the ride, deliberate locked 30 for the bomb run (≤ 12 ms / ≤ 26 ms warm). |
| 13 Dec | Film grade: start from Whiskey 7's grade 1, "War film". |

## Ideas on the table (13 Dec, waiting for John's call)
- **Ground as video:** from ~6 km up the ground barely shifts, so a Blender-rendered looping video of the
  burning city could replace live fires at near-zero cost. Test it as a stress-test A/B (NEON-003).
- **Cuts between crew positions** (cockpit → bomb aimer → rear gunner watching the city recede) instead of
  one seat: cinematic, only one view's worth of detail at a time, and a cut hides a 60→30 switch.
- **Shorter and denser:** just the run-in and bomb run, 3–4 minutes; no take-off or cruise.
- **Sound early, not last:** the bomb aimer's "left, left… steady… bombs gone" on the intercom.
- **Target frames:** 2–3 concept stills (Gemini image generation) of each money shot before each visual
  stage; every brief is judged against them.

## Parked (decided the next day, never mid-stage)
- A low-detail tier for older phones (anyone John shares with).

## Helper log
| Task | Who | Rounds | Claude repairs | Result |
| --- | --- | --- | --- | --- |

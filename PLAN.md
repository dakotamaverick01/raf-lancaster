# RAF Lancaster — Plan

**Jobs page (owner's hub):** https://claude.ai/artifact/CmureMJJqZRsou9GHWK15x · db: `focus/current` (test now),
`jobs/<id>` {order, id, title, who, state: todo|running|pushed|mac|waiting|done, status, say, link}, `feedback/<focus id>`.
Claude updates it on every brief written, started, pushed or merged. **Phone tests:** `tests.html`.

**Keep this file short** (under ~8 KB). Whiskey 7's plan grew past 100 KB; history goes in git, not here.

**Finish line:** a public link that runs smoothly on the owner's iPhone: a few minutes aboard a Lancaster at
night, ending with the bomb run on a fictional industrial target. Same visual bar as Whiskey 7
(AAA-trailer look). Smooth on a **warm** iPhone is non-negotiable.

## Status (overwrite every session; a new chat resumes from here)
- **13 Dec 12:50 CT: steady 30 throughout** (owner). Slow patches were the phone heating (draw 11 → 16 ms in 40 s), not our code. Budget now ≤ 26 ms warm for every view; quick bench soaks 90 s.
- **S1 done 13 Dec** (history in git): NEON-001/002/003 merged; whole bomb run **13.5 ms** warm (budget 26);
  video ground dropped; budgets agreed (table below). Reference: `reference/` (target frames, dossier, bomb-run facts,
  shot list + script, 3:45, 11 beats).
- **13 Dec 07:45: NEON-004 merged** (1 round; +1.6k tris, +0 draws, 3 lights). Cockpit now has a big framed
  glass canopy, so the cockpit speed reading is honest. Look notes for S2: glass far too milky (frost covers whole
  panes, not just edges), roof flat and boxy, side blisters read as big bubbles, dials amber not green UV.
  Hub: QUICK cockpit test marked TEST THIS NOW. **S2 started:** owner chose 3 lanes, Blender + baked shading, code-made engines.
- **13 Dec 07:40:** quick cockpit bench **14.4 ms** (crew 4.2 = over its 4.0; post 5). Ride needs ≤ 12. Claude fix merged:
  crew drawn/animated only when in view (cockpit −8 draws, −63k tris). Retest: crew 2.9 (in budget), total 14.1 (full bomb-run load). Half load: **13.5** too, so the cockpit's cost is the inside + crew + film look, not the sky. NEON-005 must be cost-neutral (≤ 13.5).
- **13 Dec 08:10: NEON-007 merged** (1 round): four code-made Merlins (≈265 Hz firing, beating), seat mixes, flak sounds,
  `&nosound`; 30–38 audio nodes, 0 MB. Not judged yet: the sound itself on the phone (hub LISTEN buttons).
- **13 Dec 16:45: film look + radio voice merged** (Claude, owner OK'd stills): `src/core/film.js` = whole post chain in one full-screen pass + tiny bloom chain, "Night raid" grade, 2x MSAA (`?film=classic` old chain, `?ab` split, `?msaa=4`). `src/scene/sound-radio.js` = intercom / R/T voice filter (`?radio=mic` hold-to-talk). Owner to run hub: LOOK split, LISTEN radio, QUICK old vs new.
- **13 Dec 16:50: NEON-005 merged** (2 rounds: mock-up + build): Blender cockpit, baked matt black, green UV dials,
  frosted canopy; 51 draws, 353k tris. Claude repair: glass colour map removed (sooty frost halo). Phone test pending.
- **13 Dec 17:15:** owner: real cockpit reads as "Flight Simulator 98", not AAA. No free Lancaster interiors exist
  (SCOUT-004). Route: **Meshy hero props** (owner's credits, `reference/meshy-props.md`, Claude fits them) + Claude's
  cockpit lighting pass (merged: bake no longer self-glows, metal sheen, subtler frost). Real cockpit 11.3 ms warm.
- **13 Dec 17:45: first Meshy props in** (Claude): owner's instrument panel + control column + pilot's seat + engineer's panel + throttles, slimmed 28 MB → 0.6 MB each
  (~20k tris), old baked panel face, yoke, seat, engineer panel + levers cut at load; nav table, radio stack, Gee box, oxygen rack (Meshy) aft; crew panels x4 + fuse boxes x2 on the walls; curtain frames cut (hoop rebuilt), aft skin night fill, starboard aft clutter (`lanc-cockpit-props.js`). +10 draws, 535k tris at the seat view (cap 600k). Worn-metal detail on the baked
  walls/frames (`lanc-wear.js`, triplanar PaintedMetal014, +0 draws, 6 texture reads/pixel). Phone test pending.
- **13 Dec 19:40: cockpit surroundings, code part** (Claude; owner: "panel up front, blank space around"): walls RAF interior
  green below the sills (`lanc-wear.js` repaint + night fill), `lanc-kit.js` = formers with lightening holes, pipes, cable looms,
  yellow rails, wall boxes, extinguisher, stowage in ONE draw. 6 Meshy station props to come (MESHY-2). Phone test pending.
- **13 Dec 19:50: NEON-006 merged** (3 rounds): Blender FN20 turret, 29 draws / 185k at rear (-4 draws). Claude repairs: Draco
  path back to the CDN (Neon's local path would fail on Pages), frost glow 0.36 -> 0.12, ctx passed to buildRearSection, seat
  re-aimed. Weak spots: guns lost in the dark, jagged ice cut-out looks crude (Meshy Browning later).
- **13 Dec 17:15: NEON-008 merged** (2 rounds): Blender-painted town Rudd with factory target + old town, 3D fires on it.
- **Next:** owner runs Wave A (NEON-005/006/007) in parallel + the quick cockpit test; Claude reviews push-1 mock-ups.

## The key lesson from Whiskey 7
We built something basic, kept adding looks, and then had to claw back speed (the bomb-run equivalent,
flak, ended at a locked 30 fps). This time: **build the heaviest moment first with stand-in models at
final cost, measure it on a warm iPhone, set hard budgets, then build everything inside them.**

## Stages
Each stage ends with something on the phone. Don't start the next until the current one is done.
The experience (13 Dec): **3–4 minutes, run-in and bomb run only**, told in **cuts between crew
positions**: pilot's cockpit → bomb aimer in the nose → rear gunner watching the city burn behind us.
1. **S1 Stress test** (done 13 Dec: 13.5 ms of 26, budgets agreed). The bomb run at full density, stand-ins at final cost: NEON-001 (inside, crew,
   engine), NEON-002 (outside), NEON-003 (video ground A/B, can run alongside 002). Then the owner's warm
   `?bench`. *Done when* the budget table has real numbers and the owner has agreed them, and video vs live
   ground is decided.
2. **S2 The look and sound** (now): 3 Neon lanes at once, no shared files, two waves. Look lanes: Blender
   script → **mock-up stills (push 1, owner OKs)** → in the scene (push 2). Each crew position may use the whole
   3 ms inside line (cuts: one on screen at a time); the cockpit must also hold the 12 ms ride.
   - **Wave A:** NEON-005 cockpit look · NEON-006 rear turret look · NEON-007 engine sound (four Merlins, ≤ 0.5 ms).
   - **Wave B:** nose + Mk XIV sight · burning ground (Blender-painted map + fires) · film grade + intercom radio voice.
   - Then: intercom voices (AI voices, line sheet + casting cards from Claude). *Done when* all three positions
     and the sound are in, the warm full bench is ≤ 26 ms (bomb run) / ≤ 12 ms (cockpit ride), and the owner OKs the look.
3. **S3 The crew:** seven men, animated, using Whiskey 7's crew system.
4. **S4 The run-in and bomb run** for real, inside the S1 budgets: cuts, story, intercom voices. Then ship.

## Budgets (warm iPhone; filled in after S1)
Target (changed 13 Dec, 12:50 CT): **a steady, locked 30 for the whole experience** (`?fps=60` = old behaviour,
testing only). Measured as drawing time per frame on a **warm** phone: **every view ≤ 26 ms** (33 ms is the 30 fps
limit; the gap is heat margin). Heat is real: a warm iPhone draws ~1.45x slower within ~40 s (cockpit 11 → 16 ms).
So only trust numbers after 90 s+: the quick bench now soaks 90 s, guided tests show draw ms per 10 s.
The table below is the 26 ms.

| System | Budget ms (agreed 13 Dec) | Measured ms, nose view, warm (S1) |
| --- | --- | --- |
| Inside (cockpit, nose, lights, shadow, textures) | 3.0 | 1.2–1.5 (lights 0.5–1.6, shadow ~0, textures ~0.8) |
| Crew (7 men) | 4.0 | 2.3–3.9 (+0.6 CPU). Lever: don't animate/draw men out of view |
| Ground: city, fires, smoke | 2.5 | 0.1–1.3 live · video 1.4 CPU (its brightness sampling) |
| Searchlights + half-res glow layer | 2.0 | 0.2–0.9 (half-res saves 3.3 ms vs full) |
| Flak | 1.5 | 0–0.6 |
| Target markers + incendiaries | 1.0 | 0.3 |
| Other bombers | 1.5 | 0.2–0.8 |
| Film look | 6.0 | 4.2–5.5 (the biggest single cost) |
| Spare (heat, real models, sound, ideas) | 4.5 | – |
| **Total** | **26.0** | **13.5 live · 13.8 video** (all on, load 1, pr 1.5) |

Noise between runs is about ±2 ms. The cockpit view is re-measured after NEON-004 (real glass).

Hard rules that apply from day one: **≤ 3 live lights, 1 shadow map** (flashes from fires, flak and
searchlights are a cheap shader value, `ctx.flash`, not lights); pixel ratio 1.5; **big soft see-through
effects drawn at half resolution** (searchlights, smoke, haze); no more than 3 see-through layers overlapping; draw calls ≤ 150; triangles ≤ 600k;
download ≤ 40 MB; each JS file ≤ 15 KB; each asset ≤ 2 MB (videos in `assets/video/` ≤ 8 MB). Every brief states its ms cost; over budget
means a fix brief, not a merge. **Phone tests run from the test hub** (`tests.html`: big buttons,
on-screen countdown, "put it down" or "look around", one Copy at the end; Claude marks the one to do now).
The owner pastes the Copy, never types numbers.

## Decisions
| Date | Decision |
| --- | --- |
| 13 Dec | Same tech and route as Whiskey 7: Three.js r169 from a CDN, plain files, GitHub Pages, Neon builds on branches, Claude reviews and merges, Scout researches. |
| 13 Dec | Stress test first (project instructions). Stand-ins are ugly on purpose: they carry the final cost, not the final look. |
| 13 Dec | Frame rate: 60 for the ride, deliberate locked 30 for the bomb run (≤ 12 ms / ≤ 26 ms warm). *Replaced below.* |
| 13 Dec | Experience: 3–4 min, run-in and bomb run only; cuts between crew positions (pilot → bomb aimer → rear gunner). |
| 13 Dec | Ground: A/B test a Blender-rendered looping video of the burning city against the live 3D one (NEON-003). |
| 13 Dec | Target frames: concept stills from Gemini images (`reference/target-frames/`) before each visual stage; briefs are judged against them. |
| 13 Dec | Sound early: engines and intercom voices from S2, so visuals are judged with sound on. |
| 13 Dec | Ground: **live 3D fires/smoke/markers on a Blender-painted ground picture** (rendered once). Video dropped: it saved nothing (13.8 vs 13.5 ms). `?ground=video` stays only as an old test. |
| 13 Dec | **Budgets agreed** (table above). Every brief quotes its line; over budget = fix brief, not merge. Quick speed test (~2 min) for routine checks, full test at stage gates. |
| 13 Dec | Film grade: start from Whiskey 7's grade 1, "War film". |
| 13 Dec | Ride stays **60 fps**; each look pass must pay for itself (cockpit quick test ≤ 13.5 ms). *Replaced below.* |
| 13 Dec | **Steady 30 throughout** (owner). Phone-down draw meter: cockpit 11 ms cool → 16 ms warm in 40 s, so 60 can't hold with an AAA cockpit. Every view ≤ 26 ms warm; the headroom goes to looks. |
| 13 Dec | Camera lens **50° vertical** (~90° across, like the target frames; was 74° ≈ 117°). Look lanes re-aim their seat. Bench numbers before this date were at 74°. |
| 13 Dec | S2: 3 Neon lanes at once in two waves; interiors as Blender scripts with **baked shading** (mock-up stills first); engines **code-made** from Whiskey 7's sound bed. |

## Parked (decided the next day, never mid-stage)
- A low-detail tier for older phones (anyone the owner shares with).

## Helper log
| Task | Who | Rounds | Claude repairs | Result |
| --- | --- | --- | --- | --- |
| NEON-008 burning ground | Neon | 2 | none | merged 13 Dec; mock-up, then factory + old town + build |
| NEON-005 cockpit look | Neon | 2 | 1 line: glass colour map off | merged 13 Dec; mock-up then build, honest ? on phone ms |
| NEON-007 engine sound | Neon | 1 | none | merged 13 Dec; clean, measured levels/nodes, honest ? on the sound itself |
| NEON-004 cockpit glazing | Neon | 1 | none | merged 13 Dec; in budget, honest; glass too milky (look fixed in S2) |
| SCOUT-001/002 | Gemini app | 1 | none | 13 Dec; thin (links only, no inside sizes) but enough; no rerun |
| NEON-003 video ground | Neon | 1 | small: plane moved to live ground's y/size, wired in main.js | merged 13 Dec; plays, loops; looks weak |
| NEON-002 stress outside | Neon | 1 | none | merged 13 Dec; all 12 bench phases, nose seat fixed; honest ? on glow cost |
| NEON-001 stress inside | Neon | 1 | none | merged 13 Dec; in budget, honest self-check; nose camera sits behind the bomb aimer (fixed in 002) |

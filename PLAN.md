# RAF Lancaster — Plan

**Jobs page (owner's hub):** https://claude.ai/artifact/CmureMJJqZRsou9GHWK15x · db: `focus/current` (test now),
`jobs/<id>` {order, id, title, who, state: todo|running|pushed|mac|waiting|done, status, say, link}, `feedback/<focus id>`.
Claude updates it on every brief written, started, pushed or merged. **Phone tests:** `tests.html`.

**Keep this file short** (under ~8 KB). Whiskey 7's plan grew past 100 KB; history goes in git, not here.

**Finish line:** a public link that runs smoothly on the owner's iPhone: a few minutes aboard a Lancaster at
night, ending with the bomb run on a fictional industrial target. Same visual bar as Whiskey 7
(AAA-trailer look). Smooth on a **warm** iPhone is non-negotiable.

## Status (overwrite every session; a new chat resumes from here)
**Where we are (14 Dec):** S1–S3 DONE. **S4 (the run itself) started 14 Dec.** Aft bench with cabin smoke + dust: **21.2 ms** of 26 (was 20.6; "! restore drop" = one all-on phase read >25% faster than the median, i.e. noise, median used). Cockpit 15 ms.
**S4 gate PASSED 14 Dec** (owner: "incredibly good"): whole `?run` warm on the phone, worst 10 s = **18.2 ms** of 26, locked 30. Left: NEON-013c bombs, early stutter fix (voices loaded one by one), polish.
**S4 plan:** Claude: director + animatic (`?run`: the 3:45 from `src/scene/run-script.js`, runtime cuts between seats, directed camera with springy peek, subtitles, title/end cards). Neon in parallel: NEON-011 raid on a script (`ctx.raid`: town approaches from 12 km, cues), NEON-012 sound effects (`ctx.sound.fx`), NEON-013 bombs away (`ctx.drop`). Voices: owner makes them on the **ElevenLabs free plan** from Claude's sheet (credit "elevenlabs.io" on the end card). Gate: whole run warm on the phone, ≤ 26 ms throughout. Not in S4: fighter, corkscrew, flight home, mid-upper view.
Only 4 men are ever on screen (pilot, engineer, nav, wireless op); rear-gunner camera is his eyes.
Frame budget: steady 30 fps, every view <= 26 ms warm.

| Piece | State | Still needed |
| --- | --- | --- |
| Cockpit (pilot) | Meshy panel, yoke, seat, engineer panel, throttles; worn metal, kit, green paint | phone look test; small fixes |
| Cabin aft (nav, radio) | Meshy nav table, radio, Gee, oxygen, crew panels; clutter; NEON-010 spar, stringers, astrodome, bunk, bulkhead door | looks OK'd; 21 ms warm (695k tris) is inside 26 |
| Nose (bomb aimer) | NEON-009 merged: Blender nose, Mk XIV sight + glowing reticle; camera = aimer's eyes | phone look; Meshy Mk XIV head optional |
| Rear turret | NEON-006 Blender FN20 + owner's Meshy Browning x4, clean cut-out | none (OK'd) |
| Ground / sky / flak | town Rudd + factory, fires, searchlights, flak, bombers, markers | none for S2 |
| Sound | four Merlins, flak, radio voice filter | the voices themselves (S4 lines) |
| Film look | one-pass night-raid grade + bloom | none |
| Crew | Owner's 2 Meshy RAF men rigged (11k tris each, half the old crew); station poses: pilot on yoke, engineer at panel, nav writing, wireless op at set | none (hands at work: writing, Morse key, dial, yoke, switches; crew-work.js) |

Not every station needs a full redo: there are only 4 camera spots (cockpit, nose, aft cabin, turret), and 3 are now built.
**S3 crew:** owner makes two Meshy body types (flying kit; battledress + Mae West), Claude rigs them with the Whiskey 7 pipeline (bpy) and varies kit per seat; must cost less than the old crew (5.3 ms at aft, budget 4).
**Then:** S3 crew (7 men in RAF flying kit) -> S4 cuts + script beats + AI voices -> ship.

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
   3 ms inside line (cuts: one on screen at a time); every view <= 26 ms warm (steady 30).
   - **Wave A:** NEON-005 cockpit look · NEON-006 rear turret look · NEON-007 engine sound (four Merlins, ≤ 0.5 ms).
   - **Wave B:** nose + Mk XIV sight · burning ground (Blender-painted map + fires) · film grade + intercom radio voice.
   - Then: intercom voices (AI voices, line sheet + casting cards from Claude). *Done when* all three positions
     and the sound are in, the warm bench is <= 26 ms in every view, and the owner OKs the look.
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
| S3 crew (2 Meshy men, poses, hands) | Claude | 3 | motion pile-up fix (mixer skips unchanged bones), nav pose, hand jobs | merged 14 Dec (PR 8, 9, 11); crew 2.6 ms aft (was 5.3) |
| NEON-010 fill the fuselage | Neon | 2 | wired main.js; spar step stand-in removed | merged 13 Dec; +2 draws, +15k tris |
| NEON-009 nose + Mk XIV | Neon | 2 | wired main.js; nose stand-ins removed; bomb aimer figure hidden in nose view (camera is his eyes) | merged 13 Dec |
| NEON-008 burning ground | Neon | 2 | none | merged 13 Dec; mock-up, then factory + old town + build |
| NEON-005 cockpit look | Neon | 2 | 1 line: glass colour map off | merged 13 Dec; mock-up then build, honest ? on phone ms |
| NEON-007 engine sound | Neon | 1 | none | merged 13 Dec; clean, measured levels/nodes, honest ? on the sound itself |
| NEON-004 cockpit glazing | Neon | 1 | none | merged 13 Dec; in budget, honest; glass too milky (look fixed in S2) |
| SCOUT-001/002 | Gemini app | 1 | none | 13 Dec; thin (links only, no inside sizes) but enough; no rerun |
| NEON-003 video ground | Neon | 1 | small: plane moved to live ground's y/size, wired in main.js | merged 13 Dec; plays, loops; looks weak |
| NEON-002 stress outside | Neon | 1 | none | merged 13 Dec; all 12 bench phases, nose seat fixed; honest ? on glow cost |
| NEON-001 stress inside | Neon | 1 | none | merged 13 Dec; in budget, honest self-check; nose camera sits behind the bomb aimer (fixed in 002) |

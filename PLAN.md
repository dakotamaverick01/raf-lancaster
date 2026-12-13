# RAF Lancaster — Plan

**Jobs page (owner's hub):** https://claude.ai/artifact/CmureMJJqZRsou9GHWK15x · db: `focus/current` (test now),
`jobs/<id>` {order, id, title, who, state: todo|running|pushed|mac|waiting|done, status, say, link}, `feedback/<focus id>`.
Claude updates it on every brief written, started, pushed or merged. **Phone tests:** `tests.html`.

**Keep this file short** (under ~8 KB). Whiskey 7's plan grew past 100 KB; history goes in git, not here.

**Finish line:** a public link that runs smoothly on the owner's iPhone: a few minutes aboard a Lancaster at
night, ending with the bomb run on a fictional industrial target. Same visual bar as Whiskey 7
(AAA-trailer look). Smooth on a **warm** iPhone is non-negotiable.

## Status (overwrite every session; a new chat resumes from here)
- **13 Dec:** repo seeded: plan, helper rules, Whiskey 7's engine core (`src/core/`) and tools
  (`tools/`). Not runnable yet: NEON-001 builds the first page.
- **13 Dec 23:15:** briefs tightened (3 lights, `ctx.flash`, half-res glow). Ideas below sent to the owner;
  frame rate decided (60 ride / locked 30 bomb run). GitHub Pages still to switch on (owner: Settings → Pages → main).
- **13 Dec 23:25:** Owner chose short/dense, crew-position cuts, video-ground A/B. NEON-003 written.
- **13 Dec 23:25:** target frames + early sound decided. 
- **13 Dec 23:40:** target frames in `reference/target-frames/` (cockpit, nose, rear, coned) with accuracy
  and cost notes in `NOTES.md`.
- **13 Dec 06:00:** shot list + intercom script draft 1 in `reference/script/SHOT-LIST.md` (11 beats, 3:45; locks to 30 at 1:05). Owner reviewing.
- **13 Dec 00:15: NEON-001 merged** (3 lights, 1 shadow, 166k tris, 28 draws in cockpit view; crew = W7 men as
  stand-ins). Owner checks it on the phone once GitHub Pages is on.
- **13 Dec 00:25:** owner's first phone look: rear turret 60 → ~30 within a minute (lightest view!). The 30 may be
  the auto 30-lock, which hides the real cost. Test hub `tests.html` built; asked for the rear speed test.
- **13 Dec 00:35:** warm bench, rear view: **9 ms** total (room for 60). The free-roam 30 was the auto 30-lock
  tripping on one-off hitches; now it needs 6 s of slowness and skips the first 10 s. Shaders compile on boarding.
- **13 Dec 00:40:** look-around rear: steady 60 average (fix works); one ~33 ms frame most 10 s. Report now lists
  slow-frame times (to see if it's regular) and the draws/tris bug (showed 0) is fixed. Check on the next test.
- **13 Dec 00:50: NEON-002 merged** (1 round; 53 draws, 412k tris, 3 lights). Nose view is the worst case for the
  outside: the cockpit stand-in is an opaque tube with a small window, so it under-shows the sky (real canopy later).
  Half-res glow adds a depth pre-pass (+12 draws, +110k tris): the bench's `glowfull` phase says if it pays.
- **13 Dec 00:55: NEON-003 merged** (1 round; 2.4 MB, 20 s loop, 6 min render). Claude moved the video plane to the
  live ground's height/size (fair A/B) and wired `?ground=video`. First video is weak (small glowing blob, low detail):
  this round answers cost; the look needs a second pass if video wins.
- **13 Dec 01:00:** parallel jobs written: SCOUT-001 (Lancaster reference pack), SCOUT-002 (bomb-run facts + intercom),
  NEON-004 (honest cockpit glazing). No shared files; safe to run at once.
- **13 Dec 01:00:** SCOUT-001/002 done in the Gemini app (thin but useful): `reference/lancaster-dossier.md`,
  `reference/bomb-run-facts.md`. Key finds: wartime photos of the Mk XIV sight (IWM CH12283) and a rear gunner in
  the cut-out panel with four .303s (TR187); forward cockpit and nose painted **matt black** (dark interior);
  UV-lit green instrument glow; BBC 'F for Freddy' Berlin recording, 4 Sep 1943. Inside sizes not found: scale from
  the CC-BY 3-view drawing.
- **13 Dec 01:20: S1 numbers in.** Whole bomb run at full density: **13.5 ms** warm (budget 26; 60-fps line is 12).
  Video ground saves nothing (13.8). Budgets agreed. **S1 DONE.** Ground decided: live 3D on a Blender-painted ground.
- **13 Dec 07:45: NEON-004 merged** (1 round; +1.6k tris, +0 draws, 3 lights). Cockpit now has a big framed
  glass canopy, so the cockpit speed reading is honest. Look notes for S2: glass far too milky (frost covers whole
  panes, not just edges), roof flat and boxy, side blisters read as big bubbles, dials amber not green UV.
  Hub: QUICK cockpit test marked TEST THIS NOW. **S2 started:** plan proposed to the owner as decision cards.
- **Next (old):** owner's warm benches: nose live, then nose video; then the owner's warm-phone
  `?bench`, then Claude writes the budget table below from the result.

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
Target (13 Dec): **steady 60 for the ride, a deliberate locked 30 for the bomb run**, switched at a
camera cut so nobody sees it. Measured as drawing time per frame on a phone that has run the scene for 3
minutes: **ride ≤ 12 ms; bomb run ≤ 26 ms** (33 ms is the 30 fps limit; the gap is heat margin). Never a
40-ish judder. The table below is the bomb run's 26 ms.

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
| 13 Dec | Frame rate: 60 for the ride, deliberate locked 30 for the bomb run (≤ 12 ms / ≤ 26 ms warm). |
| 13 Dec | Experience: 3–4 min, run-in and bomb run only; cuts between crew positions (pilot → bomb aimer → rear gunner). |
| 13 Dec | Ground: A/B test a Blender-rendered looping video of the burning city against the live 3D one (NEON-003). |
| 13 Dec | Target frames: concept stills from Gemini images (`reference/target-frames/`) before each visual stage; briefs are judged against them. |
| 13 Dec | Sound early: engines and intercom voices from S2, so visuals are judged with sound on. |
| 13 Dec | Ground: **live 3D fires/smoke/markers on a Blender-painted ground picture** (rendered once). Video dropped: it saved nothing (13.8 vs 13.5 ms). `?ground=video` stays only as an old test. |
| 13 Dec | **Budgets agreed** (table above). Every brief quotes its line; over budget = fix brief, not merge. Quick speed test (~2 min) for routine checks, full test at stage gates. |
| 13 Dec | Film grade: start from Whiskey 7's grade 1, "War film". |
| 13 Dec | S2: 3 Neon lanes at once in two waves; interiors as Blender scripts with **baked shading** (mock-up stills first); engines **code-made** from Whiskey 7's sound bed. |

## Parked (decided the next day, never mid-stage)
- A low-detail tier for older phones (anyone the owner shares with).

## Helper log
| Task | Who | Rounds | Claude repairs | Result |
| --- | --- | --- | --- | --- |
| NEON-004 cockpit glazing | Neon | 1 | none | merged 13 Dec; in budget, honest; glass too milky (look fixed in S2) |
| SCOUT-001/002 | Gemini app | 1 | none | 13 Dec; thin (links only, no inside sizes) but enough; no rerun |
| NEON-003 video ground | Neon | 1 | small: plane moved to live ground's y/size, wired in main.js | merged 13 Dec; plays, loops; looks weak |
| NEON-002 stress outside | Neon | 1 | none | merged 13 Dec; all 12 bench phases, nose seat fixed; honest ? on glow cost |
| NEON-001 stress inside | Neon | 1 | none | merged 13 Dec; in budget, honest self-check; nose camera sits behind the bomb aimer (fixed in 002) |

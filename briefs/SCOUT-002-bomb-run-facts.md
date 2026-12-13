# SCOUT-002 — Bomb-run fact check and intercom script sources

**For:** Scout (research, no code) · **Branch:** `scout/002-bomb-run-facts` · Follow `AGENTS.md` ("Scout" and
"Privacy" sections). Can run alongside SCOUT-001 and NEON-004 (no shared files).

## Why
The finished piece is 3–4 minutes: the run-in and bomb run on a **fictional** German industrial target, told in
cuts (pilot → bomb aimer → rear gunner), with the crew talking on the intercom (sound comes in at stage 2).
We want the details right before anything is built. Research only; no script writing.

## Your task
Write `reference/bomb-run-facts.md` (under ~250 lines). Each fact with a source link; "unverified" where you can't
confirm; note where sources disagree.
1. **The bomb run, step by step** for a typical RAF Bomber Command Lancaster raid in 1943–45: how long the run-in
   and the bombing run took, height and speed, what the bomb aimer, pilot, navigator and flight engineer each did,
   bomb doors open/closed timing, the photoflash and the 30-second straight-and-level for the aiming-point photo,
   then the turn for home.
2. **Intercom language:** real phrases crews used ("left, left… steady… right… steady… bombs gone", "bomb doors
   open", "corkscrew port/starboard", how they addressed each other by position: "skipper", "bomb aimer", "rear
   gunner"…). Quote short phrases from veterans' accounts, transcripts or recordings, with sources. Include how
   calm or tense real recordings sound (e.g. the BBC's 1943 recording aboard a Lancaster over Berlin, if real).
3. **Target marking:** Pathfinder methods and colours (Newhaven, Paramatta, Wanganui), what red/green/yellow
   markers looked like falling and burning, master bomber broadcasts.
4. **Searchlights and flak:** master searchlights (blue), coning, how crews escaped a cone; heavy flak sizes and
   what bursts looked and sounded like at 18–20,000 ft.
5. **Conditions:** cabin temperature, oxygen, frost on perspex, what each man wore, noise level inside.
6. **Fact checks:** confirm or correct each "Fix" line in `reference/target-frames/NOTES.md` (Mk XIV sight, FN20
   with four .303s, blackout of German towns, frost not rain at bombing height).

## Allowed files
- `reference/bomb-run-facts.md` (new)

## Rules
- Prefer primary sources (IWM, RAF Museum, National Archives, veterans' memoirs, contemporary film), then good
  secondary ones. No film or game scripts as sources.
- `node tools/check.mjs SCOUT-002` prints PASS, commit (`SCOUT-002: …`), push, ≤ 5 lines of notes.

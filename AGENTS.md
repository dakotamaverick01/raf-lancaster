# Rules for AI helpers working on RAF Lancaster

Claude is the lead: it writes the task briefs, reviews the work, merges it and is accountable for
what lands on `main`. Helpers get **one brief at a time** and do exactly that brief, nothing more.
Antigravity loads this file automatically; read it fully before starting any brief.
Same route as Whiskey 7 (`github.com/dakotamaverick01/whiskey-7`), whose code we reuse.

## How a job runs (branch-and-push route)
Neon (Gemini in Antigravity) runs **on the owner's computer, inside this repo**. It can read files, run
commands, open the scene in its browser and push branches.

1. **Claude** writes the brief as `briefs/NEON-NNN-*.md` on `main` and pushes it.
2. **The owner** tells Neon, in a new Antigravity conversation: *"Do brief NEON-NNN."*
3. **Neon**:
   1. `git checkout main && git pull`, then `git checkout -b neon/NNN-short-name`.
   2. Reads the brief, then the files it lists. Changes only the allowed files.
   3. Runs `node tools/serve.mjs` and opens the brief's review links in its browser at
      **844×390** (an iPhone held sideways). Looks at the result and fixes what's wrong.
      Saves the screenshots the brief asks for to `review/NEON-NNN/` (JPG, ≤ 300 KB each).
      **Show them as you go:** take each review shot as an Antigravity **screenshot artifact** (and a short browser
      recording for anything that moves), so the owner can watch them appear in the conversation, and embed every
      one in your **Walkthrough** artifact with one line saying what it shows. Where you changed how something
      looks, show **before and after** side by side. The same files go in `review/NEON-NNN/` so Claude reviews the
      same images. No personal paths, usernames or computer names in shots, file names or captions.
   4. Runs `node tools/check.mjs NEON-NNN` until it prints **PASS**.
   5. Writes `review/NEON-NNN/SELF-CHECK.md`: each line of the brief's "Done when" marked ✓ / ✗ / ?
      with the screenshot that shows it, and the readout numbers against the brief's budget. Be honest:
      Claude checks it against the pictures.
   6. Commits (message starts with `NEON-NNN:`) and runs `git push -u origin neon/NNN-short-name`.
   7. Ends with at most 5 lines: what changed, draw calls / triangles from the on-screen readout,
      anything it was unsure of, and "Pushed neon/NNN-short-name".
4. **The owner** tells Claude: *"Neon pushed NEON-NNN."*
5. **Claude** reviews the branch, then merges it into `main` (dropping `review/`), or writes a
   follow-up brief `NEON-NNNb` with a numbered fix list for Neon to do on the **same branch**.
   The owner tests the live link on an iPhone.

## Scout (research and testing, no code)
**Scout** is the lightest Gemini in Antigravity, used for research (`SCOUT-NNN`) and testing (`QA-NNN`).
Same route: branch `scout/NNN-short-name`, only the brief's allowed files (usually `reference/`, `qa/`,
`review/`), `node tools/check.mjs <ID>` until PASS, push, ≤ 5 lines of notes. Scout never changes code,
assets or anything under `src/` or `tools/`.

## Privacy (the owner's standing rule, no exceptions)
- **Every commit is anonymous.** Before your first commit in this repo, run:
  `git config user.name "dakotamaverick01"` and
  `git config user.email "331769427+dakotamaverick01@users.noreply.github.com"`.
  Check with `git log -1 --format='%an <%ae>'` before pushing. Never commit under a real name or a real email.
- **No personal information anywhere**: not in files, code comments, commit messages, branch names,
  screenshots or notes. Refer to the person running this project as "the owner". No real names, places,
  employers, devices' owner names or computer names (watch for paths like `/Users/<name>/` in logs and screenshots).

## Never
- Push to `main`, merge, rebase or force-push, or touch any branch except your own.
- Change files the brief doesn't list. If another file needs changing, say so in your final notes.
- Start a second brief in the same conversation, or work on a brief that isn't on `main`.

## Hard rules (`tools/check.mjs` enforces most of these)
1. **Allowed files only** (the brief's `## Allowed files` list; a trailing `*` means a folder).
2. **No new libraries, frameworks, build tools or package.json.** Imports may only be `three`,
   `three/addons/...`, or relative paths (`./`, `../`). Three.js version: r169, from the CDN.
3. **Small files.** Each `.js` file stays under 15 KB. Split into another module only if the brief allows it.
4. **Follow the module contract** (below). Don't change `src/core/` unless the brief says so.
5. **Stay inside the budget** in the brief and in `PLAN.md` ("Budgets"). Check it on the on-screen readout.
   Desktop fps means nothing; draw calls and triangles are real; the warm iPhone is the judge.
6. **Original content and real history only.** The target, squadron and crew are fictional. No copied
   models, textures or sounds unless the brief names a source and its licence. No film or game assets. No gore.
   Outside files are allowed only when **CC0**, or **CC-BY** with credit. They go in `assets/`, each ≤ 2 MB,
   and every file gets a line in `assets/CREDITS.md`: file, source URL, author, licence.
   Files copied from Whiskey 7 keep the credit line they have there.
7. **Don't "improve" things outside the brief.** Small and finished beats big and half-done.

## Blender route (for real 3D models, later stages)
Blender on the owner's computer is a **model-building tool**, never part of the website. Every model is built by
a Python script in `tools/blender/`, run headless (`blender --background --python ...`), so it can be re-run
and reviewed. Output: compressed `.glb` (Draco, ≤ 2 MB) in `assets/`. Same as Whiskey 7.

## Module contract
Every part of the scene is one file in `src/scene/` that exports:

```js
export function create(ctx) {
  // build objects, add them to ctx.scene (the world) or ctx.plane (things that move with the aircraft)
  return { update(dt, t) { /* per frame: dt = seconds since last frame, t = seconds */ } };
}
```

`ctx` holds `THREE`, `renderer`, `scene`, `camera`, `plane`, `started`, and whatever earlier modules
share. Shared values are **read-only** for everyone except their owner; each brief that adds one lists it here.
Shared so far: `ctx.sound` (owner `sound-bed.js`/`sound-flak.js`: `setView(name)`, `duck(db, secs)`, `thump(strength, delay, pan)`; absent with `&nosound`); `ctx.sound.radio.say(bufferOrUrl, { kind: 'intercom'|'rt' })` (owner `sound-radio.js`): every spoken line goes through it.
The frame is drawn by `src/core/post.js` → `film.js` (one pass: glow, bloom, halation, grade, grain), not straight by `renderer.render()`.
Make bright things bright enough to glow; don't add your own full-screen effects outside `post.js`.

## Useful addresses (with `node tools/serve.mjs` running)
- Phone tests: `tests.html` (test hub) and `src/core/report.js` (countdown + Copy) are Claude-owned: keep them
  working, don't cover the Copy button. A new test a brief adds gets a hub button, written by Claude.
- `http://localhost:8000/` the scene. `?bench` runs the phone speed test. `?pr=2` forces sharpness.
- The on-screen readout shows fps, draw calls and triangles.

## Claude's review before merging
- `node tools/check.mjs NEON-NNN` prints PASS on the branch.
- `node tools/shoot.mjs` runs with no page errors; screenshots match the brief.
- Draw calls, triangles and live lights within budget (PLAN.md, "Budgets").
- Log the round in `PLAN.md`'s helper log, including any repair Claude made.

# NEON-NNN — <one-line task title>

<!-- Claude's template for the branch-and-push route. Copy it, fill every <…>, delete these
comments. Keep it under ~120 lines: Neon can read the repo, so point at files, don't paste them. -->

**Branch:** `neon/NNN-<short-name>` · Follow `AGENTS.md` (how a job runs, never-list, hard rules).

## Goal
<What the owner should see when it's done, in plain words. One short paragraph.>

## Why
<What's wrong now and, if known, what causes it. Name files and line areas.>

## Your task
<!-- Default: a pack of 2–3 related items, numbered as parts. Single item only with a stated reason. -->
1. <Specific, checkable step.>
2. <…>

## Allowed files
- `<path>`
- `review/NEON-NNN/*` (your screenshots)

## Read first (don't change)
- `<path>`: <why it matters>

## Budget (phone)
Current: <N> draw calls, <N>k triangles at the start view. Allowed after your change:
<+N draw calls, +Nk triangles, lights, textures>. Each `.js` file under 15 KB.

## Look at it
Run `node tools/serve.mjs`, browser at 844×390. Save these screenshots to `review/NEON-NNN/`
(for Visual upgrade passes, use the fixed trailer shots listed in `tools/shoot.mjs`):
1. `<name>.jpg`: `http://localhost:8000/<query>` (<what to check>)
2. <…>

## Done when
- <Visible result, judged on the screenshots.>
- `node tools/check.mjs NEON-NNN` prints PASS, `review/NEON-NNN/SELF-CHECK.md` + trailer shots saved, branch
  pushed, one line "Pushed …" (see AGENTS.md).

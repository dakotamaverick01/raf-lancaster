# NEON-009b — Nose: go-ahead for push 2 (same branch, same chat)

**Branch:** `neon/009-nose-look` · Follow `AGENTS.md` and `NEON-009` (pull `main` first).

Claude's review of the mock-up: the mood is right (dark nose, glowing aiming line, markers and fires through the
blister). The shell, blister frame and selector panel are approved as they are. The sighting head itself will be
replaced later by a detailed Meshy model that Claude fits, so:

1. Do push 2 (part 4 of `NEON-009`) as briefed.
2. Keep the **Mk XIV sighting head and its reflector line as their own named meshes** (`Mk14Head`, `Mk14Line`)
   so Claude can swap the head without touching the rest. Keep the line emissive.
3. Interior material: like the cockpit after Claude's lighting pass (`src/scene/lanc-cockpit.js`): baked map with
   **low self-glow (emissiveIntensity ≈ 0.1)**, `MeshStandardMaterial` roughness ≈ 0.5, metalness ≈ 0.45, plus
   `ctx.flash`, so flak and fires catch the metal edges.

Budget, screenshots and done-when as in `NEON-009`. One line "Pushed …".

# NEON-008 Self-Check (Push 1 = mock-up)

- [✓] `tools/blender/target_ground.py` runs headless in Blender 4.0 and builds the 3D town over `GROUND_SIZE` (3800×3800): saw-tooth factory sheds, rail yard with tracks, winding river with one bridge, terraced streets, gasometer, chimneys, and scorched black burned areas. (`mock-maps.jpg`, `mock-ground.jpg`)
- [✓] Top-down baked maps saved under `assets/textures/ground/`:
  - `ground-color.jpg`: 2048×2048 RGB, 244.0 KB (≤ 2048², ≤ 2 MB) — dark roofs, faint moonlit river, scorched black burned areas, zero street lights or lit windows. (`mock-maps.jpg`)
  - `ground-glow.jpg`: 2048×2048 greyscale, 434.2 KB (≤ 2048², ≤ 2 MB) — 3D-lit fire spill with building shadows, dark blackout districts between bright patches, speckled incendiary carpets, and major blazes at `BLAZE_A` `(-160, 760)` and `BLAZE_B` `(210, 1040)`. (`mock-maps.jpg`)
- [✓] Blender nose-seat mock-up still (`height 950.36`, `pitch -0.34`, `yaw 0.12`, 50° vertical FOV, 2.16:1 aspect, baked maps on flat plane, no smoke): `review/NEON-008/mock-ground.jpg` (68.0 KB, ≤ 300 KB).
- [✓] Side-by-side texture sheet: `review/NEON-008/mock-maps.jpg` (97.7 KB, ≤ 300 KB).
- [✓] `assets/CREDITS.md` updated for the two new textures.
- [✓] `node tools/check.mjs NEON-008` PASS; stopped after Push 1 = mock-up awaiting go-ahead for Push 2 (`src/scene/bomb-ground.js` untouched).

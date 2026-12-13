# Target frames: what to keep, what to fix, what it costs

Four stills made with Gemini from `PROMPTS.md` (13 Dec), metadata stripped. Every visual brief is judged
against them: mood, light, composition. They are **not** blueprints: where they're wrong, the notes win.

| Shot | Keep (the feel) | Fix (accuracy) |
| --- | --- | --- |
| `cockpit.jpg` | Pilot left, flight engineer right; searchlights criss-crossing the framed canopy; flak flashes lighting faces; dim amber instruments | **Rain on the glass → frost and ice** at the edges (18–20,000 ft, about −30 °C). Other bombers smaller and fainter; at night you'd barely see them unless a searchlight catches one. |
| `nose.jpg` | Looking down through the blister at a burning town; red and green markers; white parachute flares; incendiaries twinkling | **Norden-style sight → Mk XIV bombsight** (a sighting head with a slanted reflector glass and a sword-shaped aiming line). Bomb aimer **lies prone** on a cushion, looking through the flat panel at the bottom of the blister. **No street lights or lit windows**: German towns were blacked out, so all light comes from fires, markers and incendiaries. |
| `rear.jpg` (2nd try) | Frost and ice on the perspex, the cut-out centre panel open to the night, breath fogging, the city burning behind and below | **Guns still too big and the turret still too roomy.** The real FN20 was tiny: four slim **.303 Brownings**, two either side of the gunner's head, barrels out through slots. Image models won't get this; the build follows photos (Scout research), not this picture. Also no lit windows or street lights (blackout). |
| `coned.jpg` | A bomber pinned at the apex of a searchlight cone, lit hard white from below; flak around it | An **outside** shot, which isn't one of our cuts (we stay with the crew). Use it as what we see from the cockpit: another Lancaster coned ahead of us (NEON-002). |

## What these frames would cost on the phone
- **Searchlight beams filling the canopy** (cockpit, coned): the most expensive thing in these pictures. Many
  big see-through beams overlap on every pixel. Covered by the half-resolution glow layer and the pile-up rule.
- **The lit, burning, smoky town** (nose, rear): thousands of fires and lights plus smoke. Live, it's the
  biggest cost after searchlights. This is exactly what the video-ground test (NEON-003) is for.
- **Frost and ice on the glass:** cheap if it's one painted texture on the glass; expensive if done as real
  bending of light (refraction). Texture only.
- **Close crew in leather and sheepskin filling a third of the screen:** big on screen, so every pixel of
  them runs the material shader. Fine with ≤ 3 lights and `ctx.flash`; watch texture sizes.
- **Breath fog, sparks, flak flashes:** cheap (few small particles).
- **Wide-lens look and soft focus** (all four): skip blur/depth of field (a full-screen pass for little gain).
  A wide camera angle (~75–80°) is free.

# SCOUT-001 — Lancaster reference pack: cockpit glazing, nose blister, rear turret (photos, drawings, sizes)

**For:** Scout (research, no code) · **Branch:** `scout/001-lancaster-reference` · Follow `AGENTS.md` ("Scout"
and "Privacy" sections).

## Why
Our cockpit, nose and rear turret are rough stand-ins. When they're built for real, the builder needs accurate,
specific pictures and sizes. The AI target pictures in `reference/target-frames/` set the mood but get the hardware
wrong (see `NOTES.md` there). Can run alongside SCOUT-002 and NEON-004 (no shared files).

## Your task
1. **Photos and drawings** saved to `reference/lancaster/` (JPG, ≤ 300 KB each, ~1200 px long side), named by
   subject (e.g. `cockpit-canopy-side.jpg`, `fn20-rear-turret-inside.jpg`). 20–35 images. Priority:
   - **Cockpit:** the canopy glazing from outside (side, front, top) and from inside: windscreen, side windows,
     blister windows; pilot's seat, flight engineer's fold-down seat and panel; the view forward and down into the nose.
   - **Nose:** the moulded perspex blister and its flat bomb-aiming panel; the bomb aimer's prone position and cushion;
     the **Mk XIV bombsight** sighting head (reflector glass, graticule); the front turret above.
   - **Rear turret (Frazer-Nash FN20 / FN120):** outside and inside; the four .303 Brownings and how they sit beside
     the gunner; the cut-away centre panel ("clear vision panel"); how the gunner got in; how cramped it was.
   - **Navigator and wireless operator stations**, main spar step, interior colours.
   - 2–3 **general arrangement drawings** (side, top, front) with scale.
   **Only freely usable images:** Crown Copyright expired (UK Ministry/IWM images from before 1957 are generally
   public domain; say so only if the page does), Wikimedia Commons under public domain / CC0 / CC-BY / CC-BY-SA,
   US Government works. No museum, auction or modern-restoration photos unless the page grants one of those licences;
   if a key view only exists under other terms, list its **link** in the dossier instead of saving it.
   One line per image in `reference/lancaster/SOURCES.md`: file, source page URL, author, licence as stated, what it shows.
2. **Dossier** `reference/lancaster-dossier.md` (under ~200 lines): for each area above, **real sizes in metres**
   (fuselage inside width and height at the cockpit, canopy length and height, blister diameter, turret inside width,
   gun spacing, seat heights, distances between crew positions along the fuselage), colours (interior paint,
   leather, instrument faces), and which picture shows it best. Note where sources disagree.
3. **Lighting at night**: what actually lit each position on a raid (instrument lighting colour and brightness,
   UV lamps, the navigator's curtained lamp, red or blue lights), each with a source.

## Allowed files
- `reference/lancaster/*` (new)
- `reference/lancaster-dossier.md` (new)

## Rules
- Every source must open; write "unverified" next to anything you couldn't check. Licence exactly as stated.
- No AI-generated images, no film or game stills, no modern replica photos presented as wartime.
- `node tools/check.mjs SCOUT-001` prints PASS, commit (`SCOUT-001: …`), push, ≤ 5 lines of notes.

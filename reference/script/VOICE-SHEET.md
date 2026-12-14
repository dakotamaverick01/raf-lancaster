# Voice sheet: the crew's lines (ElevenLabs, free plan)

For the owner. 35 lines, about 1,300 characters (the free plan gives 10,000 a month, so retakes are fine).
Order: design the 7 voices first, then make each line. The Wireless op has no lines.

## How
1. elevenlabs.io → **Voices → Create a voice → Voice Design**. Paste the description below, generate, pick the best of the previews, save it with the name shown (e.g. "Lanc Skipper").
2. **Text to Speech**: choose the voice, paste one line, generate. Try 2–3 takes and keep the one that sounds most natural. The *how* note is for your ear only: don't paste it (or, with the v3 model, you may put a short tag like `[quietly]` at the start).
3. Download as **MP3**, named exactly with the line id, e.g. `2a.mp3`. Clean and dry: no music or effects. The game adds the 1944 intercom crackle itself.
4. Put all files in one folder and send them to Claude (or drop them in the project). Claude trims, levels and places them.

Tip: if a voice sounds too modern or too posh, regenerate the design with "1940s" and "wartime" in the description.

## The 7 voices

**Skipper** (save as "Lanc Skipper")

> Pilot, 23. Young British man, clipped Home Counties officer accent (RP), clean mid-baritone, steady and understated under pressure, speaking over a 1940s aircraft intercom. Calm, quiet authority.

**Engineer** (save as "Lanc Engineer")

> Flight engineer, 27. Scottish man from Glasgow, gravelly lower-mid voice, dry and matter-of-fact, calm and practical.

**Nav** (save as "Lanc Nav")

> Navigator, 22. Canadian man from Ontario, clear flat North American tenor, brisk and precise.

**Bomb aimer** (save as "Lanc Bomb aimer")

> Bomb aimer, 24. Australian man from Melbourne, relaxed baritone with a slight nasal tone, rhythmic and laser-focused.

**Mid-upper** (save as "Lanc Mid-upper")

> Gunner, 19. Young English man from Yorkshire, broad Yorkshire accent, youthful tenor-baritone, tight-voiced and edgy.

**Rear gunner** (save as "Lanc Rear gunner")

> Rear gunner, 21. East London (Cockney) man, slightly raspy mid-range voice, dark humour, watchful and deadpan.

**Master Bomber** (save as "Lanc Master Bomber")

> Senior RAF officer, 30. New Zealand accent softened by years in the RAF, resonant clipped baritone, authoritative and unflappable, slow and deliberate.

## The lines

| id | who | line | how |
| --- | --- | --- | --- |
| 2a | Nav | Nav to skipper. Eight minutes to target. Steer one-one-five. | calm, routine, reading off his chart |
| 2b | Skipper | One-one-five. Thanks, Nav. | easy, relaxed |
| 2c | Engineer | She’s running sweet, skip. Fuel’s fine. | dry, contented |
| 2d | Skipper | Gunners, eyes open. They’ll be waiting for us on the way in. | firmer, a warning without drama |
| 2e | Mid-upper | Mid-upper, OK. | short, alert |
| 2f | Rear gunner | Rear gunner, OK. | short, a bit flat |
| 3a | Engineer | Starting Window, skip. | matter-of-fact |
| 3b | Skipper | OK. | clipped |
| 3c | Rear gunner | All quiet back here, skip. Bloody cold, though. | dry joke through chattering teeth |
| 3d | Skipper | Keep that turret moving. | firm, not unkind |
| 4a | Master Bomber | Hello Mainforce, Mainforce. Kingfisher here. Bomb the greens. Bomb the green markers. Reds are overshooting. Ignore the reds. | commanding, slow and deliberate, repeating for clarity |
| 4b | Skipper | Hear that, bomb aimer? Greens. | tight, focused |
| 4c | Bomb aimer | Greens. Got it, skip. | quick, steady |
| 5a | Engineer | Christ. Somebody’s coned, skip. Ahead, port side. | shocked, half under his breath, then urgent |
| 5b | Skipper | Don’t look at the lights, you’ll lose your night eyes. | hard, controlled, cutting him off |
| 5c | Mid-upper | He’s hit... he’s going down. Come on, get out. Get out. | strained, rising, pleading at the end |
| 5d | Mid-upper | One chute... two... | quiet, counting, hoping |
| 5e | Nav | Nav. Logging it. Lancaster down over the target. | flat, professional, a little numb |
| 6a | Bomb aimer | Bomb aimer to skipper. I’ve got the greens. Bomb doors open. | calm, precise |
| 6b | Skipper | Bomb doors open. | echoing it back, flat |
| 6c | Bomb aimer | Selector switches on. Running up. | quiet, concentrating |
| 7a | Bomb aimer | Left, left... steady. Left, left... steady. | slow rhythm, almost hypnotic, low |
| 7b | Bomb aimer | Right... steady... steady. | slow, very calm |
| 7c | Skipper | Come on. Come on. | through his teeth, barely audible |
| 7d | Bomb aimer | Steady... steady... steady... | drawn out, dead calm |
| 8a | Bomb aimer | Bombs gone! | sharp, sudden release, louder |
| 9a | Bomb aimer | Hold her steady, skip. Camera’s running. | urgent but controlled |
| 9b | Skipper | Holding. | tense, one word |
| 9c | Bomb aimer | Photo taken. | relieved, quick |
| 9d | Skipper | Bomb doors closed. | brisk |
| 9e | Engineer | Bay’s clear, skip. No hang-ups. | matter-of-fact, relieved |
| 9f | Skipper | Right. Let’s go home. | tired, quiet |
| 10a | Rear gunner | Rear gunner to skipper. You should see it back here, skip. The whole place is alight. | awed, quiet, almost to himself |
| 10b | Skipper | Eyes on the sky, rear gunner. It’s not over yet. | gentle but firm |
| 10c | Rear gunner | ...Rear gunner, OK. | subdued, after a pause |

Source of truth for timing: `src/scene/run-script.js` (same ids). End card credit required on the free plan: "Voices: elevenlabs.io".

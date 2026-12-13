# Meshy hero props (owner runs Meshy; Claude fits them into the scene)

Why: Neon's Blender scripts got the cockpit's layout and cost right but read as FS98. Hero props from Meshy carry
real detail in their textures. Claude does the fitting (scale, placement, phone trim, lighting), so no Neon use.

## How (per prop, ~5 min each)
1. **Reference image.** Gemini app → paste the image prompt below. Want: the object alone, centred, plain mid-grey
   background, soft even light, three-quarter view, whole object in frame. Re-roll until the shape is right.
2. **Meshy → Image to 3D**, upload it. Settings: PBR textures **on**, target polycount **low (≈10–30k)**,
   symmetry **auto**, texture prompt below. Pick the best of the previews, refine textures if offered.
3. **Download GLB** and send it to Claude in the thread (or put it in the project files). Name it as below.

Only real WWII British kit, no markings or text you can read, no modern parts.

## Cockpit (first)
| File | Gemini image prompt (object only, plain grey background) | Meshy texture prompt |
| --- | --- | --- |
| `yoke.glb` | WWII Avro Lancaster pilot's control column: a spectacle-style half-wheel yoke with two black bakelite handgrips and a brake lever, on a short column, worn black paint with bare metal on the edges | worn matt black paint, chipped to steel on edges, black bakelite grips |
| `throttles.glb` | WWII Avro Lancaster throttle quadrant: four throttle levers and four propeller pitch levers with ball knobs, in a curved metal quadrant box with friction wheel, worn black paint | worn black enamel, aluminium lever shafts, scuffed |
| `panel.glb` | WWII Avro Lancaster pilot's main instrument panel seen straight on, slightly from the right: matt black metal panel with the blind-flying panel of six instruments, engine rpm and boost gauges in rows, toggle switches, small brass placards, rivets, on rubber shock mounts | matt black crackle paint, glass-fronted gauges with cream needles and numerals, brass placards |
| `pilot-seat.glb` | WWII Avro Lancaster pilot's seat: steel bucket seat with a tall armour-plate back, khaki canvas cushion, lap and shoulder harness straps hanging loose | dark green-black painted steel, faded khaki canvas, worn leather straps |
| `engineer-panel.glb` | WWII Avro Lancaster flight engineer's panel on the right fuselage wall: fuel gauges, oil pressure and temperature gauges, fuel cock levers, switches, on a black panel | matt black, cream-faced gauges, red and yellow lever knobs |

## Nose and turret (after the cockpit works)
| File | Gemini image prompt | Meshy texture prompt |
| --- | --- | --- |
| `mk14-sight.glb` | WWII RAF Mk XIV bombsight sighting head: a compact grey-black box on a short column with a tilted rectangular glass reflector plate on top | dark grey paint, worn edges, clear glass |
| `browning-303.glb` | Single WWII Browning .303 Mk II aircraft machine gun with perforated barrel jacket and an ammunition feed chute on the side | blued and parkerised steel, oil sheen, brass link belt |
| `fn20-seat.glb` | WWII Frazer-Nash FN20 rear turret gunner's seat with the twin spade-grip control handles in front of it | black paint, worn bakelite, steel |

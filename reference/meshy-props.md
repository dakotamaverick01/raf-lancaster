# Meshy hero props (owner runs Meshy; Claude fits them into the scene)

Why: Neon's Blender scripts got the cockpit's layout and cost right but read as FS98. Hero props from Meshy carry
real detail in their textures. Claude does the fitting (scale, placement, phone trim, lighting), so no Neon use.

## How (per prop, one Gemini image, one Meshy run)
1. **Gemini app:** paste the prop's line from the tables below **followed by the style block**. If you have a real
   photo of the part, attach it and start with "Recreate exactly this ..." (that's how the yoke worked first time).
2. **Meshy → Image to 3D**, upload Gemini's picture. PBR **on**, texture from the image (no texture prompt needed),
   polycount **≈ 15–20k**, symmetry **auto** (turn it **off** if a one-sided part, like a lever, gets mirrored).
3. **Download GLB**, send it to Claude in the thread.

**Style block** (paste after every prop line, unchanged):

`Studio product photograph of a real surviving museum artefact, one single object standing alone, centred, the whole object in frame with a little space around it, on a plain seamless mid-grey backdrop, soft even studio light with no hard shadows, three-quarter view from the front left and slightly above so the depth and the sides are visible. Worn matt black paint chipped through to bare steel and aluminium on edges and handles, small dents and scuffs, real screws and rivets. No other objects, no people, no hands, no text, no labels, no logos, no watermark.`

## Cockpit (first)
| File | Prop line for Gemini (then the style block) |
| --- | --- |
| `yoke.glb` | **Done by the owner** (real photo → Gemini → Meshy, 13 Dec). |
| `throttles.glb` | WWII Avro Lancaster throttle quadrant: four throttle levers and four propeller pitch levers with ball knobs, in a curved metal quadrant box with friction wheel, worn black paint. |
| `panel.glb` | WWII Avro Lancaster pilot's main instrument panel (for this one say "seen straight on" instead of three-quarter): matt black metal panel with the blind-flying panel of six instruments, engine rpm and boost gauges in rows, toggle switches, small brass placards, rivets, on rubber shock mounts; gauge faces with numerals and needles are fine. |
| `pilot-seat.glb` | WWII Avro Lancaster pilot's seat: steel bucket seat with a tall armour-plate back, khaki canvas cushion, lap and shoulder harness straps hanging loose. |
| `engineer-panel.glb` | WWII Avro Lancaster flight engineer's panel on the right fuselage wall: fuel gauges, oil pressure and temperature gauges, fuel cock levers, switches, on a black panel. |

## Around the cockpit (owner chose 13 Dec: Claude kit + these 6)
Remesh to **≈ 20k triangles** before downloading (Meshy website in Safari: Request Desktop Website), so the file uploads.
For the two marked *green*, replace "Worn matt black paint" in the style block with "Worn RAF grey-green interior paint".
| File | Prop line for Gemini (then the style block) |
| --- | --- |
| `radio-stack.glb` | WWII RAF bomber wireless operator's radio set: a T1154 transmitter (black box with large coloured tuning knobs in red, blue and yellow, two meters) stacked on top of an R1155 receiver (black box with a big semicircular cream tuning dial and switches), on a metal shelf. |
| `nav-table.glb` (*green*) | WWII Avro Lancaster navigator's station: a small fold-down chart table with a sloped wooden top and metal frame, a bendable lamp on a stalk at the back, a pencil tray, and the navigator's small folding seat in front. No chart text. |
| `gee-box.glb` | WWII RAF Gee navigation receiver indicator: a black metal box with a round green radar screen in front, knobs and switches around it, cable sockets on the side. |
| `oxygen-bottles.glb` | Three WWII aircraft oxygen cylinders lying side by side in a metal rack with strap clamps, black paint with white bands, connected by thin copper pipes to a small valve block. |
| `crew-panel.glb` | WWII RAF bomber crew station wall panel: an oxygen regulator with a round dial and a ribbed rubber hose, an intercom socket box with a cable, a small switch box, all on one flat bracket plate. |
| `fuse-panel.glb` (*green*) | WWII aircraft fuselage wall electrical junction box with a hinged lid, rows of fuses and terminal blocks, bundles of cables and conduit coming out of the top and bottom. |

## Nose and turret (after the cockpit works)
| File | Prop line for Gemini (then the style block) |
| --- | --- |
| `mk14-sight.glb` | WWII RAF Mk XIV bombsight sighting head: a compact grey-black box on a short column with a tilted rectangular glass reflector plate on top. |
| `browning-303.glb` | Single WWII Browning .303 Mk II aircraft machine gun with perforated barrel jacket and an ammunition feed chute on the side. |
| `fn20-seat.glb` | WWII Frazer-Nash FN20 rear turret gunner's seat with the twin spade-grip control handles in front of it. |

## Crew (to replace the Whiskey 7 paratroopers; Claude re-rigs them with the Whiskey 7 Meshy pipeline)
Meshy: Image to 3D, **A-pose**, remesh to **≈ 50k**, 2K textures, so the file stays under 30 MB. Faces mostly hidden by mask and goggles on purpose.
**Figure style block** (paste after each line instead of the prop style block):
`Full-body studio photograph of one man standing in an A-pose: arms straight and held out about 30 degrees from the body, palms facing in, facing the camera, feet shoulder-width apart, whole body in frame, plain seamless mid-grey backdrop, soft even studio light, realistic worn wartime kit. No props, no other people, no text, no badges with writing, no logos, no watermark.`
| File | Figure line for Gemini (then the figure style block) |
| --- | --- |
| `crew-pilot.glb` | RAF Bomber Command pilot, 1944: brown leather Type C flying helmet with round earphone covers, rubber oxygen mask clipped on and covering the lower face, flying goggles pushed up on the helmet, sheepskin Irvin jacket with the fleece collar turned up, khaki battledress trousers, black 1941-pattern fleece-lined flying boots, parachute harness straps over the jacket, leather gauntlets. |
| `crew-navigator.glb` | RAF Bomber Command navigator, 1944: brown leather flying helmet, oxygen mask hanging unclipped on one side, blue-grey RAF battledress blouse with sergeant's chevrons, yellow inflatable Mae West life vest over it, parachute harness, black flying boots, no gloves. |
| `crew-gunner.glb` | RAF Bomber Command air gunner, 1944: bulky one-piece electrically heated flying suit in khaki-yellow canvas with zips and cable plug, brown leather flying helmet, oxygen mask clipped on, goggles over the eyes, Mae West life vest, parachute harness, black flying boots, heavy leather gauntlets. |

# NEON-003 Self-Check

## Done when
- [✓] The video reads as a burning industrial town at night from straight above, and loops without a visible jump.
  - Shown in `blender-frame.jpg` (1536×1536, moody WWII blackout: river, 4 bridges, rail yard, oil tanks, factory blocks, ~26 burning blocks, red/green Pathfinder target markers, white incendiary sparkles, drifting warm-underlit smoke, smooth outer blackout vignette).
  - Shown in `loop-seam.jpg` (last frame and first frame side by side — periodic integer-frequency cycles, no visible jump).
- [✓] It plays in the browser on a plane, starting on the tap, with no console errors.
  - Shown in `video-test.jpg` (844×390 sideways phone viewport, temporary local `main.js` import, fuselage hidden only for the look-down test capture; restored `src/main.js` before committing).
  - Verified live in headless Chrome: `videoReadyState: 4`, `videoPaused: false`, `videoWidth: 1536`, `videoHeight: 1536`, `muted: true`, `loop: true`, `playsInline: true`, `groundMode: 'video'`, `flashWarmStr` sampled live (~0.40–0.41). Only console 404 was `favicon.ico` (no JS/page errors).
- [✓] `node tools/check.mjs NEON-003` prints PASS, `review/NEON-003/SELF-CHECK.md` saved, branch pushed, ≤ 5 lines of notes including Blender render time.

## Budget check
| Item | Budget | Actual | Status |
| --- | --- | --- | --- |
| Ground draw calls | 1 | 1 (`PlaneGeometry(4800, 4800, 1, 1)` at `y = -5500`) | ✓ |
| Ground textures | 1 (the video) | 1 (`THREE.VideoTexture`) | ✓ |
| Live lights added | 0 | 0 (`MeshBasicMaterial`) | ✓ |
| Video (`assets/video/city-loop.mp4`) | ≤ 8 MB | 2.44 MB (`h264`, `yuv420p`, `1536×1536`, `24 fps`, `480 frames`, `20.0 s`) | ✓ |
| Poster JPG (`assets/video/city-poster.jpg`) | ≤ 300 KB | 153.3 KB | ✓ |
| JS module (`src/scene/bomb-ground-video.js`) | ≤ 15 KB | 5.6 KB | ✓ |
| Review JPGs (`review/NEON-003/*.jpg`) | ≤ 300 KB each | `blender-frame.jpg` 154 KB, `loop-seam.jpg` 61 KB, `video-test.jpg` 39 KB | ✓ |

## Render timing
- Total `tools/blender/city_video.py` runtime (Blender 4.0.2 Cycles CPU + ffmpeg H.264 encode): **346.2 s**
  - Stage A (3D city base, 1536×1536, 12 spp): 68.1 s
  - Stage B (10 transparent Cycles overlay layers): 17.8 s
  - Stage C (ffmpeg 480-frame seamless composite + encode): 260.2 s

## Wiring note for Claude (main.js / renderer.js)
- In `src/main.js`, swap the ground module based on `?ground=video`:
  ```js
  import * as bombGroundVideo from './scene/bomb-ground-video.js';
  // when q.get('ground') === 'video', register ['bomb-ground-video', bombGroundVideo] instead of NEON-002's bomb-ground.js
  ```
- `src/core/renderer.js` currently sets `camera.far = 4000`, which clips a ground plane at `y = -5500`. `bomb-ground-video.js` raises `camera.far` to `18000` when needed so it works immediately; consider raising `far` in `renderer.js` for both ground modes.
- Note: `bomb-ground-video.js` samples a 16×16 canvas at 4 Hz to drive `ctx.flash.warmStrength` when `!ctx.flashControlled`, so NEON-002's sky module cleanly takes priority when active.

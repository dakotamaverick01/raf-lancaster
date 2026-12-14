// Raid script control panel (ctx.raid) and far-town horizon stand-in (NEON-011 / NEON-011b).
// Owns ctx.raidRoot (moved/rotated around the aircraft at world origin) so ground, fires,
// smoke, markers, incendiaries, searchlights, flak and tracers move as one town.
// Beyond ~3.1 km, a 2-draw half-res GLOW_LAYER stand-in (flat 8:1 horizon fire band + distant
// searchlights) cross-fades smoothly over ~1.2 km so the town is visible from 12 km out with zero pop.
import * as THREE from 'three';
import { GLOW_LAYER, setGlowAdditive } from '../core/glow.js';

const GROUND_Y = -950;
const WORKS_X = 20;
const WORKS_Z = -920;
const PROXY_DIST = 3200;
const FADE_NEAR = 3600;   // Claude 14 Dec: the band hung over the real town as a bright bar at 4 km
const FADE_FAR = 5600;
const CONE_DURATION = 26;

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

const FAR_GLOW_VS = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

const FAR_GLOW_FS = /* glsl */ `
uniform float uTime;
uniform float uFade;
uniform float uLevel;
varying vec2 vUv;

void main() {
  float x = (vUv.x - 0.5) * 2.0;
  float y = vUv.y;

  // Wide, low, flat horizontal band hugging the horizon (no round dome).
  // Soft taper at left/right edges, brightest along its lower horizon strip, fading up into lit smoke.
  float edgeX = smoothstep(1.0, 0.22, abs(x));
  float horizLine = exp(-pow((y - 0.20) * 6.8, 2.0)) * smoothstep(0.0, 0.14, y);
  float lowBand = smoothstep(0.02, 0.18, y) * pow(clamp(1.0 - max(0.0, y - 0.18) / 0.82, 0.0, 1.0), 2.1);

  // Subtle horizontal fire-district irregularity along the horizon (no circular blobs).
  float undul = 0.78 + 0.14 * sin(x * 7.5 + 0.6) + 0.08 * cos(x * 15.0 - uTime * 1.4);
  float flick = 0.90 + 0.10 * sin(uTime * 2.2 + x * 11.0) * cos(uTime * 1.3 - x * 6.0);
  float smoke = 0.82 + 0.18 * sin(x * 14.0 + uTime * 0.35) * cos(y * 7.0 - uTime * 0.45);

  float lineI = horizLine * edgeX * undul * flick;
  float hazeI = lowBand * edgeX * (0.72 + 0.28 * undul) * smoke;

  // Deep crimson lit smoke above, dull-to-bright fire orange hugging the horizon line.
  vec3 crimson = vec3(1.15, 0.16, 0.018);
  vec3 orange  = vec3(2.85, 0.72, 0.075);
  vec3 ember   = vec3(3.40, 1.35, 0.24);

  vec3 col = crimson * (hazeI * 0.75) + orange * (lineI * 1.05) + ember * (lineI * lineI * 0.42);
  // Clearly readable at 12 km (level 0.15) without blowing out to white at 5 km (level 0.6).
  col *= uFade * (0.62 + 0.22 * uLevel);   // Claude 14 Dec: duller, it read as a neon tube

  if (col.r + col.g + col.b < 0.002) discard;
  gl_FragColor = vec4(col, 0.0);
}`;

const FAR_BEAMS_VS = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

const FAR_BEAMS_FS = /* glsl */ `
uniform float uTime;
uniform float uFade;
uniform float uLevel;
varying vec2 vUv;

void main() {
  float x = (vUv.x - 0.5) * 2.0;
  float y = vUv.y;
  float vFade = smoothstep(0.0, 0.06, y) * smoothstep(1.0, 0.14, y) * pow(max(0.0, 1.0 - y), 0.52);
  float edgeX = smoothstep(1.0, 0.78, abs(x));
  if (vFade * edgeX < 0.002) discard;

  vec3 sum = vec3(0.0);
  float spd = 0.14 + 0.22 * uLevel;
  for (int i = 0; i < 12; i++) {
    float fi = float(i);
    // At level 0.15, ~4 lazy beams stand up; at 0.6, ~9 beams; at 1.0, all 12.
    float vis = smoothstep(fi * 0.075 - 0.18, fi * 0.075 + 0.02, uLevel);
    if (vis < 0.005) continue;

    float seed = fract(sin(fi * 78.233 + 12.9898) * 43758.5453);
    float bx = mix(-0.62, 0.62, fract(fi * 0.381966 + 0.17));
    float sway = sin(uTime * (spd * (0.7 + 0.6 * seed)) + fi * 1.93) * (0.24 + 0.28 * uLevel);
    float tilt = (bx * 0.38) + (seed - 0.5) * 0.44 + sway;

    float cx = bx + tilt * y;
    float halfW = mix(0.008, 0.036, y);
    float d = abs(x - cx) / halfW;
    if (d > 2.8) continue;

    float beam = exp(-d * d * 2.5) * vFade;
    float src = exp(-pow((x - bx) * 42.0, 2.0) - pow((y - 0.035) * 28.0, 2.0)) * 0.75;
    float isMaster = i == 0 ? 1.0 : 0.0;
    vec3 bCol = mix(vec3(0.68, 0.92, 1.48), vec3(1.05, 1.28, 1.80), isMaster);
    sum += bCol * ((beam * (0.56 + 0.36 * isMaster) + src) * vis);
  }

  vec3 col = sum * edgeX * uFade * (0.88 + 0.55 * uLevel);
  if (col.r + col.g + col.b < 0.002) discard;
  gl_FragColor = vec4(col, 0.0);
}`;

export function create(ctx) {
  const raidRoot = new THREE.Group();
  raidRoot.name = 'raidRoot';
  ctx.scene.add(raidRoot);
  ctx.raidRoot = raidRoot;

  let travel = 0;
  let turn = 0;
  let level = 1;

  const coneState = {
    active: false,
    t: 0,
    done: false,
    hitPending: false,
  };

  // Internal hook registry so bomb-* modules register cue handlers cleanly.
  const hooks = {
    markers: null,
    cone: null,
    closeBurst: null,
    photoflash: null,
  };

  function syncRootTransform() {
    raidRoot.rotation.y = -turn;
    raidRoot.position.set(Math.sin(turn) * travel, 0, -Math.cos(turn) * travel);
  }

  // Far town stand-in: 2 glow cards on half-res GLOW_LAYER, hidden when travel is close (0 draws at travel=0).
  const farGroup = new THREE.Group();
  farGroup.name = 'farTownStandin';
  farGroup.visible = false;
  ctx.scene.add(farGroup);

  const farGlowMat = setGlowAdditive(new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 }, uFade: { value: 0 }, uLevel: { value: 1 } },
    vertexShader: FAR_GLOW_VS,
    fragmentShader: FAR_GLOW_FS,
    side: THREE.DoubleSide,
    depthTest: true,
    fog: false,
  }));
  const farGlowMesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), farGlowMat);
  farGlowMesh.name = 'farTownGlow';
  farGlowMesh.layers.set(GLOW_LAYER);
  farGlowMesh.frustumCulled = false;
  farGlowMesh.renderOrder = -6;
  farGroup.add(farGlowMesh);

  const farBeamsMat = setGlowAdditive(new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 }, uFade: { value: 0 }, uLevel: { value: 1 } },
    vertexShader: FAR_BEAMS_VS,
    fragmentShader: FAR_BEAMS_FS,
    side: THREE.DoubleSide,
    depthTest: true,
    fog: false,
  }));
  const farBeamsMesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), farBeamsMat);
  farBeamsMesh.name = 'farTownBeams';
  farBeamsMesh.layers.set(GLOW_LAYER);
  farBeamsMesh.frustumCulled = false;
  farBeamsMesh.renderOrder = -5;
  farGroup.add(farBeamsMesh);

  const raid = {
    scripted: false,
    get travel() { return travel; },
    get turn() { return turn; },
    get level() { return level; },
    _cone: coneState,
    _hooks: hooks,

    setTravel(metres) {
      travel = Number.isFinite(metres) ? metres : 0;
      syncRootTransform();
    },
    setTurn(radians) {
      turn = Number.isFinite(radians) ? radians : 0;
      syncRootTransform();
    },
    setLevel(v) {
      level = clamp(Number.isFinite(v) ? v : 1, 0, 1);
    },
    markers(colour) {
      hooks.markers?.(colour === 'green' ? 'green' : 'red');
    },
    cone() {
      coneState.active = true;
      coneState.t = 0;
      coneState.done = false;
      coneState.hitPending = true;
      hooks.cone?.();
    },
    closeBurst(side) {
      hooks.closeBurst?.(side || 'left');
    },
    photoflash() {
      hooks.photoflash?.();
    },
  };
  ctx.raid = raid;

  // Test switch: ?raidtest=<travel>,<level>[,cone|markers]
  let testAction = null;
  let testElapsed = 0;
  let testStage = 0;
  const rawTest = ctx.raidTest ?? new URLSearchParams(location.search).get('raidtest');
  if (rawTest) {
    const parts = rawTest.split(',').map((s) => s.trim());
    const tVal = parseFloat(parts[0]);
    const lVal = parseFloat(parts[1]);
    raid.scripted = true;
    if (Number.isFinite(tVal)) raid.setTravel(tVal);
    if (Number.isFinite(lVal)) raid.setLevel(lVal);
    if (parts[2] === 'cone' || parts[2] === 'markers') testAction = parts[2];
  }

  function updateFarStandin(t) {
    // True world position of the town centre (Works aiming point) under raidRoot's transform.
    const c = Math.cos(turn), s = Math.sin(turn);
    const localZ = WORKS_Z - travel;
    const wx = WORKS_X * c - localZ * s;
    const wy = GROUND_Y;
    const wz = WORKS_X * s + localZ * c;
    const dist = Math.hypot(wx, wy, wz);

    // The nose looks down at the real town, so there the band would hang over it (owner 14 Dec: "something wrong
    // with the lights and fires on the way in"): it sits too high for the nose's down-look, so the nose never shows it.
    const fade = ctx.view === 'nose' ? 0 : sstep(FADE_NEAR, FADE_FAR, dist);
    if (fade <= 0.002) {
      farGroup.visible = false;
      return;
    }

    farGroup.visible = true;
    const invD = 1 / Math.max(1, dist);
    const px = wx * invD * PROXY_DIST;
    const py = wy * invD * PROXY_DIST;
    const pz = wz * invD * PROXY_DIST;
    farGroup.position.set(px, py, pz);
    farGroup.lookAt(0, py, 0);

    // Flat ~8:1 horizon fire band hugging the apparent horizon line + tall searchlight beams rising above it.
    const scale = PROXY_DIST * invD;
    const glowW = 6400 * scale;
    const glowH = 1300 * scale;
    const horizLift = 1120 * scale;
    farGlowMesh.scale.set(glowW, glowH, 1);
    farGlowMesh.position.set(0, horizLift + glowH * 0.34, 0);

    const beamW = 6800 * scale;
    const beamH = 3800 * scale;
    farBeamsMesh.scale.set(beamW, beamH, 1);
    farBeamsMesh.position.set(0, horizLift + beamH * 0.46, 18);

    farGlowMat.uniforms.uTime.value = t;
    farGlowMat.uniforms.uFade.value = fade;
    farGlowMat.uniforms.uLevel.value = level;

    farBeamsMat.uniforms.uTime.value = t;
    farBeamsMat.uniforms.uFade.value = fade;
    farBeamsMat.uniforms.uLevel.value = level;
  }

  return {
    update(dt, t) {
      updateFarStandin(t);

      if (coneState.active) {
        coneState.t += dt;
        if (coneState.t >= CONE_DURATION) {
          coneState.active = false;
          coneState.done = true;
        }
      }

      if (testAction && ctx.started) {
        testElapsed += dt;
        if (testAction === 'cone' && testStage === 0 && testElapsed >= 2.0) {
          testStage = 1;
          raid.cone();
        } else if (testAction === 'markers') {
          if (testStage === 0 && testElapsed >= 2.0) {
            testStage = 1;
            raid.markers('red');
          } else if (testStage === 1 && testElapsed >= 5.0) {
            testStage = 2;
            raid.markers('green');
          }
        }
      }
    },
  };
}

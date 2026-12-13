// Stand-alone night burning industrial target (NEON-002).
// One ground shader (approach ported from Whiskey 7's outside-land-shader.js), ~400 instanced fire
// sprites (GLOW_LAYER, additive), and ~40 instanced tall smoke columns lit orange from below.
// Nothing else depends on this file so NEON-003 can swap in a video version alongside it.
import * as THREE from 'three';
import { GLOW_LAYER, setGlowAdditive } from '../core/glow.js';

export const GROUND_Y = -950;
const GROUND_SIZE = 3800;
const FIRE_BASE = 400;
const SMOKE_BASE = 40;
const SCROLL_SPEED = 14; // subtle forward-flight drift over the target

// Two major blazes in world XZ (visible from cockpit, nose, and rear).
const BLAZE_A = [-160, -760];
const BLAZE_B = [210, -1040];

function seeded(seed) {
  let s = seed | 0;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

const GROUND_VS = /* glsl */ `
varying vec3 vW;
void main() {
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vW = wp.xyz;
  gl_Position = projectionMatrix * viewMatrix * wp;
}`;

const GROUND_FS = /* glsl */ `
uniform float uTime;
uniform float uDrift;
varying vec3 vW;

float hash21(vec2 p) {
  p = fract(p * vec2(127.1, 311.7));
  p += dot(p, p + 34.53);
  return fract(p.x * p.y);
}
float vn(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
    mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
    u.y
  );
}
float fbm(vec2 p) {
  return vn(p) * 0.54 + vn(p * 2.07 + 11.3) * 0.28 + vn(p * 4.19 + 23.7) * 0.13;
}

void main() {
  vec2 g = vec2(vW.x, vW.z - uDrift);
  float dist = length(vW.xz);
  // Dark blackout countryside base
  vec3 col = vec3(0.008, 0.011, 0.016);

  // Target center slightly ahead-below so cockpit, nose and rear all see glowing districts.
  vec2 tc = g - vec2(0.0, -450.0);
  float cityMask = smoothstep(1380.0, 320.0, length(tc * vec2(0.95, 0.72)));

  // Winding dark industrial river catching faint fire reflection.
  float rX = sin(g.y * 0.0032 + 0.6) * 260.0 + sin(g.y * 0.0078) * 65.0 - 60.0;
  float river = 1.0 - smoothstep(26.0, 56.0, abs(g.x - rX));

  // Factory / city block lattice (strict blackout: dark roofs, zero street lights or lit windows).
  vec2 cell = floor(g / 78.0);
  vec2 lp = fract(g / 78.0) - 0.5;
  float cSeed = hash21(cell + 3.7);
  float bDist = max(abs(lp.x) - (0.28 + cSeed * 0.12), abs(lp.y) - (0.24 + hash21(cell + 9.1) * 0.14));
  float block = (1.0 - smoothstep(-0.02, 0.04, bDist)) * cityMask * (1.0 - river);

  // Subtle dark urban texture variation so silhouette reads against fire glow.
  float n1 = fbm(g * 0.0035);
  col += vec3(0.008, 0.009, 0.011) * block * (0.5 + 0.8 * n1);

  // Two major blazes + broad glowing industrial blocks.
  float dA = length(g - vec2(${BLAZE_A[0].toFixed(1)}, ${BLAZE_A[1].toFixed(1)}));
  float dB = length(g - vec2(${BLAZE_B[0].toFixed(1)}, ${BLAZE_B[1].toFixed(1)}));
  float blazeA = exp(-dA * dA / (155.0 * 155.0));
  float blazeB = exp(-dB * dB / (135.0 * 135.0));

  float flick = 0.82 + 0.24 * vn(g * 0.02 + vec2(uTime * 1.4, -uTime * 0.9));
  float burnBlock = block * smoothstep(0.50, 0.86, cSeed * 0.55 + n1 * 0.65);
  float emberZone = (burnBlock * (0.65 + 0.9 * cityMask) + (blazeA + blazeB) * 1.8) * flick;

  // Fine ember crevices within burning blocks
  float sub = vn(g * 0.09 + vec2(0.0, uTime * 0.4));
  float hot = pow(clamp(emberZone * (0.55 + 0.75 * sub), 0.0, 2.2), 1.4);

  vec3 crimson = vec3(0.95, 0.16, 0.02);
  vec3 orange  = vec3(2.8, 0.78, 0.09);
  vec3 core    = vec3(5.2, 2.8, 0.75);
  vec3 fireCol = mix(crimson, orange, smoothstep(0.15, 0.75, hot));
  fireCol = mix(fireCol, core, smoothstep(0.85, 1.8, hot));

  // Broad soot-tinted ambient glow pool spilled onto adjacent dark streets and roofs.
  float spill = (blazeA * 0.72 + blazeB * 0.62) * 0.65 + smoothstep(0.42, 0.9, n1) * cityMask * 0.22;
  col += vec3(0.42, 0.09, 0.015) * spill * (1.0 - river * 0.6);
  col += fireCol * clamp(hot * 0.92, 0.0, 2.6) * (1.0 - river * 0.85);

  // Dark river reflects warm amber sheen from nearby blazes.
  float rGlow = (exp(-dA * dA / (420.0 * 420.0)) + exp(-dB * dB / (380.0 * 380.0)) + cityMask * 0.32);
  col = mix(col, vec3(0.01, 0.014, 0.022) + vec3(0.32, 0.09, 0.02) * rGlow * flick, river);

  // Horizon fade into night haze so ground edge never shows.
  float hFade = smoothstep(1850.0, 950.0, dist);
  col = mix(vec3(0.008, 0.011, 0.018), col, hFade);

  gl_FragColor = vec4(col, 1.0);
}`;

const FIRE_VS = /* glsl */ `
attribute vec4 aP, aM;
uniform float uTime, uDrift;
varying vec2 vU;
varying vec3 vCol;
varying float vInt;
void main() {
  vU = uv;
  float phase = aM.x;
  float heat = aM.y;
  float sz = aP.w * (0.86 + 0.24 * sin(uTime * (3.2 + aM.z * 2.5) + phase));
  vec3 wp = vec3(aP.x, aP.y, aP.z + uDrift);
  // Wrap smoothly as the plane flies over the target.
  wp.z = mod(wp.z + 1700.0, 3400.0) - 1700.0;
  vec4 mv = modelViewMatrix * vec4(wp, 1.0);
  mv.xy += position.xy * sz;
  gl_Position = projectionMatrix * mv;

  float flick = 0.65 + 0.45 * sin(uTime * (4.1 + aM.z * 3.1) + phase) * cos(uTime * 1.9 + phase * 1.7);
  vec3 cLow = vec3(2.4, 0.42, 0.04);
  vec3 cHi  = vec3(4.6, 1.85, 0.38);
  vCol = mix(cLow, cHi, heat);
  vInt = flick * (0.45 + 0.85 * heat);
}`;

const FIRE_FS = /* glsl */ `
varying vec2 vU;
varying vec3 vCol;
varying float vInt;
void main() {
  vec2 d = (vU - 0.5) * 2.0;
  float r2 = dot(d, d);
  if (r2 >= 1.0) discard;
  float s = 1.0 - r2;
  float mask = s * s * (0.35 + 0.65 * exp(-r2 * 5.2));
  vec3 col = vCol * (mask * vInt);
  // Alpha 0 so GLOW_LAYER additive RGB doesn't overwrite normal-blended smoke alpha.
  gl_FragColor = vec4(col, 0.0);
}`;

const SMOKE_VS = /* glsl */ `
attribute vec4 aP, aM;
uniform float uTime, uDrift;
varying vec2 vU;
varying float vPhase, vHeat, vAlpha;
void main() {
  vU = uv;
  vPhase = aM.x;
  vHeat = aM.y;
  vAlpha = aM.z;
  vec3 wp = vec3(aP.x, aP.y, aP.z + uDrift);
  wp.z = mod(wp.z + 1700.0, 3400.0) - 1700.0;
  vec4 mv = modelViewMatrix * vec4(wp, 1.0);
  // Gently sway tall vertical smoke column.
  float sway = sin(uTime * 0.45 + vPhase) * 28.0 * uv.y;
  mv.x += position.x * aP.w + sway;
  mv.y += position.y * aM.w;
  gl_Position = projectionMatrix * mv;
}`;

const SMOKE_FS = /* glsl */ `
uniform float uTime;
varying vec2 vU;
varying float vPhase, vHeat, vAlpha;
void main() {
  float dx = (vU.x - 0.5) * 2.0;
  float h = vU.y;
  float wEnv = mix(0.42, 0.96, pow(h, 0.72));
  float billow = sin(h * 11.0 - uTime * 1.1 + vPhase) * 0.14 + sin(h * 21.0 - uTime * 1.8 + vPhase * 2.1) * 0.07;
  float rad = abs(dx + billow * (0.4 + h)) / wEnv;
  if (rad >= 1.0) discard;
  float side = smoothstep(1.0, 0.16, rad);
  float vert = smoothstep(0.0, 0.10, h) * smoothstep(1.0, 0.28, h);
  float a = side * vert * vAlpha;
  if (a < 0.005) discard;

  // Lit bright ember-orange from below, fading to sooty charcoal higher up.
  float lit = exp(-h * 3.1) * vHeat;
  vec3 soot = vec3(0.025, 0.022, 0.024);
  vec3 ember = vec3(1.15, 0.28, 0.045);
  vec3 col = mix(soot, ember, clamp(lit * (0.55 + 0.45 * side), 0.0, 1.0));
  gl_FragColor = vec4(col, a);
}`;

function makeQuadGeo(maxN) {
  const g = new THREE.InstancedBufferGeometry();
  g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]), 3));
  g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2));
  const aP = new THREE.InstancedBufferAttribute(new Float32Array(maxN * 4), 4);
  const aM = new THREE.InstancedBufferAttribute(new Float32Array(maxN * 4), 4);
  g.setAttribute('aP', aP);
  g.setAttribute('aM', aM);
  return { g, aP, aM };
}

export function create(ctx) {
  const load = ctx.load || 1;
  const fireCount = Math.max(20, Math.round(FIRE_BASE * load));
  const smokeCount = Math.max(4, Math.round(SMOKE_BASE * load));
  const rand = seeded(194402);

  ctx.ground = Object.freeze({ groundY: GROUND_Y, blazeA: BLAZE_A, blazeB: BLAZE_B });

  const root = new THREE.Group();
  root.name = 'bombGroundGroup';
  ctx.scene.add(root);

  // 1. Ground shader plane (1 draw call, sharp layer 0).
  const groundMat = new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 }, uDrift: { value: 0 } },
    vertexShader: GROUND_VS,
    fragmentShader: GROUND_FS,
    fog: false,
    depthWrite: true,
  });
  const groundGeo = new THREE.PlaneGeometry(GROUND_SIZE, GROUND_SIZE, 1, 1);
  groundGeo.rotateX(-Math.PI / 2);
  const groundMesh = new THREE.Mesh(groundGeo, groundMat);
  groundMesh.position.set(0, GROUND_Y, 0);
  groundMesh.name = 'targetGround';
  root.add(groundMesh);

  // 2. Instanced fire sprites (~400 * load, 1 draw call, GLOW_LAYER additive).
  const f = makeQuadGeo(fireCount);
  for (let i = 0; i < fireCount; i++) {
    const r = rand();
    let x, z, sz, heat;
    if (r < 0.22) {
      // Cluster around blaze A
      const ang = rand() * Math.PI * 2, d = Math.pow(rand(), 0.7) * 160;
      x = BLAZE_A[0] + Math.cos(ang) * d;
      z = BLAZE_A[1] + Math.sin(ang) * d;
      sz = 46 + rand() * 88;
      heat = 0.65 + rand() * 0.35;
    } else if (r < 0.42) {
      // Cluster around blaze B
      const ang = rand() * Math.PI * 2, d = Math.pow(rand(), 0.7) * 140;
      x = BLAZE_B[0] + Math.cos(ang) * d;
      z = BLAZE_B[1] + Math.sin(ang) * d;
      sz = 42 + rand() * 82;
      heat = 0.60 + rand() * 0.40;
    } else {
      // Scattered across the burning industrial target (visible fwd & aft)
      const ang = rand() * Math.PI * 2;
      const d = Math.pow(rand(), 0.65) * 1150;
      x = Math.cos(ang) * d;
      z = -420 + Math.sin(ang) * d * 1.15;
      sz = 24 + rand() * 58;
      heat = 0.15 + rand() * 0.65;
    }
    f.aP.setXYZW(i, x, GROUND_Y + sz * 0.22, z, sz);
    f.aM.setXYZW(i, rand() * Math.PI * 2, heat, rand(), 0);
  }
  f.g.instanceCount = fireCount;

  const fireMat = setGlowAdditive(new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 }, uDrift: { value: 0 } },
    vertexShader: FIRE_VS,
    fragmentShader: FIRE_FS,
    side: THREE.FrontSide,
    depthTest: true,
    fog: false,
  }));
  const fireMesh = new THREE.Mesh(f.g, fireMat);
  fireMesh.name = 'groundFires';
  fireMesh.frustumCulled = false;
  fireMesh.layers.set(GLOW_LAYER);
  fireMesh.renderOrder = -2;
  root.add(fireMesh);

  // 3. Instanced tall smoke columns (~40 * load, 1 draw call, GLOW_LAYER normal alpha).
  const s = makeQuadGeo(smokeCount);
  for (let i = 0; i < smokeCount; i++) {
    let x, z, w, h, heat, alpha;
    if (i < 6) {
      const bz = i < 3 ? BLAZE_A : BLAZE_B;
      x = bz[0] + (rand() - 0.5) * 110;
      z = bz[1] + (rand() - 0.5) * 110;
      w = 170 + rand() * 140;
      h = 520 + rand() * 260;
      heat = 0.85 + rand() * 0.25;
      alpha = 0.34;
    } else {
      const ang = rand() * Math.PI * 2, d = 120 + rand() * 980;
      x = Math.cos(ang) * d;
      z = -440 + Math.sin(ang) * d * 1.1;
      w = 110 + rand() * 145;
      h = 300 + rand() * 340;
      heat = 0.45 + rand() * 0.45;
      alpha = 0.18 + rand() * 0.12;
    }
    s.aP.setXYZW(i, x, GROUND_Y + h * 0.46, z, w);
    s.aM.setXYZW(i, rand() * Math.PI * 2, heat, alpha, h);
  }
  s.g.instanceCount = smokeCount;

  const smokeMat = new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 }, uDrift: { value: 0 } },
    vertexShader: SMOKE_VS,
    fragmentShader: SMOKE_FS,
    transparent: true,
    blending: THREE.NormalBlending,
    side: THREE.FrontSide,
    depthWrite: false,
    depthTest: true,
    fog: false,
  });
  const smokeMesh = new THREE.Mesh(s.g, smokeMat);
  smokeMesh.name = 'groundSmoke';
  smokeMesh.frustumCulled = false;
  smokeMesh.layers.set(GLOW_LAYER);
  smokeMesh.renderOrder = -3;
  root.add(smokeMesh);

  ctx.benchTargets.fires = fireMesh;
  ctx.benchTargets.smoke = smokeMesh;

  let drift = 0;
  return {
    update(dt, t) {
      drift = (drift + dt * SCROLL_SPEED) % 3400;
      groundMat.uniforms.uTime.value = t;
      groundMat.uniforms.uDrift.value = drift * 0.18;
      fireMat.uniforms.uTime.value = t;
      fireMat.uniforms.uDrift.value = drift;
      smokeMat.uniforms.uTime.value = t;
      smokeMat.uniforms.uDrift.value = drift;
    },
  };
}

// Night burning industrial target "Rudd" (NEON-008).
// Uses Blender-baked top-down ground-color.jpg (base night blackout) and ground-glow.jpg
// (3D firelight, shadows, BLAZE_A/BLAZE_B, incendiary carpets) in one ground shader (1 draw),
// plus instanced 3D fire sprites (GLOW_LAYER, additive) and tall smoke columns (GLOW_LAYER)
// placed on the glow map's bright spots at load and locked to ground drift.
import * as THREE from 'three';
import { GLOW_LAYER, setGlowAdditive } from '../core/glow.js';

export const GROUND_Y = -950;
const GROUND_SIZE = 3800;
const HALF_GROUND = GROUND_SIZE * 0.5;
const FIRE_BASE = 400;
const SMOKE_BASE = 40;
const SCROLL_SPEED = 10; // slow forward-flight drift over the target, shared by ground/fires/smoke

// Target Works aiming point and two major blazes in world XZ.
const WORKS_CENTER = [20, -920];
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
varying vec2 vLocalXZ;
varying float vWorldDist;
varying vec2 vUv;
void main() {
  vUv = uv;
  vLocalXZ = position.xz;
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorldDist = length(wp.xyz);
  gl_Position = projectionMatrix * viewMatrix * wp;
}`;

const GROUND_FS = /* glsl */ `
uniform sampler2D uColorMap;
uniform sampler2D uGlowMap;
uniform float uTime;
uniform float uDrift;
varying vec2 vLocalXZ;
varying float vWorldDist;
varying vec2 vUv;

void main() {
  // Drift UV along +v so painted town moves toward +Z in lockstep with 3D fire & smoke sprites.
  vec2 gUv = vec2(vUv.x, fract(vUv.y + uDrift / ${GROUND_SIZE.toFixed(1)}));
  float dist = length(vLocalXZ);

  // Decode sRGB ground-color.jpg to linear and keep blackout districts dark.
  vec3 base = pow(texture2D(uColorMap, gUv).rgb, vec3(2.2)) * 0.62;
  float glow = texture2D(uGlowMap, gUv).r;

  // Slow organic flicker driven by map coordinates and time.
  float flick = 0.85 + 0.15 * sin(uTime * 2.1 + gUv.x * 39.0 + gUv.y * 31.0)
                            * cos(uTime * 1.35 - gUv.x * 23.0 + gUv.y * 43.0);
  float g = clamp(glow * flick, 0.0, 1.25);

  // Map greyscale glow -> deep crimson spill -> fire orange -> hot yellow-white core/incendiaries.
  vec3 crimson = vec3(0.72, 0.095, 0.012);
  vec3 orange  = vec3(2.35, 0.56, 0.055);
  vec3 core    = vec3(4.10, 2.55, 1.05);

  vec3 fire = mix(vec3(0.0), crimson, smoothstep(0.025, 0.22, g));
  fire = mix(fire, orange, smoothstep(0.20, 0.58, g));
  fire = mix(fire, core, smoothstep(0.68, 0.98, g));

  vec3 col = base + fire * smoothstep(0.02, 0.12, g);

  // Soft edge + radial fade over outer ~600 m to true black so the 3.8 km square never shows hard edges.
  float edgeX = smoothstep(1900.0, 1300.0, abs(vLocalXZ.x));
  float edgeZ = smoothstep(1900.0, 1300.0, abs(vLocalXZ.y));
  float hFade = edgeX * edgeZ * smoothstep(1860.0, 1180.0, dist) * smoothstep(3950.0, 3150.0, vWorldDist);
  col *= hFade;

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
  wp.z = mod(wp.z + ${HALF_GROUND.toFixed(1)}, ${GROUND_SIZE.toFixed(1)}) - ${HALF_GROUND.toFixed(1)};
  vec4 mv = modelViewMatrix * vec4(wp, 1.0);
  float edgeFade = smoothstep(1860.0, 1260.0, length(wp.xz)) * smoothstep(1900.0, 1300.0, max(abs(wp.x), abs(wp.z)));
  float farFade = smoothstep(3950.0, 3150.0, length(mv.xyz)) * edgeFade;
  mv.xy += position.xy * sz;
  gl_Position = projectionMatrix * mv;

  float flick = 0.65 + 0.45 * sin(uTime * (4.1 + aM.z * 3.1) + phase) * cos(uTime * 1.9 + phase * 1.7);
  vec3 cLow = vec3(1.55, 0.24, 0.02);
  vec3 cHi  = vec3(2.95, 1.10, 0.20);
  vCol = mix(cLow, cHi, heat);
  vInt = flick * (0.24 + 0.46 * heat) * farFade;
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
  vec3 wp = vec3(aP.x, aP.y, aP.z + uDrift);
  wp.z = mod(wp.z + ${HALF_GROUND.toFixed(1)}, ${GROUND_SIZE.toFixed(1)}) - ${HALF_GROUND.toFixed(1)};
  vec4 mv = modelViewMatrix * vec4(wp, 1.0);
  float edgeFade = smoothstep(1860.0, 1260.0, length(wp.xz)) * smoothstep(1900.0, 1300.0, max(abs(wp.x), abs(wp.z)));
  vAlpha = aM.z * smoothstep(3950.0, 3150.0, length(mv.xyz)) * edgeFade;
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

  float lit = exp(-h * 3.1) * vHeat;
  vec3 soot = vec3(0.022, 0.020, 0.022);
  vec3 ember = vec3(1.10, 0.26, 0.042);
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

// Sample ground-glow.jpg once at load to place 3D fire sprites and smoke columns on painted bright spots.
function placeFromGlowMap(image, f, fireCount, s, smokeCount) {
  const S = 256;
  const cvs = document.createElement('canvas');
  cvs.width = S;
  cvs.height = S;
  const c2d = cvs.getContext('2d');
  c2d.drawImage(image, 0, 0, S, S);
  const data = c2d.getImageData(0, 0, S, S).data;

  const fireSpots = [];
  const smokeCandidates = [];
  let totalW = 0;

  for (let py = 0; py < S; py++) {
    const wz = ((py + 0.5) / S - 0.5) * GROUND_SIZE;
    for (let px = 0; px < S; px++) {
      const b = data[(py * S + px) * 4];
      if (b < 88) continue;
      const wx = ((px + 0.5) / S - 0.5) * GROUND_SIZE;
      const norm = b / 255;
      const w = norm * norm;
      totalW += w;
      fireSpots.push([wx, wz, norm, totalW]);
      if (b >= 150) smokeCandidates.push([wx, wz, norm]);
    }
  }
  if (!fireSpots.length) return;

  const rand = seeded(194408);
  // Weighted binary search into bright fire pixels
  for (let i = 0; i < fireCount; i++) {
    const target = rand() * totalW;
    let lo = 0, hi = fireSpots.length - 1;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (fireSpots[mid][3] < target) lo = mid + 1;
      else hi = mid;
    }
    const [bx, bz, norm] = fireSpots[lo];
    const x = bx + (rand() - 0.5) * 24;
    const z = bz + (rand() - 0.5) * 24;
    const sz = (12 + norm * 24) * (0.70 + rand() * 0.52);
    const heat = Math.min(1, 0.25 + norm * 0.75);
    f.aP.setXYZW(i, x, GROUND_Y + sz * 0.24, z, sz);
    f.aM.setXYZW(i, rand() * Math.PI * 2, heat, rand(), 0);
  }
  f.aP.needsUpdate = true;
  f.aM.needsUpdate = true;

  // Pick well-spaced bright fire cores for smoke columns (brightest first)
  smokeCandidates.sort((a, b) => b[2] - a[2]);
  const chosen = [];
  const minSepSq = 88 * 88;
  for (let i = 0; i < smokeCandidates.length && chosen.length < smokeCount; i++) {
    const c = smokeCandidates[i];
    let ok = true;
    for (let j = 0; j < chosen.length; j++) {
      const dx = c[0] - chosen[j][0];
      const dz = c[1] - chosen[j][1];
      if (dx * dx + dz * dz < minSepSq) { ok = false; break; }
    }
    if (ok) chosen.push(c);
  }

  for (let i = 0; i < smokeCount; i++) {
    const src = chosen.length ? chosen[i % chosen.length] : fireSpots[Math.floor(rand() * fireSpots.length)];
    const isMajor = i < 6;
    const x = src[0] + (rand() - 0.5) * (isMajor ? 65 : 40);
    const z = src[1] + (rand() - 0.5) * (isMajor ? 65 : 40);
    const w = isMajor ? 155 + rand() * 125 : 95 + rand() * 120;
    const h = isMajor ? 480 + rand() * 240 : 260 + rand() * 290;
    const heat = (isMajor ? 0.85 : 0.45) + rand() * 0.25;
    const alpha = isMajor ? 0.32 : 0.16 + rand() * 0.12;
    s.aP.setXYZW(i, x, GROUND_Y + h * 0.46, z, w);
    s.aM.setXYZW(i, rand() * Math.PI * 2, heat, alpha, h);
  }
  s.aP.needsUpdate = true;
  s.aM.needsUpdate = true;
}

export function create(ctx) {
  const load = ctx.load || 1;
  const fireCount = Math.max(20, Math.round(FIRE_BASE * load));
  const smokeCount = Math.max(4, Math.round(SMOKE_BASE * load));
  const rand = seeded(194402);

  ctx.ground = Object.freeze({
    groundY: GROUND_Y,
    blazeA: BLAZE_A,
    blazeB: BLAZE_B,
    worksCenter: WORKS_CENTER,
  });

  const root = new THREE.Group();
  root.name = 'bombGroundGroup';
  (ctx.raidRoot || ctx.scene).add(root);

  // 2. Instanced fire sprites (<= 400 * load, 1 draw call, GLOW_LAYER additive).
  const f = makeQuadGeo(fireCount);
  for (let i = 0; i < fireCount; i++) {
    const bz = i % 2 === 0 ? BLAZE_A : BLAZE_B;
    const ang = rand() * Math.PI * 2, d = Math.pow(rand(), 0.7) * 180;
    const sz = 22 + rand() * 44;
    f.aP.setXYZW(i, bz[0] + Math.cos(ang) * d, GROUND_Y + sz * 0.24, bz[1] + Math.sin(ang) * d, sz);
    f.aM.setXYZW(i, rand() * Math.PI * 2, 0.5 + rand() * 0.5, rand(), 0);
  }
  f.g.instanceCount = fireCount;

  // 3. Instanced tall smoke columns (<= 40 * load, 1 draw call, GLOW_LAYER normal alpha).
  const s = makeQuadGeo(smokeCount);
  for (let i = 0; i < smokeCount; i++) {
    const bz = i % 2 === 0 ? BLAZE_A : BLAZE_B;
    const w = 130 + rand() * 110, h = 340 + rand() * 260;
    s.aP.setXYZW(i, bz[0] + (rand() - 0.5) * 140, GROUND_Y + h * 0.46, bz[1] + (rand() - 0.5) * 140, w);
    s.aM.setXYZW(i, rand() * Math.PI * 2, 0.65, 0.24, h);
  }
  s.g.instanceCount = smokeCount;

  // 1. Baked ground maps + single ground shader plane (1 draw call, sharp layer 0).
  const loader = new THREE.TextureLoader();
  const colorTex = loader.load('assets/textures/ground/ground-color.jpg');
  colorTex.wrapS = THREE.ClampToEdgeWrapping;
  colorTex.wrapT = THREE.RepeatWrapping;
  colorTex.anisotropy = 4;

  const glowTex = loader.load('assets/textures/ground/ground-glow.jpg', (tex) => {
    if (tex.image) placeFromGlowMap(tex.image, f, fireCount, s, smokeCount);
  });
  glowTex.wrapS = THREE.ClampToEdgeWrapping;
  glowTex.wrapT = THREE.RepeatWrapping;
  glowTex.anisotropy = 4;

  const groundMat = new THREE.ShaderMaterial({
    uniforms: {
      uColorMap: { value: colorTex },
      uGlowMap: { value: glowTex },
      uTime: { value: 0 },
      uDrift: { value: 0 },
    },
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
      drift = ctx.raid?.scripted ? 0 : (drift + dt * SCROLL_SPEED) % GROUND_SIZE;
      groundMat.uniforms.uTime.value = t;
      groundMat.uniforms.uDrift.value = drift;
      fireMat.uniforms.uTime.value = t;
      fireMat.uniforms.uDrift.value = drift;
      smokeMat.uniforms.uTime.value = t;
      smokeMat.uniforms.uDrift.value = drift;
    },
  };
}

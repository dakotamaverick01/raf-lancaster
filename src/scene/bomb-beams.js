// Searchlight cones ported from Whiskey 7's flak-beams.js, scaled to 24 beams * ctx.load.
// Includes 1 bright blue-white master beam + a cone of 4 beams holding the coned bomber ahead.
// Cones render on GLOW_LAYER (half-res) with additive RGB (alpha 0); sharp source dots stay full-res.
import * as THREE from 'three';
import { GLOW_LAYER, setGlowAdditive } from '../core/glow.js';

const { abs, cos, hypot, max, pow, random, sin } = Math;
const BEAM_BASE = 24;
const BEAM_LEN = 1850;
const set4 = (a, i, x, y, z, w) => { i *= 4; a[i] = x; a[i + 1] = y; a[i + 2] = z; a[i + 3] = w; };
const sstep = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

function seeded(seed) {
  let s = seed | 0;
  return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
}

// aB: xyz = ground base, w = top radius
// aD: xyz = unit direction, w = length
// aM: x = intensity, y = noise phase, z = masterFlag (1=blue-white master), w = unused
const BEAM_VS = /* glsl */ `
attribute vec4 aB, aD, aM;
varying float vH, vFar;
varying vec3 vN, vV, vW, vWorld;
varying vec4 vM;
void main() {
  vH = position.y;
  vM = aM;
  vec3 u = normalize(aD.xyz);
  vec3 r = normalize(cross(abs(u.x) < 0.9 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 0.0, 1.0), u));
  vec3 f = cross(u, r);
  vec3 w = aB.xyz + r * (position.x * aB.w) + u * (position.y * aD.w) + f * (position.z * aB.w);
  vW = w;
  vec4 wp = modelMatrix * vec4(w, 1.0);
  vWorld = wp.xyz;
  vec2 rd = normalize(position.xz);
  vec3 n = normalize(vec3(rd.x * aD.w, -0.955 * aB.w, rd.y * aD.w));
  vec4 mv = viewMatrix * wp;
  vFar = smoothstep(3950.0, 3150.0, length(mv.xyz));
  vN = normalize(mat3(viewMatrix * modelMatrix) * normalize(r * n.x + u * n.y + f * n.z));
  vV = normalize(-mv.xyz);
  gl_Position = projectionMatrix * mv;
}`;

const BEAM_FS = /* glsl */ `
uniform float uT;
varying float vH, vFar;
varying vec3 vN, vV, vW, vWorld;
varying vec4 vM;

float hazeNoise(vec3 p, float t) {
  vec3 q = p * 0.0045 + vec3(0.0, -t * 0.14, -t * 0.25);
  float n1 = sin(q.x * 1.7 + sin(q.z * 1.3 + q.y * 0.9)) * cos(q.y * 1.5 - q.z * 1.1);
  float n2 = sin(q.x * 4.1 - q.y * 3.1 + q.z * 2.8) * 0.4;
  return clamp(0.5 + 0.30 * n1 + 0.16 * n2, 0.0, 1.0);
}

void main() {
  float nv = abs(dot(normalize(vN), normalize(vV)));
  float edge = pow(clamp(nv, 0.0, 1.0), 2.55) * (1.0 - 0.25 * pow(nv, 8.0));
  float heightFade = smoothstep(0.0, 0.03, vH) * smoothstep(1.0, 0.18, vH) * pow(max(0.0, 1.0 - vH), 0.72);
  float sourceBoost = 1.0 / (0.48 + vH * 1.85);
  float cabinClear = smoothstep(8.0, 26.0, length(vec3(vWorld.x, vWorld.y - 1.0, max(abs(vWorld.z) - 8.0, 0.0))));

  float nz = hazeNoise(vW, uT + vM.y);
  float haze = 0.56 + 0.72 * nz;

  float i = edge * heightFade * sourceBoost * cabinClear * haze * vM.x * vFar;
  if (i < 0.002) discard;

  vec3 normalCol = mix(vec3(0.42, 0.62, 1.08), vec3(0.92, 0.95, 1.12), pow(nv, 2.0));
  vec3 masterCol = mix(vec3(0.58, 0.84, 1.45), vec3(1.18, 1.28, 1.55), pow(nv, 1.8));
  vec3 col = mix(normalCol, masterCol, vM.z) * i;
  // Alpha 0 so GLOW_LAYER additive RGB doesn't overwrite normal-blended smoke alpha.
  gl_FragColor = vec4(col, 0.0);
}`;

const GLOW_VS = /* glsl */ `
attribute vec4 aP, aC;
varying vec2 vU;
varying vec4 vC;
void main() {
  vU = uv;
  vec4 m = modelViewMatrix * vec4(aP.xyz, 1.0);
  float farFade = smoothstep(3950.0, 3150.0, length(m.xyz));
  vC = vec4(aC.rgb, aC.a * farFade);
  m.xy += position.xy * aP.w;
  gl_Position = projectionMatrix * m;
}`;

const GLOW_FS = /* glsl */ `
varying vec2 vU;
varying vec4 vC;
void main() {
  vec2 d = (vU - 0.5) * 2.0;
  float r2 = dot(d, d);
  if (r2 >= 1.0) discard;
  float s = 1.0 - r2;
  float mask = s * s * (0.45 + 0.55 * exp(-r2 * 5.0));
  vec3 col = vC.rgb * (vC.a * mask);
  if (col.r + col.g + col.b < 0.002) discard;
  gl_FragColor = vec4(col, 1.0);
}`;

export function createBeams(root, ctx, GY) {
  const load = ctx.load || 1;
  const beamCount = Math.max(8, Math.round(BEAM_BASE * load));
  const rand = seeded(194404);

  // 1. Instanced soft volumetric cones (GLOW_LAYER half-res, 1 draw call).
  const cyl = new THREE.CylinderGeometry(1, 0.035, 1, 18, 1, true);
  cyl.translate(0, 0.5, 0);
  const bGeo = new THREE.InstancedBufferGeometry();
  bGeo.setIndex(cyl.getIndex());
  bGeo.setAttribute('position', cyl.getAttribute('position'));
  const bAttrs = {};
  for (const k of ['aB', 'aD', 'aM']) {
    const at = new THREE.InstancedBufferAttribute(new Float32Array(beamCount * 4), 4);
    at.setUsage(THREE.DynamicDrawUsage);
    bGeo.setAttribute(k, at);
    bAttrs[k] = at;
  }
  bGeo.instanceCount = beamCount;

  const bMat = setGlowAdditive(new THREE.ShaderMaterial({
    uniforms: { uT: { value: 0 } },
    vertexShader: BEAM_VS,
    fragmentShader: BEAM_FS,
    side: THREE.DoubleSide,
    depthTest: true,
    fog: false,
  }));
  const beamMesh = new THREE.Mesh(bGeo, bMat);
  beamMesh.name = 'searchlightCones';
  beamMesh.frustumCulled = false;
  beamMesh.layers.set(GLOW_LAYER);
  beamMesh.renderOrder = -4;

  // 2. Sharp projector source glows on the ground (full-res layer 0, 1 draw call).
  const gGeo = new THREE.InstancedBufferGeometry();
  gGeo.setIndex([0, 1, 2, 0, 2, 3]);
  gGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]), 3));
  gGeo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2));
  const gAttrs = {};
  for (const k of ['aP', 'aC']) {
    const at = new THREE.InstancedBufferAttribute(new Float32Array(beamCount * 4), 4);
    at.setUsage(THREE.DynamicDrawUsage);
    gGeo.setAttribute(k, at);
    gAttrs[k] = at;
  }
  gGeo.instanceCount = beamCount;

  const gMat = new THREE.ShaderMaterial({
    vertexShader: GLOW_VS,
    fragmentShader: GLOW_FS,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
    fog: false,
  });
  const glowMesh = new THREE.Mesh(gGeo, gMat);
  glowMesh.name = 'searchlightSources';
  glowMesh.frustumCulled = false;
  glowMesh.renderOrder = -3;

  const group = new THREE.Group();
  group.name = 'searchlightsGroup';
  group.add(beamMesh, glowMesh);
  root.add(group);

  // Build beam list:
  // 0 = blue-white master beam holding the coned bomber ahead
  // 1..4 = cone of 4 beams converged on the coned bomber
  // 5..N-1 = sweeping searchlight cones spread around ahead and behind (visible from cockpit, nose, rear)
  const coneOffsets = [
    [-210, -560],
    [195, -520],
    [-310, -280],
    [280, -260],
  ];
  const beams = Array.from({ length: beamCount }, (_, i) => {
    const isMaster = i === 0;
    const isCone = i >= 1 && i <= 4;
    let bx, bz;
    if (isMaster) {
      bx = 35; bz = -420;
    } else if (isCone) {
      bx = coneOffsets[i - 1][0];
      bz = coneOffsets[i - 1][1];
    } else {
      const side = i % 2 === 0 ? 1 : -1;
      const rear = i % 3 === 0;
      bx = side * (160 + rand() * 880);
      bz = rear ? (240 + rand() * 880) : (-120 - rand() * 1180);
    }
    return {
      isMaster,
      isCone,
      bx,
      bz,
      r: isMaster ? 52 : isCone ? 46 : (58 + rand() * 44),
      a: isMaster ? 0.34 : isCone ? 0.22 : (0.11 + rand() * 0.08),
      f1: 0.10 + rand() * 0.16,
      f2: 0.08 + rand() * 0.14,
      p1: i * 1.37 + rand() * 2.0,
      p2: i * 2.19 + rand() * 2.0,
    };
  });

  const conedFallback = { x: -24, y: 12, z: -210 };
  const bB = bAttrs.aB.array, bD = bAttrs.aD.array, bM = bAttrs.aM.array;
  const gP = gAttrs.aP.array, gC = gAttrs.aC.array;

  function update(dt, t) {
    bMat.uniforms.uT.value = t;
    const raid = ctx.raid;
    const scripted = !!raid?.scripted;
    const cone = raid?._cone;
    const coneActive = !!(scripted && cone?.active);
    const level = raid ? raid.level : 1;
    const travel = raid ? raid.travel : 0;
    const turn = raid ? raid.turn : 0;
    const ct = cos(turn), st = sin(turn);
    let activeCount = level >= 0.99 ? beamCount : Math.max(0, Math.round(beamCount * (0.12 + 0.88 * level)));
    if (coneActive && activeCount < 5) activeCount = Math.min(beamCount, 5);
    const ampMul = 0.55 + 0.45 * level;
    const spdMul = 0.45 + 0.55 * level;
    const target = ctx.conedBomber || conedFallback;
    // Transform coned bomber world position into raidRoot local space.
    const tlx = target.x * ct + target.z * st;
    const tly = target.y;
    const tlz = -target.x * st + target.z * ct + travel;
    let sweepHit = 0;

    for (let i = 0; i < activeCount; i++) {
      const b = beams[i];
      let bx = b.bx, bz = b.bz;
      let tx, ty, tz, len;
      const holdDefault = !scripted && (b.isMaster || b.isCone);
      const isConeBeam = coneActive && (b.isMaster || b.isCone);

      if (isConeBeam) {
        // Place searchlight bases beneath the bomber stream along the approach corridor.
        bx = tlx + (b.isMaster ? 55 : coneOffsets[i - 1][0]);
        bz = tlz + (b.isMaster ? -220 : coneOffsets[i - 1][1] + 240);
        const cTime = cone.t;
        const lockOn = b.isMaster
          ? sstep(0.0, 2.2, cTime)
          : sstep(1.9 + (i - 1) * 0.45, 2.8 + (i - 1) * 0.45, cTime);
        const release = 1 - sstep(21.0, 24.5, cTime);
        const w = lockOn * release;

        // Sweep position when unlocked -> converges smoothly onto the bomber when locked.
        const swX = bx + (b.isMaster ? 320 : sin(t * 0.35 + b.p1) * 420);
        const swY = 220 + sin(t * 0.25 + b.p2) * 120;
        const swZ = bz - 160 + cos(t * 0.28 + b.p1) * 320;
        const tgtX = tlx + (b.isCone ? sin(t * 0.9 + b.p1) * 6 : 0);
        const tgtY = tly + (b.isCone ? cos(t * 0.7 + b.p2) * 4 : 0);
        const tgtZ = tlz;

        tx = swX + (tgtX - swX) * w;
        ty = swY + (tgtY - swY) * w;
        tz = swZ + (tgtZ - swZ) * w;
        const vl = hypot(tx - bx, ty - GY, tz - bz) || 1;
        // Run well past the bomber (it sits ~60% up the beam) so the tip fade doesn't hide the cone at the plane.
        len = BEAM_LEN + (vl * 1.7 - BEAM_LEN) * w;
      } else if (holdDefault) {
        tx = target.x + (b.isCone ? sin(t * 0.9 + b.p1) * 8 : 0);
        ty = target.y + (b.isCone ? cos(t * 0.7 + b.p2) * 5 : 0);
        tz = target.z;
        len = hypot(tx - bx, ty - GY, tz - bz) * 1.24;
      } else {
        const ts = t * spdMul;
        tx = bx * 0.28 + sin(ts * b.f1 + b.p1) * 440;
        ty = 260 + sin(ts * b.f2 + b.p2) * 140;
        tz = bz * 0.38 + cos(ts * b.f2 + b.p1) * 420;
        len = BEAM_LEN;
      }

      const vx = tx - bx, vy = ty - GY, vz = tz - bz;
      const vl = hypot(vx, vy, vz) || 1;
      const dx = vx / vl, dy = vy / vl, dz = vz / vl;

      // Track closest sweeping beam to our cockpit (at local 0, 1.2, travel) for cold flash pulses.
      const tP = max(0, min(len, -bx * dx + (1.2 - GY) * dy + (travel - bz) * dz));
      const px = bx + dx * tP, py = GY + dy * tP, pz = bz + dz * tP;
      const dCockpit = hypot(px, py - 1.2, pz - travel);
      const hit = sstep(140, 22, dCockpit);
      if (hit > sweepHit) sweepHit = hit;

      const boost = isConeBeam ? max(ampMul, 1.05) : ampMul;
      set4(bB, i, bx, GY, bz, b.r);
      set4(bD, i, dx, dy, dz, len);
      set4(bM, i, b.a * boost, b.p1, b.isMaster ? 1 : 0, 0);

      set4(gP, i, bx, GY + 8, bz, b.isMaster ? 90 : 58);
      if (b.isMaster) set4(gC, i, 1.4, 1.9, 2.8, 1.5 * boost);
      else set4(gC, i, 0.95, 1.25, 1.85, (b.isCone ? 1.15 : 0.72) * boost);
    }

    bGeo.instanceCount = activeCount;
    gGeo.instanceCount = activeCount;
    if (activeCount > 0) {
      bAttrs.aB.needsUpdate = true;
      bAttrs.aD.needsUpdate = true;
      bAttrs.aM.needsUpdate = true;
      gAttrs.aP.needsUpdate = true;
      gAttrs.aC.needsUpdate = true;
    }
    return sweepHit;
  }

  return { group, update };
}

function min(a, b) { return a < b ? a : b; }

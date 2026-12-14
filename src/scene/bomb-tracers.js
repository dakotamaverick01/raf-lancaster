// Light-flak tracer streams (20 mm, 37 mm with self-destruct puff, small arms)
// Ported from Whiskey 7's flak-tracers.js — 1 draw call, sharp full-res layer 0, zero per-frame allocs.
import * as THREE from 'three';

const { abs, exp, floor, max, random } = Math;
const AIR = 48;
const PAL = [
  [3.2, 0.16, 0.01, 5.0, 0.55, 0.03], // 0: 20 mm orange-red
  [2.4, 1.85, 0.55, 4.9, 4.20, 2.20], // 1: 20 mm yellow-white
  [0.65, 1.85, 0.58, 1.65, 3.35, 1.15], // 2: 20 mm muted green
  [3.4, 0.36, 0.01, 4.3, 0.72, 0.04], // 3: 37 mm softer orange ball
  [1.5, 0.36, 0.04, 2.2, 0.85, 0.22], // 4: small-arms faint warm streak
];

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const rand = (a, b) => a + random() * (b - a);
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const set4 = (a, i, x, y, z, w) => { i *= 4; a[i] = x; a[i + 1] = y; a[i + 2] = z; a[i + 3] = w; };

const TRACER_VS = /* glsl */ `
attribute vec4 aP, aV, aC, aH;
varying vec2 vU;
varying vec4 vC, vH;
varying float vD;
void main() {
  vU = uv; vC = aC; vH = aH;
  vec4 m = modelViewMatrix * vec4(aP.xyz, 1.0);
  vD = length(m.xyz);
  float w = aP.w;
  if (aH.a > 2.5) {
    m.xy += position.xy * w;
  } else {
    vec3 v = (modelViewMatrix * vec4(aV.xyz, 0.0)).xyz;
    float l = length(v.xy);
    vec2 aL = l > 0.001 ? v.xy / l : vec2(0.0, 1.0);
    vec2 aW = vec2(aL.y, -aL.x);
    float h = max(w * 1.15, aV.w * clamp(l / (length(v) + 0.001), 0.25, 1.0));
    m.xy += aW * (position.x * w) + aL * (position.y * h);
  }
  gl_Position = projectionMatrix * m;
}`;

const TRACER_FS = /* glsl */ `
varying vec2 vU;
varying vec4 vC, vH;
varying float vD;
void main() {
  float mode = vH.a;
  float sk = smoothstep(1450.0, 950.0, vD);
  vec3 col;
  if (mode < 0.5) {
    float dx = (vU.x - 0.5) * 2.0;
    vec2 hd = vec2(dx * 1.55, (vU.y - 0.85) * 5.6);
    float r2 = dot(hd, hd);
    float dotCore = exp(-r2 * 6.4) + exp(-r2 * 1.85) * 0.28;
    float tMask = smoothstep(0.0, 0.82, vU.y) * smoothstep(0.95, 0.84, vU.y);
    float tail = pow(clamp(vU.y / 0.85, 0.0, 1.0), 2.0) * tMask * exp(-dx * dx * 22.0) * 0.44;
    col = vH.rgb * dotCore + vC.rgb * tail;
  } else if (mode < 1.5) {
    float dx = (vU.x - 0.5) * 2.0;
    vec2 bd = vec2(dx * 1.08, (vU.y - 0.66) * 1.95);
    float r2 = dot(bd, bd);
    float radFade = smoothstep(1.0, 0.35, length(vU - vec2(0.5, 0.66)) * 2.0);
    float ballCore = exp(-r2 * 2.2) * 0.92;
    float ballHalo = exp(-r2 * 0.72) * 0.58 * radFade;
    float tMask = smoothstep(0.0, 0.62, vU.y) * smoothstep(0.82, 0.62, vU.y);
    float tail = pow(clamp(vU.y / 0.66, 0.0, 1.0), 1.5) * tMask * exp(-dx * dx * 6.8) * 0.22;
    col = vH.rgb * ballCore + vC.rgb * (ballHalo + tail);
  } else if (mode < 2.5) {
    float dx = (vU.x - 0.5) * 2.0;
    float cw = exp(-dx * dx * 26.0);
    float along = smoothstep(0.0, 0.78, vU.y) * smoothstep(1.0, 0.86, vU.y);
    float tip = exp(-pow((vU.y - 0.84) * 6.0, 2.0)) * 0.55;
    col = mix(vC.rgb, vH.rgb, tip) * (pow(clamp(vU.y / 0.84, 0.0, 1.0), 1.5) * along * 0.68 + tip) * cw;
  } else {
    vec2 d = (vU - 0.5) * 2.0;
    float r2 = dot(d, d);
    if (r2 >= 1.0) discard;
    float edge = smoothstep(1.0, 0.14, sqrt(r2));
    col = vH.rgb * exp(-r2 * 8.0) + vC.rgb * (edge * edge * 0.72);
  }
  col *= vC.a * sk;
  if (col.r + col.g + col.b < 0.002) discard;
  gl_FragColor = vec4(col, 1.0);
}`;

export function createTracers(root, load, GY, ctx) {
  const maxTr = Math.max(120, Math.round(320 * load));
  const geo = new THREE.InstancedBufferGeometry();
  geo.setIndex([0, 1, 2, 0, 2, 3]);
  geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]), 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2));
  const attrs = {};
  for (const k of ['aP', 'aV', 'aC', 'aH']) {
    const at = new THREE.InstancedBufferAttribute(new Float32Array(maxTr * 4), 4);
    at.setUsage(THREE.DynamicDrawUsage);
    geo.setAttribute(k, at);
    attrs[k] = at;
  }
  geo.instanceCount = 0;

  const mat = new THREE.ShaderMaterial({
    vertexShader: TRACER_VS,
    fragmentShader: TRACER_FS,
    transparent: true,
    blending: THREE.AdditiveBlending,
    side: THREE.FrontSide,
    depthWrite: false,
    depthTest: true,
    fog: false,
  });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.name = 'flakTracers';
  mesh.frustumCulled = false;
  mesh.renderOrder = -1;
  root.add(mesh);

  const tracers = Array.from({ length: maxTr }, () => ({
    on: 0, type: 0, pal: 0, a: 0, l: 2.0, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, w: 1.5, ln: 10, g: 5, drag: 0.06, sd: 0, alpha: 1,
  }));
  const makeEmit = (type, cd) => ({ type, cd, n: 0, t: 0, iv: 0.09, gx: -220, gz: -400, vx: 0, vy: 360, vz: 0, pal: 0 });
  const e20 = Math.max(4, Math.round(10 * load));
  const e37 = Math.max(2, Math.round(5 * load));
  const emits = [
    ...Array.from({ length: e20 }, (_, i) => makeEmit(0, 0.05 + i * 0.14)),
    ...Array.from({ length: e37 }, (_, i) => makeEmit(1, 0.12 + i * 0.35)),
  ];
  let trIdx = 0;

  const tracerRate = () => {
    const rd = ctx?.raid;
    if (!rd) return 1;
    if (rd.level < 0.3 || abs(rd.travel) > 5800) return 0;
    const prox = 1 - sstep(2200, 5800, abs(rd.travel));
    return clamp((rd.level - 0.25) / 0.75, 0, 1) * prox;
  };

  function startEmitter(e) {
    const tp = e.type;
    const sd = random() < 0.5 ? -1 : 1;
    const behind = random() < 0.28;
    const wgx = sd * rand(120, 620);
    const wgz = behind ? rand(180, 680) : -rand(160, 760);
    let wvx, wvy, wvz;
    e.t = 0;
    if (tp === 0) {
      const r = random();
      e.pal = r < 0.62 ? 0 : r < 0.84 ? 1 : 2;
      e.n = floor(rand(5, 10));
      e.iv = rand(0.065, 0.11);
      wvy = rand(380, 540);
      wvx = -sd * rand(40, 210);
      wvz = rand(-75, 75);
    } else {
      e.pal = 3;
      e.n = floor(rand(4, 8));
      e.iv = rand(0.18, 0.30);
      wvy = rand(280, 390);
      wvx = -sd * rand(30, 160);
      wvz = rand(-55, 55);
    }
    const rd = ctx?.raid;
    const tr = rd ? rd.travel : 0, tn = rd ? rd.turn : 0;
    const ct = Math.cos(tn), st = Math.sin(tn);
    e.gx = wgx * ct + wgz * st;
    e.gz = -wgx * st + wgz * ct + tr;
    e.vx = wvx * ct + wvz * st;
    e.vy = wvy;
    e.vz = -wvx * st + wvz * ct;
    e.far = clamp(abs(wgx) / 280, 0.8, 1.8);
  }

  function spawnRound(e) {
    const tr = tracers[trIdx];
    trIdx = (trIdx + 1) % maxTr;
    const tp = e.type;
    const far = e.far || clamp(abs(e.gx) / 280, 0.8, 1.8);
    tr.on = 1; tr.type = tp; tr.pal = e.pal; tr.a = 0;
    tr.x = e.gx + rand(-4, 4);
    tr.y = GY + 15;
    tr.z = e.gz + rand(-4, 4);
    tr.vx = e.vx + rand(-10, 10);
    tr.vy = e.vy + rand(-14, 14);
    tr.vz = e.vz + rand(-10, 10);
    if (tp === 0) {
      tr.l = rand(2.1, 3.3);
      tr.w = rand(2.0, 3.4) * far;
      tr.ln = rand(18, 32) * far;
      tr.g = 12; tr.drag = 0.05; tr.sd = 0; tr.alpha = 1.0;
    } else {
      tr.l = rand(2.4, 3.6);
      tr.w = rand(5.2, 7.6) * far;
      tr.ln = rand(10, 16) * far;
      tr.g = 28; tr.drag = 0.07; tr.sd = random() < 0.65 ? 1 : 0; tr.alpha = 1.0;
    }
  }

  function stepSim(dt) {
    const rate = tracerRate();
    for (let i = 0; i < emits.length; i++) {
      const e = emits[i];
      if (e.n > 0) {
        if ((e.t -= dt) <= 0) {
          if (rate > 0) spawnRound(e);
          e.t += e.iv;
          if (--e.n <= 0) e.cd = e.type === 1 ? rand(0.9, 2.2) : rand(0.35, 1.0);
        }
      } else if (rate > 0 && (e.cd -= dt * rate) <= 0) {
        startEmitter(e);
      }
    }
    for (let i = 0; i < maxTr; i++) {
      const tr = tracers[i];
      if (!tr.on) continue;
      if ((tr.a += dt) >= tr.l) {
        if (tr.type === 1 && tr.sd) {
          tr.type = 3; tr.a = 0; tr.l = rand(0.4, 0.6);
          tr.vx *= 0.1; tr.vy *= 0.1; tr.vz *= 0.1; tr.g = 0; tr.drag = 1.5; tr.w *= 1.8; tr.sd = 0;
        } else tr.on = 0;
        continue;
      }
      const d = exp(-tr.drag * dt);
      tr.vx *= d; tr.vy = tr.vy * d - tr.g * dt; tr.vz *= d;
      tr.x += tr.vx * dt; tr.y += tr.vy * dt; tr.z += (tr.vz + AIR) * dt;
      if (tr.y < GY - 10) tr.on = 0;
    }
  }

  if (tracerRate() > 0.05) {
    for (let i = 0; i < 40; i++) stepSim(0.08);
  }

  function update(dt) {
    stepSim(dt);
    const aP = attrs.aP.array, aV = attrs.aV.array, aC = attrs.aC.array, aH = attrs.aH.array;
    let n = 0;
    for (let i = 0; i < maxTr; i++) {
      const tr = tracers[i];
      if (!tr.on || n >= maxTr) continue;
      const u = tr.a / tr.l;
      if (tr.type === 3) {
        const inten = sstep(0, 0.08, u) * (1 - sstep(0.25, 1.0, u));
        if (inten < 0.01) continue;
        const sz = tr.w * (0.7 + u * 2.1);
        set4(aP, n, tr.x, tr.y, tr.z, sz);
        set4(aV, n, 0, 1, 0, sz);
        set4(aC, n, lerp(3.4, 1.2, u), lerp(0.55, 0.16, u), lerp(0.05, 0.01, u), inten * 0.95);
        set4(aH, n, lerp(5.4, 1.5, u), lerp(2.2, 0.25, u), lerp(0.45, 0.02, u), 3.0);
        n++;
        continue;
      }
      const inten = sstep(0, 0.06, u) * (1 - sstep(0.88, 1.0, u)) * tr.alpha;
      if (inten < 0.01) continue;
      const p = PAL[tr.pal];
      set4(aP, n, tr.x, tr.y, tr.z, tr.w);
      set4(aV, n, tr.vx, tr.vy, tr.vz + AIR, tr.ln);
      set4(aC, n, p[0], p[1], p[2], inten);
      set4(aH, n, p[3], p[4], p[5], tr.type);
      n++;
    }
    geo.instanceCount = n;
    if (n > 0) for (const k in attrs) attrs[k].needsUpdate = true;
  }

  return { update };
}

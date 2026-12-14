// Target markers (6 red/green indicator cascades with falling sparks + ground burn pools
// + 3 white parachute flare glints) and ~2,000 twinkling incendiary points.
// 2 draw calls total (1 instanced quad layer + 1 Points layer), scaled by ctx.load.
import * as THREE from 'three';

const GROUND_Y = -950;
const CASCADES_BASE = 6;
const SPARKS_PER = 26;
const INCENDIARY_BASE = 2000;
// Review 14 Dec (owner: "hard to tell which we're supposed to be targeting"): greens sit ON the aiming point
// (the Works, bomb-raid.js WORKS_X/Z), reds lie beyond it (overshooting, as Kingfisher says). In ?run the
// greens only appear once the first green is cued.
const AIM_X = 20, AIM_Z = -920, OVERSHOOT = 480;

function seeded(seed) {
  let s = seed | 0;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

const SPARK_VS = /* glsl */ `
attribute vec4 aP, aC;
varying vec2 vU;
varying vec4 vC;
void main() {
  vU = uv;
  vC = aC;
  vec4 mv = modelViewMatrix * vec4(aP.xyz, 1.0);
  mv.xy += position.xy * aP.w;
  gl_Position = projectionMatrix * mv;
}`;

const SPARK_FS = /* glsl */ `
varying vec2 vU;
varying vec4 vC;
void main() {
  vec2 d = (vU - 0.5) * 2.0;
  float r2 = dot(d, d);
  if (r2 >= 1.0) discard;
  float core = exp(-r2 * 10.0) * 0.95 + pow(1.0 - r2, 2.0) * 0.35;
  gl_FragColor = vec4(vC.rgb * (vC.a * core), 1.0);
}`;

const INC_VS = /* glsl */ `
attribute vec4 aM; // x=phase, y=speed, z=size, w=warmMix
uniform float uTime;
varying float vTwinkle;
varying float vWarm;
varying float vEdge;
void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  float dist = max(80.0, -mv.z);
  float tw = 0.55 + 0.45 * sin(uTime * aM.y + aM.x) * sin(uTime * aM.y * 0.47 + aM.x * 1.9);
  vTwinkle = tw;
  vWarm = aM.w;
  float edge = smoothstep(1850.0, 1250.0, length(position.xz)) * smoothstep(1900.0, 1300.0, max(abs(position.x), abs(position.z)));
  vEdge = edge * smoothstep(3950.0, 3150.0, length(mv.xyz));
  gl_PointSize = clamp((aM.z * 900.0) / dist, 1.5, 9.0) * (0.75 + 0.35 * tw);
  gl_Position = projectionMatrix * mv;
}`;

const INC_FS = /* glsl */ `
varying float vTwinkle;
varying float vWarm;
varying float vEdge;
void main() {
  if (vEdge < 0.005) discard;
  vec2 d = (gl_PointCoord - 0.5) * 2.0;
  float r2 = dot(d, d);
  if (r2 > 1.0) discard;
  float mask = exp(-r2 * 4.5);
  vec3 mag = vec3(3.2, 3.0, 2.55);   // blinding magnesium white
  vec3 amb = vec3(3.6, 2.05, 0.65);  // warm amber incendiary
  vec3 col = mix(mag, amb, vWarm) * (mask * (0.45 + 1.15 * vTwinkle) * vEdge);
  gl_FragColor = vec4(col, 1.0);
}`;

export function create(ctx) {
  const load = ctx.load || 1;
  const gY = ctx.ground?.groundY ?? GROUND_Y;
  const rand = seeded(194403);

  const root = new THREE.Group();
  root.name = 'bombMarkersGroup';
  (ctx.raidRoot || ctx.scene).add(root);

  // 1. Target-indicator cascades (3 red, 3 green * load) + white parachute flares + up to 6 cued cascades.
  const cascadeCount = Math.max(2, Math.round(CASCADES_BASE * load));
  const flareCount = Math.max(1, Math.round(3 * Math.min(load, 1.5)));
  const MAX_CUES = 6;
  const CUE_SPARKS = 36;
  const maxQuads = cascadeCount * (1 + SPARKS_PER + 1) + flareCount * 2 + MAX_CUES * (2 + CUE_SPARKS);

  const qGeo = new THREE.InstancedBufferGeometry();
  qGeo.setIndex([0, 1, 2, 0, 2, 3]);
  qGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]), 3));
  qGeo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2));
  const aP = new THREE.InstancedBufferAttribute(new Float32Array(maxQuads * 4), 4);
  const aC = new THREE.InstancedBufferAttribute(new Float32Array(maxQuads * 4), 4);
  aP.setUsage(THREE.DynamicDrawUsage);
  aC.setUsage(THREE.DynamicDrawUsage);
  qGeo.setAttribute('aP', aP);
  qGeo.setAttribute('aC', aC);

  const qMat = new THREE.ShaderMaterial({
    vertexShader: SPARK_VS,
    fragmentShader: SPARK_FS,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
    fog: false,
  });
  const qMesh = new THREE.Mesh(qGeo, qMat);
  qMesh.name = 'targetIndicators';
  qMesh.frustumCulled = false;
  root.add(qMesh);

  // Fixed cascade specs spread across the target ahead-below (visible from cockpit & nose) + 1 aft.
  const basePos = [
    [-210, -760, 0], [185, -880, 1], [-45, -1040, 0],
    [290, -680, 1],  [-310, -960, 1], [60, -580, 0],
  ];
  const cascades = Array.from({ length: cascadeCount }, (_, i) => {
    const bp = basePos[i % basePos.length];
    const spread = i >= basePos.length ? 180 : 0;
    const isRed = (bp[2] + (i >= basePos.length ? i : 0)) % 2 === 0;
    const jx = (rand() - 0.5) * 2, jz = (rand() - 0.5) * 2;
    return {
      x: isRed ? bp[0] * 1.4 + (spread ? jx * spread : 0) : AIM_X + jx * 70,
      z: isRed ? bp[1] - OVERSHOOT + (spread ? jz * spread : 0) : AIM_Z + jz * 70,
      topY: gY + 420 + rand() * 190,
      phase: rand() * 9.0,
      period: 8.5 + rand() * 3.5,
      isRed,
      sparks: Array.from({ length: SPARKS_PER }, () => ({
        ang: rand() * Math.PI * 2,
        spd: 18 + rand() * 64,
        fall: 40 + rand() * 75,
        off: rand(),
        sz: 12 + rand() * 18,
      })),
    };
  });

  // Cued target-indicator cascades (ctx.raid.markers('red' | 'green')): burst ~1,200 m above aiming point.
  const cueCascades = Array.from({ length: MAX_CUES }, () => ({
    on: false, age: 0, life: 22, isRed: true, x: 20, z: -840, topY: gY + 1200,
    sparks: Array.from({ length: CUE_SPARKS }, () => ({
      ang: rand() * Math.PI * 2,
      spd: 28 + rand() * 95,
      fall: 55 + rand() * 95,
      delay: rand() * 0.45,
      sz: 24 + rand() * 26,
    })),
  }));
  let cueIdx = 0;
  let greens = new URLSearchParams(location.search).has('run') ? 0 : 1, greensOn = greens > 0;
  let cueSeq = 0;

  if (ctx.raid?._hooks) {
    ctx.raid._hooks.markers = (colour) => {
      const c = cueCascades[cueIdx];
      cueIdx = (cueIdx + 1) % MAX_CUES;
      const isRed = colour !== 'green';
      if (!isRed) greensOn = true;
      cueSeq++;
      c.on = true;
      c.age = 0;
      c.life = isRed ? 22 : 100;   // greens burn on through the run-up and the release
      c.isRed = isRed;
      c.x = isRed ? AIM_X - 260 + (cueSeq % 2) * 120 + (rand() - 0.5) * 60 : AIM_X + (rand() - 0.5) * 50;
      c.z = isRed ? AIM_Z - OVERSHOOT + (rand() - 0.5) * 80 : AIM_Z + (rand() - 0.5) * 50;
      c.topY = gY + 1850 + rand() * 120; // ~+900 m, cleanly in dark sky above the horizon glow band
    };
  }

  const flares = Array.from({ length: flareCount }, (_, i) => ({
    x: (i - (flareCount - 1) * 0.5) * 260 + (rand() - 0.5) * 90,
    y: gY + 560 + rand() * 120,
    z: -740 - rand() * 260,
    phase: rand() * Math.PI * 2,
  }));

  // 2. Twinkling incendiary carpet (~2,000 * load points, 1 draw call).
  const incCount = Math.max(200, Math.round(INCENDIARY_BASE * load));
  const incPos = new Float32Array(incCount * 3);
  const incMeta = new Float32Array(incCount * 4);
  for (let i = 0; i < incCount; i++) {
    const cluster = rand();
    let x, z;
    if (cluster < 0.35) {
      const a = rand() * Math.PI * 2, d = Math.pow(rand(), 0.72) * 260;
      x = -120 + Math.cos(a) * d; z = -760 + Math.sin(a) * d;
    } else if (cluster < 0.65) {
      const a = rand() * Math.PI * 2, d = Math.pow(rand(), 0.72) * 240;
      x = 180 + Math.cos(a) * d; z = -980 + Math.sin(a) * d;
    } else {
      const a = rand() * Math.PI * 2, d = Math.pow(rand(), 0.65) * 1050;
      x = Math.cos(a) * d; z = -420 + Math.sin(a) * d * 1.1;
    }
    incPos[i * 3] = x;
    incPos[i * 3 + 1] = gY + 3 + rand() * 6;
    incPos[i * 3 + 2] = z;
    incMeta[i * 4] = rand() * Math.PI * 2;       // phase
    incMeta[i * 4 + 1] = 2.4 + rand() * 5.8;     // speed
    incMeta[i * 4 + 2] = 6 + rand() * 14;        // size
    incMeta[i * 4 + 3] = rand() < 0.65 ? rand() * 0.25 : 0.65 + rand() * 0.35; // warm mix
  }
  const incGeo = new THREE.BufferGeometry();
  incGeo.setAttribute('position', new THREE.BufferAttribute(incPos, 3));
  incGeo.setAttribute('aM', new THREE.BufferAttribute(incMeta, 4));
  const incMat = new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 } },
    vertexShader: INC_VS,
    fragmentShader: INC_FS,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
    fog: false,
  });
  const incPoints = new THREE.Points(incGeo, incMat);
  incPoints.name = 'incendiaryCarpet';
  incPoints.frustumCulled = false;
  root.add(incPoints);

  ctx.benchTargets.markers = root;

  const pArr = aP.array;
  const cArr = aC.array;

  return {
    update(dt, t) {
      incMat.uniforms.uTime.value = t;

      if (greensOn && greens < 1) greens = Math.min(1, greens + dt / 4);
      let n = 0;
      for (let i = 0; i < cascades.length; i++) {
        const c = cascades[i];
        if (!c.isRed && greens <= 0) continue;
        const gk = c.isRed ? 1 : greens;
        const cyc = ((t + c.phase) % c.period) / c.period;
        const cr = c.isRed ? 4.4 : 0.55;
        const cg = c.isRed ? 0.42 : 4.2;
        const cb = c.isRed ? 0.22 : 1.05;

        // Ground burn pool under each indicator
        const pi = n * 4;
        pArr[pi] = c.x; pArr[pi + 1] = gY + 14; pArr[pi + 2] = c.z; pArr[pi + 3] = c.isRed ? 88 : 130;
        cArr[pi] = cr; cArr[pi + 1] = cg; cArr[pi + 2] = cb; cArr[pi + 3] = gk * (c.isRed ? 0.4 : 0.8) * (0.7 + 0.2 * Math.sin(t * 3.1 + c.phase));
        n++;

        // Falling main head
        const hy = c.topY - cyc * (c.topY - gY - 22);
        const hi = n * 4;
        pArr[hi] = c.x + Math.sin(t * 0.7 + c.phase) * 18;
        pArr[hi + 1] = hy;
        pArr[hi + 2] = c.z;
        pArr[hi + 3] = 44;
        cArr[hi] = cr; cArr[hi + 1] = cg; cArr[hi + 2] = cb; cArr[hi + 3] = gk * 1.45 * (1 - cyc * 0.4);
        n++;

        // Cascading sparks falling out of the burst
        for (let j = 0; j < c.sparks.length; j++) {
          const sp = c.sparks[j];
          const age = (cyc * 1.4 + sp.off) % 1;
          const sx = c.x + Math.cos(sp.ang) * sp.spd * age * 1.7;
          const sz = c.z + Math.sin(sp.ang) * sp.spd * age * 1.7;
          const sy = hy + (1 - age) * 38 - age * age * sp.fall * 2.2;
          if (sy < gY + 4) continue;
          const si = n * 4;
          pArr[si] = sx; pArr[si + 1] = sy; pArr[si + 2] = sz; pArr[si + 3] = sp.sz * (1 - age * 0.45);
          cArr[si] = cr; cArr[si + 1] = cg; cArr[si + 2] = cb; cArr[si + 3] = gk * (1 - age) * 1.35;
          n++;
        }
      }

      // Cued target-indicator cascades bursting high (~1,200 m+ above aiming point) and dripping down.
      const tr = ctx.raid ? ctx.raid.travel : 0;
      const emitCueQuad = (lx, ly, lz, sz, cr, cg, cb, a) => {
        const dz = lz - tr;
        const dist = Math.hypot(lx, ly, dz);
        let px = lx, py = ly, pz = lz, ps = sz;
        if (dist > 2800) {
          const s = 2800 / dist;
          px = lx * s;
          py = ly * s;
          pz = tr + dz * s;
          ps = sz * Math.max(0.6, s);
        }
        const idx = n * 4;
        pArr[idx] = px; pArr[idx + 1] = py; pArr[idx + 2] = pz; pArr[idx + 3] = ps;
        cArr[idx] = cr; cArr[idx + 1] = cg; cArr[idx + 2] = cb; cArr[idx + 3] = a;
        n++;
      };

      for (let i = 0; i < cueCascades.length; i++) {
        const c = cueCascades[i];
        if (!c.on) continue;
        c.age += dt;
        if (c.age >= c.life) { c.on = false; continue; }
        const u = c.age / c.life;
        const fade = Math.min(1, c.age / 0.25) * (1 - Math.max(0, (u - 0.72) / 0.28));
        const cr = c.isRed ? 6.4 : 0.28;
        const cg = c.isRed ? 0.28 : 6.2;
        const cb = c.isRed ? 0.12 : 0.85;

        // Bursting main head dripping slowly down
        const headY = Math.max(gY + 24, c.topY - c.age * 36);
        const flashPop = Math.exp(-c.age * 2.2) * 1.6;
        emitCueQuad(c.x, headY, c.z, 120 + flashPop * 80, cr, cg, cb, (1.8 + flashPop) * fade);

        // Ground burn pool lighting up beneath the cascade
        const poolI = Math.min(1, c.age / 4.0) * fade;
        if (poolI > 0.02) {
          emitCueQuad(c.x, gY + 18, c.z, 160, cr, cg, cb, 0.8 * poolI);
        }

        // Dripping chandelier sparks fanning out and falling
        for (let j = 0; j < c.sparks.length; j++) {
          const sp = c.sparks[j];
          const sa = c.age - sp.delay;
          if (sa <= 0) continue;
          const su = Math.min(1, sa / 10.0);
          const sx = c.x + Math.cos(sp.ang) * sp.spd * (0.45 + su * 2.6);
          const sz = c.z + Math.sin(sp.ang) * sp.spd * (0.45 + su * 2.6);
          const sy = Math.max(gY + 8, headY + 22 - sa * 24 - su * su * sp.fall * 4.4);
          emitCueQuad(sx, sy, sz, sp.sz * (1.35 - su * 0.45), cr, cg, cb, (1.75 - su * 0.7) * fade);
        }
      }

      // Bright white parachute flares hanging softly over the target
      for (let i = 0; i < flares.length; i++) {
        const fl = flares[i];
        const driftX = fl.x + Math.sin(t * 0.25 + fl.phase) * 24;
        const driftY = fl.y + Math.sin(t * 0.18 + fl.phase) * 14;
        const fi = n * 4;
        pArr[fi] = driftX; pArr[fi + 1] = driftY; pArr[fi + 2] = fl.z; pArr[fi + 3] = 28;
        cArr[fi] = 4.2; cArr[fi + 1] = 4.0; cArr[fi + 2] = 3.6; cArr[fi + 3] = 1.2;
        n++;
        const hi = n * 4;
        pArr[hi] = driftX; pArr[hi + 1] = driftY; pArr[hi + 2] = fl.z; pArr[hi + 3] = 92;
        cArr[hi] = 1.6; cArr[hi + 1] = 1.5; cArr[hi + 2] = 1.3; cArr[hi + 3] = 0.28;
        n++;
      }

      qGeo.instanceCount = n;
      aP.needsUpdate = true;
      aC.needsUpdate = true;
    },
  };
}

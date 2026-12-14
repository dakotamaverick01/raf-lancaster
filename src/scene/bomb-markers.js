// Target markers (6 red/green indicator cascades with falling sparks + ground burn pools
// + 3 white parachute flare glints) and ~2,000 twinkling incendiary points.
// 2 draw calls total (1 instanced quad layer + 1 Points layer), scaled by ctx.load.
import * as THREE from 'three';

const GROUND_Y = -950;
const CASCADES_BASE = 6;
const SPARKS_PER = 26;
const INCENDIARY_BASE = 2000;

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
void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  float dist = max(80.0, -mv.z);
  float tw = 0.55 + 0.45 * sin(uTime * aM.y + aM.x) * sin(uTime * aM.y * 0.47 + aM.x * 1.9);
  vTwinkle = tw;
  vWarm = aM.w;
  gl_PointSize = clamp((aM.z * 900.0) / dist, 1.5, 9.0) * (0.75 + 0.35 * tw);
  gl_Position = projectionMatrix * mv;
}`;

const INC_FS = /* glsl */ `
varying float vTwinkle;
varying float vWarm;
void main() {
  vec2 d = (gl_PointCoord - 0.5) * 2.0;
  float r2 = dot(d, d);
  if (r2 > 1.0) discard;
  float mask = exp(-r2 * 4.5);
  vec3 mag = vec3(3.2, 3.0, 2.55);   // blinding magnesium white
  vec3 amb = vec3(3.6, 2.05, 0.65);  // warm amber incendiary
  vec3 col = mix(mag, amb, vWarm) * (mask * (0.45 + 1.15 * vTwinkle));
  gl_FragColor = vec4(col, 1.0);
}`;

export function create(ctx) {
  const load = ctx.load || 1;
  const gY = ctx.ground?.groundY ?? GROUND_Y;
  const rand = seeded(194403);

  const root = new THREE.Group();
  root.name = 'bombMarkersGroup';
  (ctx.raidRoot || ctx.scene).add(root);

  // 1. Target-indicator cascades (3 red, 3 green * load) + white parachute flares.
  const cascadeCount = Math.max(2, Math.round(CASCADES_BASE * load));
  const flareCount = Math.max(1, Math.round(3 * Math.min(load, 1.5)));
  const maxQuads = cascadeCount * (1 + SPARKS_PER + 1) + flareCount * 2;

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
    return {
      x: bp[0] + (spread ? (rand() - 0.5) * spread : 0),
      z: bp[1] + (spread ? (rand() - 0.5) * spread : 0),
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

      let n = 0;
      for (let i = 0; i < cascades.length; i++) {
        const c = cascades[i];
        const cyc = ((t + c.phase) % c.period) / c.period;
        const cr = c.isRed ? 4.4 : 0.55;
        const cg = c.isRed ? 0.42 : 4.2;
        const cb = c.isRed ? 0.22 : 1.05;

        // Ground burn pool under each indicator
        const pi = n * 4;
        pArr[pi] = c.x; pArr[pi + 1] = gY + 14; pArr[pi + 2] = c.z; pArr[pi + 3] = 88;
        cArr[pi] = cr; cArr[pi + 1] = cg; cArr[pi + 2] = cb; cArr[pi + 3] = 0.55 + 0.15 * Math.sin(t * 3.1 + c.phase);
        n++;

        // Falling main head
        const hy = c.topY - cyc * (c.topY - gY - 22);
        const hi = n * 4;
        pArr[hi] = c.x + Math.sin(t * 0.7 + c.phase) * 18;
        pArr[hi + 1] = hy;
        pArr[hi + 2] = c.z;
        pArr[hi + 3] = 44;
        cArr[hi] = cr; cArr[hi + 1] = cg; cArr[hi + 2] = cb; cArr[hi + 3] = 1.45 * (1 - cyc * 0.4);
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
          cArr[si] = cr; cArr[si + 1] = cg; cArr[si + 2] = cb; cArr[si + 3] = (1 - age) * 1.35;
          n++;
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

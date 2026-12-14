// Rear turret air effects (NEON-015):
// 1. Window (chaff): 1 instanced draw (<= 3,000 strips) in world space behind/below the tail.
// 2. Gunner's breath: <= 6 soft sprites on half-res GLOW_LAYER, positioned from ctx.camera.
// Exposes ctx.turretFx = { window() }. ?windowtest triggers window() 1 s after board.
import * as THREE from 'three';
import { GLOW_LAYER, setGlowAdditive } from '../core/glow.js';

const MAX_STRIPS = 2760;    // 6 bundles x 460 strips <= 3,000
const BUNDLE_SIZE = 460;
const BUNDLE_COUNT = 6;     // ~20 s sequence (every ~3.6 s)
const BUNDLE_INTERVAL = 3.6;
const MAX_PUFFS = 6;

const WINDOW_VS = /* glsl */ `
attribute vec4 aOrigin;   // xyz world burst origin, w spawnTime (< 0 inactive)
attribute vec4 aVel;      // xyz initial burst vel, w steady aft (+Z) recession speed
attribute vec4 aSpin;     // xyz spin rates (rad/s), w random phase
attribute vec4 aRand;     // x fallSpeed, y flutterAmp, z life, w scale
uniform float uTime, uFlashWarmStr, uFlashColdStr;
uniform vec3 uFlashWarm, uFlashCold, uFlashDir;
varying vec3 vCol;
varying float vAlpha;

mat3 rot3(vec3 a) {
  vec3 c = cos(a), s = sin(a);
  return mat3(c.z, -s.z, 0.0, s.z, c.z, 0.0, 0.0, 0.0, 1.0)
       * mat3(c.y, 0.0, s.y, 0.0, 1.0, 0.0, -s.y, 0.0, c.y)
       * mat3(1.0, 0.0, 0.0, 0.0, c.x, -s.x, 0.0, s.x, c.x);
}

void main() {
  float age = uTime - aOrigin.w;
  if (aOrigin.w < 0.0 || age < 0.0 || age > aRand.z) {
    vCol = vec3(0.0); vAlpha = 0.0;
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    return;
  }
  float burstT = (1.0 - exp(-age * 2.3)) / 2.3;
  vec3 wp = aOrigin.xyz + aVel.xyz * burstT;
  wp.z += aVel.w * age + 0.36 * age * age;
  wp.y -= aRand.x * age;

  float ph = aSpin.w;
  float turb = smoothstep(0.0, 1.3, age) * aRand.y;
  wp.x += sin(age * 2.4 + ph) * turb * 0.80 + cos(age * 0.85 + ph * 2.1) * age * 0.32;
  wp.y += cos(age * 2.8 + ph * 1.3) * turb * 0.50;
  wp.z += sin(age * 1.9 + ph * 1.7) * turb * 0.35;

  mat3 R = rot3(aSpin.xyz * age + vec3(ph, ph * 1.73, ph * 2.41));
  vec3 N = normalize(R * vec3(0.0, 0.0, 1.0));

  float dist = length(wp - cameraPosition);
  vec3 local = position * aRand.w;
  local.x *= 1.0 + dist * 0.018;
  local.y *= 1.0 + dist * 0.008;
  wp += R * local;

  vec3 V = normalize(cameraPosition - wp);
  float ndotv = dot(N, V);
  float foil = smoothstep(-0.04, 0.08, ndotv);

  // Cold searchlight sweep behind the tail + live ctx.flash (flak & searchlights).
  float sweepX = sin(uTime * 0.36) * 26.0 + sin(uTime * 0.15 + 1.2) * 14.0;
  float sweepHit = exp(-pow((wp.x - sweepX) / (11.0 + dist * 0.22), 2.0));
  vec3 Lf = normalize(uFlashDir);
  vec3 Lm = normalize(vec3(0.22, 0.86, 0.46));

  float sFlash = pow(max(dot(N, normalize(V + Lf)), 0.0), 18.0);
  float sMoon  = pow(max(dot(N, normalize(V + Lm)), 0.0), 22.0);
  float sSpin  = pow(max(sin(age * aSpin.x * 1.15 + ph * 3.1), 0.0), 16.0) * smoothstep(0.0, 0.22, ndotv);

  vec3 silver = vec3(0.86, 0.92, 1.0);
  vec3 coldLit = mix(vec3(0.68, 0.80, 0.98), silver, 0.5) * (0.28 + 0.72 * sweepHit + uFlashColdStr * 1.0);
  vec3 warmLit = mix(uFlashWarm, silver, 0.45) * (uFlashWarmStr * 0.88);

  vec3 glint = silver * (sMoon * (0.70 + 1.10 * sweepHit) + sSpin * (0.52 + 0.88 * sweepHit)) * coldLit;
  glint += (warmLit + coldLit * 0.55) * (sFlash * 1.60 + sSpin * 0.75);
  glint *= foil;

  vec3 baseDark = vec3(0.014, 0.018, 0.026) * (0.6 + 0.4 * (uFlashWarmStr + uFlashColdStr));
  vCol = min(baseDark + glint, vec3(0.88)); // crisp sparkle, never blooms hard

  float lifeFade = smoothstep(0.0, 0.14, age) * smoothstep(aRand.z, aRand.z * 0.52, age);
  float distFade = smoothstep(185.0, 52.0, dist);
  float glintAmt = clamp(dot(glint, vec3(0.3, 0.5, 0.2)) * 2.8, 0.0, 1.0);
  vAlpha = mix(0.26, 0.95, glintAmt) * lifeFade * distFade;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}
`;

const WINDOW_FS = /* glsl */ `
varying vec3 vCol;
varying float vAlpha;
void main() {
  if (vAlpha < 0.02) discard;
  gl_FragColor = vec4(vCol, vAlpha);
}
`;

const BREATH_VS = /* glsl */ `
attribute vec4 aPosSize;  // xyz camera-local offset, w size (m)
attribute vec4 aMeta;     // x alpha, y rot (rad), z wind stretch, w noise seed
varying vec2 vUv;
varying float vAlpha, vSeed;

void main() {
  vUv = uv; vAlpha = aMeta.x; vSeed = aMeta.w;
  if (vAlpha < 0.002) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  float c = cos(aMeta.y), s = sin(aMeta.y);
  vec2 corner = position.xy * vec2(aPosSize.w * aMeta.z, aPosSize.w);
  corner = vec2(c * corner.x - s * corner.y, s * corner.x + c * corner.y);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(aPosSize.xyz + vec3(corner, 0.0), 1.0);
}
`;

const BREATH_FS = /* glsl */ `
uniform float uTime, uFlashWarmStr, uFlashColdStr, uFlashGain;
uniform vec3 uAmberCol, uFlashWarm, uFlashCold;
varying vec2 vUv;
varying float vAlpha, vSeed;

float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h(i), h(i + vec2(1.0, 0.0)), f.x), mix(h(i + vec2(0.0, 1.0)), h(i + 1.0), f.x), f.y);
}

void main() {
  float r = length((vUv - 0.5) * 2.0);
  if (r >= 1.0) discard;
  vec2 q = vUv * vec2(3.4, 2.6) + vSeed * 19.0 + vec2(-uTime * 0.55, uTime * 0.25);
  float n = vn(q) * 0.62 + vn(q * 2.2 + 4.7) * 0.38;
  float edge = 1.0 - r * r;
  float a = edge * edge * smoothstep(0.22, 0.82, n) * vAlpha;
  if (a < 0.002) discard;

  vec3 flash = (uFlashWarm * uFlashWarmStr + uFlashCold * uFlashColdStr) * uFlashGain * 0.22;
  vec3 amber = mix(uAmberCol, vec3(0.95, 0.72, 0.50), 0.45) * 0.048;
  vec3 lit = amber + flash + vec3(0.018, 0.026, 0.040);
  gl_FragColor = vec4(min(lit * a * 0.24, vec3(0.055)), 0.0);
}
`;

export function create(ctx) {
  const q = new URLSearchParams(location.search);
  const fu = ctx.flashUniforms || {};
  const sharedFlash = {
    uFlashWarm: fu.uFlashWarm || { value: new THREE.Color(0xff7422) },
    uFlashWarmStr: fu.uFlashWarmStr || { value: 0 },
    uFlashCold: fu.uFlashCold || { value: new THREE.Color(0x9ec8ff) },
    uFlashColdStr: fu.uFlashColdStr || { value: 0 },
    uFlashDir: fu.uFlashDir || { value: new THREE.Vector3(0.2, -0.35, 0.85) },
    uFlashGain: fu.uFlashGain || { value: 1 },
  };

  // 1. Window strips (1 instanced draw, world space)
  const baseStrip = new THREE.PlaneGeometry(0.032, 0.30);
  const wGeo = new THREE.InstancedBufferGeometry();
  wGeo.index = baseStrip.index;
  wGeo.attributes.position = baseStrip.attributes.position;
  wGeo.instanceCount = MAX_STRIPS;

  const aOrigin = new Float32Array(MAX_STRIPS * 4);
  const aVel = new Float32Array(MAX_STRIPS * 4);
  const aSpin = new Float32Array(MAX_STRIPS * 4);
  const aRand = new Float32Array(MAX_STRIPS * 4);
  for (let i = 0; i < MAX_STRIPS; i++) aOrigin[i * 4 + 3] = -1000;

  const originAttr = new THREE.InstancedBufferAttribute(aOrigin, 4);
  const velAttr = new THREE.InstancedBufferAttribute(aVel, 4);
  const spinAttr = new THREE.InstancedBufferAttribute(aSpin, 4);
  const randAttr = new THREE.InstancedBufferAttribute(aRand, 4);
  wGeo.setAttribute('aOrigin', originAttr);
  wGeo.setAttribute('aVel', velAttr);
  wGeo.setAttribute('aSpin', spinAttr);
  wGeo.setAttribute('aRand', randAttr);

  const wUniforms = { ...sharedFlash, uTime: { value: 0 } };
  const windowMesh = new THREE.Mesh(wGeo, new THREE.ShaderMaterial({
    uniforms: wUniforms, vertexShader: WINDOW_VS, fragmentShader: WINDOW_FS,
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
  }));
  windowMesh.name = 'turretWindow';
  windowMesh.frustumCulled = false;
  windowMesh.renderOrder = 1;
  windowMesh.visible = false;
  ctx.scene.add(windowMesh);

  // 2. Frozen breath (<= 6 sprites on half-res GLOW_LAYER, positioned from ctx.camera)
  const bGeo = new THREE.InstancedBufferGeometry().copy(new THREE.PlaneGeometry(1, 1));
  bGeo.instanceCount = MAX_PUFFS;

  const bPosSize = new Float32Array(MAX_PUFFS * 4);
  const bMeta = new Float32Array(MAX_PUFFS * 4);
  const bPosAttr = new THREE.InstancedBufferAttribute(bPosSize, 4);
  const bMetaAttr = new THREE.InstancedBufferAttribute(bMeta, 4);
  bGeo.setAttribute('aPosSize', bPosAttr);
  bGeo.setAttribute('aMeta', bMetaAttr);

  const bUniforms = { ...sharedFlash, uTime: { value: 0 }, uAmberCol: { value: new THREE.Color(0xe87a30) } };
  const breathMesh = new THREE.Mesh(bGeo, setGlowAdditive(new THREE.ShaderMaterial({
    uniforms: bUniforms, vertexShader: BREATH_VS, fragmentShader: BREATH_FS,
    side: THREE.DoubleSide, depthTest: false,
  })));
  breathMesh.name = 'turretBreath';
  breathMesh.frustumCulled = false;
  breathMesh.layers.set(GLOW_LAYER);
  breathMesh.renderOrder = 4;
  breathMesh.visible = false;
  ctx.plane.add(breathMesh);

  // Window sequence state
  let simTime = 0, seqActive = false, bundlesLeft = 0, bundleTimer = 0, writeSlot = 0, activeUntil = 0;
  const spawnLocal = new THREE.Vector3();

  function spawnBundle() {
    const side = (Math.random() - 0.5) * 1.2;
    spawnLocal.set(side, -0.35 - Math.random() * 0.45, 12.6 + Math.random() * 1.4);
    ctx.plane.updateMatrixWorld();
    spawnLocal.applyMatrix4(ctx.plane.matrixWorld);

    const baseIdx = writeSlot * BUNDLE_SIZE;
    writeSlot = (writeSlot + 1) % BUNDLE_COUNT;
    let maxLife = 0;

    for (let i = 0; i < BUNDLE_SIZE; i++) {
      const k = (baseIdx + i) * 4;
      const th = Math.random() * Math.PI * 2;
      const u = Math.random() * 2 - 1;
      const sr = Math.sqrt(Math.max(0, 1 - u * u));
      const spd = 2.0 + Math.pow(Math.random(), 0.7) * 6.8;

      aOrigin[k]     = spawnLocal.x + (Math.random() - 0.5) * 0.4;
      aOrigin[k + 1] = spawnLocal.y + (Math.random() - 0.5) * 0.25;
      aOrigin[k + 2] = spawnLocal.z + (Math.random() - 0.5) * 0.45;
      aOrigin[k + 3] = simTime + Math.random() * 0.14;

      aVel[k]     = sr * Math.cos(th) * spd * 1.5;
      aVel[k + 1] = u * spd * 1.0;
      aVel[k + 2] = (sr * Math.sin(th) * 0.7 + 0.8) * spd;
      aVel[k + 3] = 10.5 + Math.random() * 5.5;

      aSpin[k]     = (Math.random() < 0.5 ? -1 : 1) * (9.0 + Math.random() * 14.0);
      aSpin[k + 1] = (Math.random() - 0.5) * 7.5;
      aSpin[k + 2] = (Math.random() - 0.5) * 6.5;
      aSpin[k + 3] = Math.random() * Math.PI * 2;

      const life = 11.0 + Math.random() * 4.5;
      if (life > maxLife) maxLife = life;
      aRand[k]     = 1.55 + Math.random() * 1.25;
      aRand[k + 1] = 0.35 + Math.random() * 0.85;
      aRand[k + 2] = life;
      aRand[k + 3] = 0.80 + Math.random() * 0.48;
    }

    originAttr.needsUpdate = true;
    velAttr.needsUpdate = true;
    spinAttr.needsUpdate = true;
    randAttr.needsUpdate = true;
    activeUntil = Math.max(activeUntil, simTime + maxLife + 0.3);
  }

  function startWindow() {
    seqActive = true;
    bundlesLeft = BUNDLE_COUNT;
    bundleTimer = 0;
  }
  ctx.turretFx = { window: startWindow };

  // Breath puff state
  const puffs = Array.from({ length: MAX_PUFFS }, (_, i) => ({
    age: 10, life: 0.75, ox: 0, oy: 0, oz: 0, vx: 0, vy: 0, vz: 0,
    windX: 0, windY: 0, rot: 0, spin: 0, seed: (i + 0.37) / MAX_PUFFS,
  }));
  let breathCooldown = 1.7, windSign = 1;

  function triggerBreath() {
    windSign = Math.random() < 0.75 ? 1 : -1;
    for (let i = 0; i < MAX_PUFFS; i++) {
      const p = puffs[i];
      p.age = -i * 0.036;
      p.life = 0.62 + Math.random() * 0.22;
      p.ox = (Math.random() - 0.5) * 0.032;
      p.oy = -0.056 + (Math.random() - 0.5) * 0.014;
      p.oz = -0.24 - Math.random() * 0.025;
      p.vx = (Math.random() - 0.5) * 0.035;
      p.vy = 0.075 + Math.random() * 0.038;
      p.vz = -(0.24 + Math.random() * 0.11);
      p.windX = windSign * (0.24 + Math.random() * 0.18);
      p.windY = 0.06 + Math.random() * 0.08;
      p.rot = (Math.random() - 0.5) * 0.8;
      p.spin = windSign * (0.6 + Math.random() * 0.8);
      p.seed = Math.random();
    }
  }

  const windowTest = q.has('windowtest');
  let testFired = false, testTimer = 0;

  return {
    update(dt) {
      if (ctx.started) {
        simTime += dt;
        if (windowTest && !testFired && (testTimer += dt) >= 1.0) {
          testFired = true;
          startWindow();
        }
      }

      if (seqActive && (bundleTimer -= dt) <= 0 && bundlesLeft > 0) {
        spawnBundle();
        bundlesLeft--;
        bundleTimer = BUNDLE_INTERVAL + (Math.random() - 0.5) * 0.4;
        if (bundlesLeft <= 0) seqActive = false;
      }

      const isRear = ctx.view === 'rear';
      windowMesh.visible = isRear && simTime < activeUntil;
      if (windowMesh.visible) wUniforms.uTime.value = simTime;

      if (!isRear) { breathMesh.visible = false; return; }

      if (ctx.started && (breathCooldown -= dt) <= 0) {
        triggerBreath();
        breathCooldown = 3.2 + Math.random() * 0.8;
      }

      const lamp = ctx.inside?.cockpitLamp;
      if (lamp) bUniforms.uAmberCol.value.copy(lamp.color).multiplyScalar(Math.min(lamp.intensity, 1.8));
      bUniforms.uTime.value = simTime;

      let anyBreath = false;
      for (let i = 0; i < MAX_PUFFS; i++) {
        const p = puffs[i];
        p.age += dt;
        const k = i * 4;
        if (p.age <= 0 || p.age >= p.life) { bMeta[k] = 0; continue; }
        anyBreath = true;
        const u = p.age / p.life, a = p.age;
        const drag = (1 - Math.exp(-a * 2.6)) / 2.6, shear = a * a;

        bPosSize[k]     = p.ox + p.vx * drag + p.windX * shear;
        bPosSize[k + 1] = p.oy + p.vy * drag + p.windY * shear;
        bPosSize[k + 2] = p.oz + p.vz * drag;
        bPosSize[k + 3] = 0.068 + u * 0.125;

        const fadeOut = 1 - Math.max(0, (u - 0.22) / 0.78);
        bMeta[k]     = Math.min(1, u / 0.14) * fadeOut * fadeOut;
        bMeta[k + 1] = p.rot + p.spin * a;
        bMeta[k + 2] = 1.05 + u * 1.15;
        bMeta[k + 3] = p.seed;
      }

      breathMesh.visible = anyBreath;
      if (anyBreath) {
        breathMesh.position.copy(ctx.camera.position);
        breathMesh.quaternion.copy(ctx.camera.quaternion);
        bPosAttr.needsUpdate = true;
        bMetaAttr.needsUpdate = true;
      }
    },
  };
}

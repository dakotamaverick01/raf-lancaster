// Cabin air: drifting haze (cigarette smoke, oil and cordite fumes) and dust motes, lit by the cabin's
// own lamps and by flak/fires/searchlights (ctx.flash), so the air glows where the light is and stays
// black elsewhere. No live lights. 2 draws: haze sheets on the half-res GLOW_LAYER (big soft
// see-through, PLAN rule), dust motes as one full-res Points draw (tiny, additive).
// ?air=0 turns it off (A/B on the bench), ?air=2 doubles it (review).
import * as THREE from 'three';
import { GLOW_LAYER, setGlowAdditive } from '../core/glow.js';

// Per view: box the air fills (plane coords, forward = -Z), sheet count/size/opacity, mote count.
const AIR = {
  cockpit: { min: [-0.9, 0.7, -3.3], max: [0.9, 2.0, -1.3], sheets: 9, size: 0.9, alpha: 0.16, motes: 260 },
  nose:    { min: [-0.7, -0.1, -5.1], max: [0.7, 0.9, -3.7], sheets: 7, size: 0.7, alpha: 0.16, motes: 200 },
  aft:     { min: [-0.85, 0.35, -2.4], max: [0.85, 1.9, 0.75], sheets: 12, size: 1.0, alpha: 0.2, motes: 360 },
  rear:    { min: [-0.5, 0.7, 9.9], max: [0.5, 1.6, 10.5], sheets: 0, size: 0.5, alpha: 0.0, motes: 90 },
};

// Light the air gets, per vertex: lamp + dial glow pools (inverse-square-ish, cut at range), flak/fire
// flashes (whole cabin, scaled by the view's flash gain), a faint cold moon floor.
const LIGHT_GLSL = /* glsl */ `
uniform vec3 uLampPos, uLampCol, uGlowPos, uGlowCol;
uniform float uLampR, uGlowR;
uniform vec3 uFlashWarm, uFlashCold;
uniform float uFlashWarmStr, uFlashColdStr, uFlashGain;
vec3 airLight(vec3 p) {
  float dl = length(p - uLampPos) / uLampR;
  float dg = length(p - uGlowPos) / uGlowR;
  vec3 c = uLampCol * clamp(1.0 - dl, 0.0, 1.0) / (1.0 + 6.0 * dl * dl);
  c += uGlowCol * clamp(1.0 - dg, 0.0, 1.0) / (1.0 + 6.0 * dg * dg);
  c += (uFlashWarm * uFlashWarmStr + uFlashCold * uFlashColdStr) * uFlashGain * 0.22;
  return c + vec3(0.006, 0.009, 0.016);
}
`;

const DRIFT_GLSL = /* glsl */ `
uniform vec3 uMin, uMax;
uniform float uTime;
vec3 drift(vec3 seed, float speed) {
  vec3 span = uMax - uMin;
  vec3 p = seed * span;
  p.x += sin(uTime * 0.13 * speed + seed.y * 40.0) * 0.12;
  p.y += uTime * 0.018 * speed + sin(uTime * 0.21 * speed + seed.z * 30.0) * 0.05;
  p.z += uTime * 0.035 * speed;   // slipstream leaks pull the air slowly aft
  return uMin + mod(p, span);
}
`;

const HAZE_VS = /* glsl */ `
attribute vec4 aSeed;   // xyz position seed 0..1, w phase
uniform float uSize;
varying vec2 vU;
varying vec3 vLight;
varying float vPhase, vFade;
${LIGHT_GLSL}
${DRIFT_GLSL}
void main() {
  vU = uv;
  vPhase = aSeed.w;
  vec3 c = drift(aSeed.xyz, 0.6 + aSeed.w);
  vLight = airLight(c);
  vec4 mv = modelViewMatrix * vec4(c, 1.0);
  float s = uSize * (0.7 + 0.6 * aSeed.w);
  float a = uTime * 0.02 * (aSeed.w - 0.5) + (aSeed.w - 0.5) * 0.5;   // near level: smoke hangs in layers
  vec2 corner = mat2(cos(a), -sin(a), sin(a), cos(a)) * (position.xy * vec2(s * 2.2, s * 0.75));   // layered streaks, not puffs
  corner.y *= 0.6 + 0.4 * abs(cos(a));
  mv.xy += corner;
  // Fade sheets that wrap round the box edges and those right against the lens.
  vec3 e = min(c - uMin, uMax - c) / (uMax - uMin);
  vFade = smoothstep(0.0, 0.12, min(min(e.x, e.y), e.z)) * smoothstep(0.35, 1.0, -mv.z);
  gl_Position = projectionMatrix * mv;
}
`;

const HAZE_FS = /* glsl */ `
uniform float uAlpha, uTime;
varying vec2 vU;
varying vec3 vLight;
varying float vPhase, vFade;
float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + 1.0), f.x), f.y);
}
void main() {
  vec2 d = vU - 0.5;
  float r = length(d) * 2.0;
  if (r >= 1.0) discard;
  vec2 q = vU * vec2(4.5, 2.0) + vPhase * 17.0 + vec2(uTime * 0.02, -uTime * 0.015);
  float n = vn(q) * 0.65 + vn(q * 2.3 + 5.0) * 0.35;
  float a = (1.0 - r) * (1.0 - r) * smoothstep(0.35, 0.85, n) * uAlpha * vFade;
  // Unlit smoke barely dims what's behind it; lit smoke glows. (Dark smudges read as dirt on the lens.)
  float lum = dot(vLight, vec3(0.3, 0.5, 0.2));
  a *= clamp(lum * 10.0, 0.2, 1.0);
  gl_FragColor = vec4(vLight * 4.0, a);
}
`;

const DUST_VS = /* glsl */ `
attribute vec4 aSeed;
uniform float uPx;
varying vec3 vCol;
${LIGHT_GLSL}
${DRIFT_GLSL}
void main() {
  vec3 p = drift(aSeed.xyz, 0.5 + aSeed.w * 1.5);
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  float tw = 0.55 + 0.45 * sin(uTime * (1.5 + aSeed.w * 3.0) + aSeed.w * 40.0);   // motes catch the light as they turn
  vec3 L = airLight(p);
  vCol = L * L * tw * 6.0;   // squared: motes show in the lamp pool and in flak light, vanish in the dark
  gl_PointSize = clamp(uPx * (0.5 + aSeed.w) / -mv.z, 1.0, 3.5);
  gl_Position = projectionMatrix * mv;
}
`;

const DUST_FS = /* glsl */ `
varying vec3 vCol;
void main() {
  float r = length(gl_PointCoord - 0.5) * 2.0;
  if (r >= 1.0) discard;
  gl_FragColor = vec4(vCol * (1.0 - r * r), 0.0);
}
`;

function seeds(n) {
  const a = new Float32Array(n * 4);
  for (let i = 0; i < a.length; i++) a[i] = Math.random();
  return a;
}

// One air volume per seat, all built at load; only the current seat's is drawn (S4 cuts switch ctx.view).
export function create(ctx) {
  const q = new URLSearchParams(location.search);
  const amt = q.has('air') ? parseFloat(q.get('air')) : 1;
  if (!(amt > 0)) return { update() {} };
  const [, instGlow, lamp] = ctx.inside?.lights || [];
  const seats = {};
  for (const view of Object.keys(AIR)) seats[view] = buildSeat(ctx, view, AIR[view], amt, instGlow, lamp);
  ctx.air = { show(v) { for (const view in seats) for (const o of seats[view].objs) o.visible = view === v; } };
  return {
    update(dt, t) {
      for (const view in seats) {
        const s = seats[view], on = view === ctx.view;
        if (s.objs[0].visible !== on) for (const o of s.objs) o.visible = on;
        if (!on) continue;
        s.shared.uTime.value = t;
        // The lamp flickers (lanc-inside.js) and moves at a cut: follow it so the air breathes with it.
        if (lamp) { s.shared.uLampCol.value.copy(lamp.color).multiplyScalar(lamp.intensity); s.shared.uLampPos.value.copy(lamp.position); }
        if (instGlow) { s.shared.uGlowCol.value.copy(instGlow.color).multiplyScalar(instGlow.intensity); s.shared.uGlowPos.value.copy(instGlow.position); }
      }
    },
  };
}

function buildSeat(ctx, view, cfg, amt, instGlow, lamp) {
  const fu = ctx.flashUniforms || {};
  const col = (l) => (l ? l.color.clone().multiplyScalar(l.intensity) : new THREE.Color(0));
  const shared = {
    uLampPos: { value: lamp ? lamp.position.clone() : new THREE.Vector3() },
    uLampCol: { value: col(lamp) },
    uLampR: { value: Math.min(lamp?.distance || 1.5, 1.5) },   // the air only glows near the lamp
    uGlowPos: { value: instGlow ? instGlow.position.clone() : new THREE.Vector3() },
    uGlowCol: { value: col(instGlow) },
    uGlowR: { value: Math.min(instGlow?.distance || 1.2, 1.2) },
    uFlashWarm: fu.uFlashWarm || { value: new THREE.Color(0) },
    uFlashCold: fu.uFlashCold || { value: new THREE.Color(0) },
    uFlashWarmStr: fu.uFlashWarmStr || { value: 0 },
    uFlashColdStr: fu.uFlashColdStr || { value: 0 },
    uFlashGain: fu.uFlashGain || { value: 1 },
    uMin: { value: new THREE.Vector3(...cfg.min) },
    uMax: { value: new THREE.Vector3(...cfg.max) },
    uTime: { value: 0 },
  };
  const parent = view === 'rear' ? (ctx.inside?.rearGroup || ctx.plane) : (ctx.inside?.forwardGroup || ctx.plane);
  const objs = [];

  if (cfg.sheets > 0) {
    const n = Math.round(cfg.sheets * Math.min(amt, 2));
    const geo = new THREE.InstancedBufferGeometry().copy(new THREE.PlaneGeometry(1, 1));
    geo.instanceCount = n;
    geo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seeds(n), 4));
    const mat = new THREE.ShaderMaterial({
      uniforms: { ...shared, uSize: { value: cfg.size }, uAlpha: { value: cfg.alpha * Math.min(amt, 2) } },
      vertexShader: HAZE_VS, fragmentShader: HAZE_FS,
      transparent: true, depthWrite: false, side: THREE.DoubleSide,
    });
    const haze = new THREE.Mesh(geo, mat);
    haze.name = 'cabinHaze';
    haze.frustumCulled = false;
    haze.layers.set(GLOW_LAYER);   // half-res, composited before bloom
    haze.renderOrder = 3;
    objs.push(haze);
  }

  const nm = Math.round(cfg.motes * amt);
  const dgeo = new THREE.BufferGeometry();
  dgeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(nm * 3), 3));
  dgeo.setAttribute('aSeed', new THREE.BufferAttribute(seeds(nm), 4));
  const dmat = setGlowAdditive(new THREE.ShaderMaterial({
    uniforms: { ...shared, uPx: { value: 2.6 * ctx.renderer.getPixelRatio() } },
    vertexShader: DUST_VS, fragmentShader: DUST_FS,
  }));
  const dust = new THREE.Points(dgeo, dmat);
  dust.name = 'cabinDust';
  dust.frustumCulled = false;
  dust.renderOrder = 3;
  objs.push(dust);

  parent.add(...objs);
  return { objs, shared };
}

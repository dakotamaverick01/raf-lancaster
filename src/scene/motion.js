// Aircraft movement: gentle roll, pitch, heave, and Merlin engine vibration on ctx.plane.
// Simplified from Whiskey 7's motion.js; later stages trigger bumps via ctx.motion.bump().
import * as THREE from 'three';

const wave = (t, a, b, c) => (Math.sin(t * a) * 0.5 + Math.sin(t * b + 1.7) * 0.3 + Math.sin(t * c + 4.1) * 0.2);

const ROLL = THREE.MathUtils.degToRad(1.15);
const PITCH = THREE.MathUtils.degToRad(0.45);
const HEAVE = 0.032;
const BUZZ = 0.0011;

const KICK_W = 24;
const KICK_ZETA = 0.36;
const KICK_VSCALE = 38;
const KICK_ROLL = THREE.MathUtils.degToRad(1.3);
const KICK_PITCH = THREE.MathUtils.degToRad(0.8);
const KICK_HEAVE = -0.035;

const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);

function stepSpring(s, dt) {
  const steps = Math.max(1, Math.ceil(dt / 0.008));
  const h = dt / steps;
  const w2 = KICK_W * KICK_W;
  const damp = 2 * KICK_ZETA * KICK_W;
  for (let i = 0; i < steps; i++) {
    const a = -w2 * s.x - damp * s.v;
    s.v += a * h;
    s.x += s.v * h;
  }
  if (Math.abs(s.x) < 1e-5 && Math.abs(s.v) < 1e-4) { s.x = 0; s.v = 0; }
}

export function create(ctx) {
  const plane = ctx.plane;
  const lastBump = { strength: 0, time: 0, near: 0 };
  const state = {
    intensity: new URLSearchParams(location.search).has('still') ? 0 : 1,
    jolt: 0,
    bumpId: 0,
    lastBump,
  };
  ctx.motion = state;

  const sRoll = { x: 0, v: 0 };
  const sPitch = { x: 0, v: 0 };
  const sHeave = { x: 0, v: 0 };
  let lastT = 0;

  state.bump = (strength = 1, info) => {
    state.jolt = Math.min(3, state.jolt + strength);
    const near = info?.near !== undefined
      ? clamp(info.near, 0, 1)
      : clamp((strength - 0.4) / 1.2, 0, 1);
    state.bumpId += 1;
    lastBump.strength = strength;
    lastBump.time = lastT;
    lastBump.near = near;

    const kKick = clamp((strength - 0.2) / 1.4, 0, 1.2);
    if (kKick > 0) {
      const dir = info?.pan ? (info.pan > 0 ? -1 : 1) : (Math.random() < 0.5 ? 1 : -1);
      const pDir = Math.random() < 0.5 ? 1 : -1;
      sRoll.v += dir * KICK_ROLL * kKick * KICK_VSCALE;
      sPitch.v += pDir * KICK_PITCH * kKick * (0.6 + Math.random() * 0.4) * KICK_VSCALE;
      sHeave.v += KICK_HEAVE * kKick * KICK_VSCALE;
    }
  };

  return {
    update(dt, t) {
      lastT = t;
      const k = state.intensity;
      state.jolt *= Math.exp(-dt * 2.5);
      const j = state.jolt;
      if (sRoll.x || sRoll.v) stepSpring(sRoll, dt);
      if (sPitch.x || sPitch.v) stepSpring(sPitch, dt);
      if (sHeave.x || sHeave.v) stepSpring(sHeave, dt);

      plane.rotation.z = (wave(t, 0.31, 0.53, 0.97) * ROLL + Math.sin(t * 9) * j * 0.01) * (k + j * 0.5) + sRoll.x;
      plane.rotation.x = wave(t, 0.43, 0.71, 1.31) * PITCH * k + sPitch.x;
      plane.position.y = wave(t, 0.62, 1.07, 1.73) * HEAVE * k + Math.sin(t * 13) * j * 0.02
        + (Math.sin(t * 157) + Math.sin(t * 211)) * BUZZ * Math.min(k, 1) + sHeave.x;
    },
  };
}

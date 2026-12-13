// Code animation layer for skinned crew men (NEON-046, NEON-055): per-man energy
// & body profiles, breathing, multi-curve sway (seated & standing), delayed
// 3-shape flak flinches, door-to-front red-light look ripple, and micro-life.
import * as THREE from 'three';
import { initFlinch, createFlinch } from './crew-flinch.js';

const PI2 = Math.PI * 2;
const DEG = Math.PI / 180;
const YAW_MAX = 70 * DEG;
const PITCH_MAX = 35 * DEG;
const EYE_H = 0.74;
const STAND_EYE_H = 1.52;
const CALM = 0.67;
const E_SCALE = { still: 0.3, calm: 0.6, restless: 1.0 };
const DOOR_Z = 2.6;
const SPAN_Z = 5.2;

const smooth = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);

const _eu = new THREE.Euler();
const _dq = new THREE.Quaternion();
const _dir = new THREE.Vector3();
const _invQ = new THREE.Quaternion();
const _rotY = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), -Math.PI / 2);
const _target = new THREE.Vector3();
const _jmTarget = new THREE.Vector3(0, 1.05, -2.5);

function addRot(bone, rx, ry, rz) {
  if (!bone || (!rx && !ry && !rz)) return;
  _dq.setFromEuler(_eu.set(rx, ry, rz, 'XYZ'));
  bone.quaternion.multiply(_dq);
}

function makeRng(s) {
  return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
}

export function createCrewLayer(ctx) {
  let prevRoll = ctx.plane?.rotation?.z ?? 0;
  let flakStarted = false, layerT = 0;
  let restlessN = 0, stillN = 0, braceN = 0, manN = 0;
  const stepRand = makeRng(19440606);
  const flinch = createFlinch(ctx);

  function pickEnergy(idle, rand) {
    const r = rand();
    if (idle === 'idle_stoic' || idle.startsWith('idle_pray')) {
      if (stillN < 7 && r < 0.8) { stillN++; return 'still'; }
      return 'calm';
    }
    if (idle.startsWith('idle_sleep') || idle === 'idle_jumpmaster') return 'calm';
    if (idle === 'idle_window' || idle === 'idle_eat') {
      if (stillN < 7 && r < 0.48) { stillN++; return 'still'; }
      return 'calm';
    }
    if (restlessN < 5 && r < 0.68) { restlessN++; return 'restless'; }
    return 'calm';
  }

  function initMan(man, rand) {
    const bones = {};
    man.root.traverse((o) => { if (o.isBone) bones[o.name] = o; });
    man.bones = bones;
    manN++;

    const idle = man.idle || '';
    const isJM = man.seat === 'Jumpmaster' || idle === 'idle_jumpmaster';
    const isSleep = idle.startsWith('idle_sleep');
    const isStoic = idle === 'idle_stoic';
    const isNerv = idle === 'idle_nervous' || idle === 'idle_fidget';
    const energy = pickEnergy(idle, rand);
    const brace = isStoic || (!isSleep && braceN < 7 && rand() < 0.28);
    if (brace) braceN++;

    const breathHz = (isNerv ? 15 + rand() * 5 : (isSleep || isStoic) ? 9.5 + rand() * 3.5 : 11.5 + rand() * 5) / 60;
    const breathGain = isNerv ? 0.6 + rand() * 0.35 : (isSleep || isStoic) ? 1.05 + rand() * 0.45 : 0.75 + rand() * 0.55;
    const swayGain = isSleep ? 1.1 + rand() * 0.3 : brace ? 0.4 + rand() * 0.38 : 0.65 + rand() * 0.6;
    const swayLag = isSleep ? 0.28 + rand() * 0.17 : brace ? 0.05 + rand() * 0.16 : 0.10 + rand() * 0.30;

    const doorFrac = clamp((DOOR_Z - (man.holder?.position?.z ?? 0)) / SPAN_Z, 0, 1);
    const firstRedDelay = isJM
      ? 0.12 + rand() * 0.18
      : Math.max(0.06, 0.14 + doorFrac * 8.0 * 0.21 + (rand() - 0.5) * 0.38);

    man.layer = {
      energy, eScale: E_SCALE[energy], brace, isJM, doorFrac,
      breathPhase: rand() * PI2, breathHz, breathGain,
      swayGain, swayLag, headLag: 0.14 + rand() * 0.20,
      swayRoll: 0, swayPitch: 0, headRoll: 0, headPitch: 0, rollCatch: 0,
      nf1: (0.10 + rand() * 0.08) * PI2, nf2: (0.19 + rand() * 0.10) * PI2, nf3: (0.30 + rand() * 0.10) * PI2,
      np1: rand() * PI2, np2: rand() * PI2, np3: rand() * PI2,
      lookPhase: 'idle', lookTimer: rand() * 1.5, lookWeight: 0,
      lookHoldDur: 2.0 + rand() * 2.2, lookRestDur: 8.0 + rand() * 7.0,
      firstRedDelay, doorFirst: !isJM && rand() < 0.25, doorDone: false, doorBlend: 0, doorHold: 0,
      microPhase: 'wait', microTimer: 2.0 + rand() * 6.5, microDur: 0.45, microHold: 1.2,
      microWeight: 0, microYaw: 0, microTilt: 0,
    };
    initFlinch(man.layer, manN, energy, isNerv, rand);
  }

  function isJumpLightRed() {
    const mats = ctx.cabin?.materials;
    if (!mats) return false;
    return (mats.redLamp?.color?.r ?? 0) > 0.05 && (mats.greenLamp?.color?.g ?? 0) < 0.2;
  }

  function stepTimers(men, dt) {
    layerT += dt;
    const motion = ctx.motion;
    const look = ctx.lighting?.look;
    if (look === 'c' || look === 'b' || (motion?.intensity ?? 1) >= 2.2) flakStarted = true;

    flinch.stepTimers(men, dt);

    const tRoll = ctx.plane?.rotation?.z ?? 0;
    const tPitch = ctx.plane?.rotation?.x ?? 0;
    const rollRate = dt > 0.001 ? Math.abs(tRoll - prevRoll) / dt : 0;
    prevRoll = tRoll;
    const hardRoll = rollRate > 0.045 || Math.abs(tRoll) > 0.032;
    const redOn = isJumpLightRed();

    for (let i = 0; i < men.length; i++) {
      const m = men[i];
      if (!m.holder.visible) continue;
      const st = m.layer;
      if (!st) continue;

      // 1. Breathing
      st.breathPhase = (st.breathPhase + dt * st.breathHz * (flakStarted ? 1.38 : 1) * PI2) % PI2;

      // 2. Torso sway lag + independent head settle + braced shoulder catch
      const kB = 1 - Math.exp(-dt / st.swayLag);
      st.swayRoll += (tRoll - st.swayRoll) * kB;
      st.swayPitch += (tPitch - st.swayPitch) * kB;
      const kH = 1 - Math.exp(-dt / st.headLag);
      st.headRoll += (st.swayRoll - st.headRoll) * kH;
      st.headPitch += (st.swayPitch - st.headPitch) * kH;
      if (st.brace && st.energy !== 'still') {
        const tgt = hardRoll ? clamp(Math.abs(tRoll) * 14, 0, 1) : 0;
        st.rollCatch += (tgt - st.rollCatch) * (1 - Math.exp(-dt * (hardRoll ? 5 : 2.8)));
      } else st.rollCatch *= Math.exp(-dt * 4);

      const sleeping = m.idle && m.idle.startsWith('idle_sleep');

      // 4. Red light look-up ripple
      if (redOn) {
        if (st.lookPhase === 'idle') {
          st.lookPhase = 'wait'; st.lookTimer = st.firstRedDelay;
          st.doorBlend = st.doorFirst && !st.doorDone ? 1 : 0;
          st.doorHold = 0.95 + stepRand() * 0.35;
        }
        st.lookTimer -= dt;
        if (st.lookPhase === 'wait' && st.lookTimer <= 0) { st.lookPhase = 'up'; st.lookTimer = 0.65; }
        else if (st.lookPhase === 'up') {
          st.lookWeight = smooth(1 - st.lookTimer / 0.65);
          if (st.lookTimer <= 0) { st.lookWeight = 1; st.lookPhase = 'hold'; st.lookTimer = st.lookHoldDur; }
        } else if (st.lookPhase === 'hold') {
          if (st.doorBlend > 0) {
            st.doorHold -= dt;
            if (st.doorHold <= 0) {
              st.doorBlend = Math.max(0, st.doorBlend - dt / 0.45);
              if (st.doorBlend === 0) st.doorDone = true;
            }
          }
          if (st.lookTimer <= 0) { st.lookPhase = 'down'; st.lookTimer = 0.65; }
        } else if (st.lookPhase === 'down') {
          st.lookWeight = smooth(Math.max(0, st.lookTimer / 0.65));
          if (st.lookTimer <= 0) { st.lookWeight = 0; st.lookPhase = 'rest'; st.lookTimer = st.lookRestDur; }
        } else if (st.lookPhase === 'rest' && st.lookTimer <= 0) { st.lookPhase = 'up'; st.lookTimer = 0.65; }
      } else {
        st.lookPhase = 'idle';
        st.lookWeight = Math.max(0, st.lookWeight - dt * 2);
      }

      // 5. Micro-life (small eased head turn/tilt every 3-9 s; off for still men)
      const oneOff = m.action && m.action.getEffectiveWeight() < 0.85;
      if (st.energy === 'still' || sleeping || oneOff || st.lookWeight > 0.15) {
        st.microWeight = Math.max(0, st.microWeight - dt * 2.5);
        if (st.microPhase !== 'wait' && st.microWeight <= 0.001) { st.microPhase = 'wait'; st.microTimer = 3 + stepRand() * 6; }
      } else {
        st.microTimer -= dt;
        if (st.microPhase === 'wait' && st.microTimer <= 0) {
          const deg = (5 + stepRand() * 10) * DEG, s = stepRand() < 0.5 ? 1 : -1, tilt = stepRand() < 0.35;
          st.microYaw = tilt ? s * deg * 0.35 : s * deg;
          st.microTilt = tilt ? s * deg * 0.65 : s * deg * 0.2;
          st.microDur = 0.3 + stepRand() * 0.3; st.microHold = 0.9 + stepRand() * 1.6;
          st.microPhase = 'in'; st.microTimer = st.microDur;
        } else if (st.microPhase === 'in') {
          st.microWeight = smooth(1 - st.microTimer / st.microDur);
          if (st.microTimer <= 0) { st.microWeight = 1; st.microPhase = 'hold'; st.microTimer = st.microHold; }
        } else if (st.microPhase === 'hold' && st.microTimer <= 0) {
          st.microPhase = 'out'; st.microTimer = st.microDur;
        } else if (st.microPhase === 'out') {
          st.microWeight = smooth(Math.max(0, st.microTimer / st.microDur));
          if (st.microTimer <= 0) { st.microWeight = 0; st.microPhase = 'wait'; st.microTimer = 3 + stepRand() * 6; }
        }
      }
    }
  }

  function applyMan(man) {
    const b = man.bones, st = man.layer;
    if (!b || !st) return;
    const eGain = st.eScale * CALM;

    // 1. Breathing
    const br = (0.5 - 0.5 * Math.cos(st.breathPhase)) * st.breathGain * eGain;
    addRot(b.spine_02, -0.032 * br, 0, 0);
    addRot(b.spine_03, -0.025 * br, 0, 0);

    // 2. Multi-curve sway (seated or standing C3)
    const sideSign = man.side < 0 ? 1 : -1;
    let nR = 0, nP = 0;
    if (st.energy !== 'still') {
      const t = layerT;
      nR = (Math.sin(t * st.nf1 + st.np1) * 0.50 + Math.sin(t * st.nf2 + st.np2) * 0.32 + Math.sin(t * st.nf3 + st.np3) * 0.18) * 0.015;
      nP = (Math.sin(t * st.nf2 + st.np3) * 0.55 + Math.sin(t * st.nf3 + st.np1) * 0.45) * 0.011;
    }
    const sc = st.swayGain * eGain;
    const lF = sideSign * (st.swayRoll + nR) * 2.4 * sc;
    const lS = (st.swayPitch + nP) * 2.0 * sc;
    const hF = sideSign * (st.headRoll + nR * 0.7) * 2.4 * sc;
    const hS = (st.headPitch + nP * 0.7) * 2.0 * sc;

    if (man.c3) {
      const kf = Math.abs(lF) * 0.45 + Math.abs(lS) * 0.35;
      addRot(b.pelvis, lF * 0.25, 0, lS * 0.35);
      addRot(b.thigh_l, -kf, 0, -lS * 0.22); addRot(b.calf_l, kf * 1.75, 0, 0); addRot(b.foot_l, -kf * 0.75, 0, lS * 0.18);
      addRot(b.thigh_r, -kf, 0, -lS * 0.22); addRot(b.calf_r, kf * 1.75, 0, 0); addRot(b.foot_r, -kf * 0.75, 0, lS * 0.18);
      addRot(b.spine_02, lF * 0.22, 0, -lS * 0.18);
      addRot(b.Head, -hF * 0.18, 0, -hS * 0.18);
    } else if (st.brace) {
      addRot(b.spine_02, lF * 0.30, 0, lS * 0.30);
      addRot(b.spine_03, lF * 0.20, 0, lS * 0.20);
      addRot(b.neck_01, -hF * 0.16, 0, -hS * 0.18);
      addRot(b.Head, -hF * 0.20, 0, -hS * 0.22);
      if (st.rollCatch > 0.01) {
        const c = st.rollCatch * 0.06 * eGain;
        addRot(b.clavicle_l, c * 0.4, 0, c); addRot(b.clavicle_r, c * 0.4, 0, -c);
      }
    } else {
      addRot(b.spine_02, lF * 0.55, 0, lS * 0.55);
      addRot(b.spine_03, lF * 0.35, 0, lS * 0.35);
      addRot(b.neck_01, hF * 0.22, 0, hS * 0.22);
      addRot(b.Head, hF * 0.16, 0, hS * 0.16);
    }

    // 3. Delayed 3-shape flak flinch (crew-flinch.js)
    flinch.applyMan(man, addRot, eGain);

    // 4. Red-light look-up ripple (JM looks down stick; ~1/4 look at door first)
    if (st.lookWeight > 0.001 && ctx.cabin?.jumpLightPos) {
      if (st.isJM) _target.copy(_jmTarget);
      else if (st.doorBlend > 0.001 && ctx.cabin.doorPos) _target.copy(ctx.cabin.jumpLightPos).lerp(ctx.cabin.doorPos, st.doorBlend);
      else _target.copy(ctx.cabin.jumpLightPos);
      const sz = man.holder.scale.y || 1;
      const eyeH = man.c3 ? STAND_EYE_H : EYE_H;
      _dir.set(_target.x - man.holder.position.x, _target.y - (man.holder.position.y + eyeH * sz), _target.z - man.holder.position.z);
      _invQ.copy(man.holder.quaternion).invert();
      _dir.applyQuaternion(_invQ).applyQuaternion(_rotY);
      const yaw = clamp(Math.atan2(_dir.x, _dir.z), -YAW_MAX, YAW_MAX) * st.lookWeight;
      const pitch = clamp(-Math.atan2(_dir.y, Math.hypot(_dir.x, _dir.z)), -PITCH_MAX, PITCH_MAX) * st.lookWeight;
      addRot(b.neck_01, pitch * 0.4, yaw * 0.4, 0);
      addRot(b.Head, pitch * 0.6, yaw * 0.6, 0);
    }

    // 5. Micro-life (active seated and standing)
    if (st.microWeight > 0.001) {
      const ms = st.microWeight * eGain;
      addRot(b.neck_01, 0, st.microYaw * ms * 0.35, st.microTilt * ms * 0.35);
      addRot(b.Head, 0, st.microYaw * ms * 0.65, st.microTilt * ms * 0.65);
    }
  }

  return { initMan, stepTimers, applyMan };
}

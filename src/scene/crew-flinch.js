// Delayed 3-shape flak flinch for skinned crew men (split from crew-layer.js, NEON-056):
// Triggers on ctx.motion.bumpId using lastBump.near so men react AFTER the shudder,
// unevenly (far ~1/4 awake, mid ~1/2, close all awake), with staggered start times
// so no two men ever start on the same frame.
const SHAPES = ['duck', 'brace', 'grab'];
const MIN_GAP = 0.018;    // > 1 frame at 60 fps so no two men start together

const smooth = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);

// Deterministic seeded float in [0, 1) per (bumpId, manIndex, salt).
function hash01(bumpId, idx, salt) {
  let h = Math.imul(bumpId + 1, 374761393)
    ^ Math.imul(idx + 1, 668265263)
    ^ Math.imul(salt + 1, 1597334677);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

export function initFlinch(st, manN, energy, isNerv, rand) {
  st.manIndex = manN;
  st.flinchGain = energy === 'still'
    ? 0.5 + rand() * 0.3
    : isNerv ? 0.95 + rand() * 0.45 : 0.65 + rand() * 0.55;
  st.flinchShape = SHAPES[(manN + Math.floor(rand() * 3)) % 3];
  st.flinchDir = rand() < 0.5 ? 1 : -1;
  st.flinchDur = 0.38 + rand() * 0.18;
  st.flinchDelay = -1;
  st.flinchPending = 0;
  st.flinchAge = -1;
  st.flinchAmp = 0;
}

export function createFlinch(ctx) {
  let lastBumpId = ctx.motion?.bumpId ?? 0;
  // Pre-allocated scratch buffers for staggering start delays (zero per-frame allocs).
  const trigIdx = [];
  const trigDelay = [];
  const trigAmp = [];

  function scheduleBump(men, bumpId, near) {
    trigIdx.length = 0;
    trigDelay.length = 0;
    trigAmp.length = 0;

    for (let i = 0; i < men.length; i++) {
      const m = men[i];
      if (!m.holder.visible) continue;
      const st = m.layer;
      if (!st) continue;
      // Sleepers still skip until woken.
      if (m.idle && m.idle.startsWith('idle_sleep')) continue;

      const idx = st.manIndex ?? i;
      const isStill = st.energy === 'still';

      // Who flinches: far (<0.3) ~1/4 awake, mid (0.3..0.7) ~1/2, close (>0.7) everyone awake.
      let prob;
      if (near > 0.7) prob = 1.0;
      else if (near >= 0.3) prob = isStill ? 0.38 : 0.58;
      else prob = isStill ? 0.12 : 0.28;

      if (hash01(bumpId, idx, 1) >= prob) continue;

      // Amplitude scales with proximity: small far, medium mid, bigger close.
      const baseAmp = near < 0.3
        ? 0.35 + (near / 0.3) * 0.25
        : near <= 0.7
          ? 0.60 + ((near - 0.3) / 0.4) * 0.45
          : 1.05 + ((near - 0.7) / 0.3) * 0.45;
      const amp = baseAmp * st.flinchGain * (0.75 + hash01(bumpId, idx, 2) * 0.45);

      // Delay 0.12-0.60 s: earlier for close bursts and men nearest the door; still men later.
      const rawDelay = clamp(
        0.12
        + (1 - near) * 0.12
        + st.doorFrac * 0.14
        + hash01(bumpId, idx, 3) * 0.16
        + (isStill ? 0.08 : 0),
        0.12,
        0.56,
      );

      trigIdx.push(i);
      trigDelay.push(rawDelay);
      trigAmp.push(amp);
    }

    // Insertion-sort triggered men by delay so we can guarantee >= MIN_GAP between any two starts.
    const n = trigIdx.length;
    for (let a = 1; a < n; a++) {
      const kIdx = trigIdx[a], kDel = trigDelay[a], kAmp = trigAmp[a];
      let b = a - 1;
      while (b >= 0 && trigDelay[b] > kDel) {
        trigIdx[b + 1] = trigIdx[b];
        trigDelay[b + 1] = trigDelay[b];
        trigAmp[b + 1] = trigAmp[b];
        b--;
      }
      trigIdx[b + 1] = kIdx;
      trigDelay[b + 1] = kDel;
      trigAmp[b + 1] = kAmp;
    }

    let prev = -1;
    for (let k = 0; k < n; k++) {
      let d = trigDelay[k];
      if (prev >= 0 && d < prev + MIN_GAP) {
        d = prev + MIN_GAP + hash01(bumpId, trigIdx[k], 4) * 0.005;
      }
      if (d > 0.60) d = 0.60;
      prev = d;

      const st = men[trigIdx[k]].layer;
      st.flinchDelay = st.flinchDelay < 0 ? d : Math.min(st.flinchDelay, d);
      st.flinchPending = Math.max(st.flinchPending, trigAmp[k]);
    }
  }

  function stepTimers(men, dt) {
    const motion = ctx.motion;
    const bumpId = motion?.bumpId ?? 0;
    if (bumpId !== lastBumpId) {
      lastBumpId = bumpId;
      const lb = motion.lastBump;
      if (lb && lb.strength >= 0.35) {
        scheduleBump(men, bumpId, clamp(lb.near, 0, 1));
      }
    }

    for (let i = 0; i < men.length; i++) {
      const m = men[i];
      if (!m.holder.visible) continue;
      const st = m.layer;
      if (!st) continue;
      if (st.flinchDelay > 0) {
        st.flinchDelay -= dt;
        if (st.flinchDelay <= 0) {
          st.flinchDelay = -1;
          st.flinchAge = 0;
          st.flinchAmp = st.flinchPending;
          st.flinchPending = 0;
        }
      } else if (st.flinchAge >= 0) {
        st.flinchAge += dt;
        if (st.flinchAge >= st.flinchDur) {
          st.flinchAge = -1;
          st.flinchAmp = 0;
        }
      }
    }
  }

  function applyMan(man, addRot, eGain) {
    const b = man.bones, st = man.layer;
    if (!b || !st || st.flinchAge < 0) return;

    const p = st.flinchAge / st.flinchDur;
    const env = p < 0.22 ? smooth(p / 0.22) : Math.pow(Math.max(0, 1 - (p - 0.22) / 0.78), 1.45);
    const f = env * st.flinchAmp * eGain;

    if (st.flinchShape === 'duck') {
      addRot(b.Head, 0.24 * f, 0, 0); addRot(b.neck_01, 0.11 * f, 0, 0); addRot(b.spine_03, 0.05 * f, 0, 0);
      addRot(b.clavicle_l, 0.04 * f, 0, 0.18 * f); addRot(b.clavicle_r, 0.04 * f, 0, -0.18 * f);
    } else if (st.flinchShape === 'brace') {
      const d = st.flinchDir;
      addRot(b.spine_02, -0.04 * f, 0, 0); addRot(b.spine_03, 0.03 * f, 0, 0);
      addRot(b.neck_01, 0.06 * f, d * 0.14 * f, 0);
      addRot(b.Head, 0.08 * f, d * 0.22 * f, -d * 0.06 * f);
      addRot(b.upperarm_l, 0.14 * f, 0, -0.10 * f); addRot(b.lowerarm_l, 0.20 * f, 0, 0);
      addRot(b.upperarm_r, 0.14 * f, 0, 0.10 * f); addRot(b.lowerarm_r, 0.20 * f, 0, 0);
    } else {
      const d = st.flinchDir, L = d > 0;
      addRot(b.Head, 0.12 * f, d * 0.10 * f, 0); addRot(b.neck_01, 0.06 * f, 0, 0);
      addRot(b.spine_03, 0.04 * f, 0, -d * 0.05 * f);
      addRot(L ? b.clavicle_l : b.clavicle_r, 0.06 * f, 0, d * 0.22 * f);
      addRot(L ? b.upperarm_l : b.upperarm_r, -0.22 * f, 0, d * 0.12 * f);
      addRot(L ? b.lowerarm_l : b.lowerarm_r, 0.26 * f, 0, 0);
      addRot(L ? b.clavicle_r : b.clavicle_l, 0.02 * f, 0, -d * 0.06 * f);
    }
  }

  return { stepTimers, applyMan };
}

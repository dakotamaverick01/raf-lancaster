// Camera-only flak shudder: short 18-30 Hz rotational and positional impulse on top of look controls.
// Simplified from Whiskey 7's shake.js. ?noshake disables camera shake.
const DEG = Math.PI / 180;
const ATTACK = 0.025;
const MAX_ROT = 0.8 * DEG;
const FAR_ROT = 0.12 * DEG;
const MAX_POS = 0.01;
const FAR_POS = 0.0014;
const TABLE_LEN = 256;

const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);

const NOISE = new Float32Array(TABLE_LEN);
{
  let s = 19440606;
  for (let i = 0; i < TABLE_LEN; i++) {
    s = (s * 16807) % 2147483647;
    NOISE[i] = ((s - 1) / 2147483646) * 2 - 1;
  }
}

function sampleNoise(x) {
  const i0 = Math.floor(x) & (TABLE_LEN - 1);
  const i1 = (i0 + 1) & (TABLE_LEN - 1);
  const f = x - Math.floor(x);
  const u = f * f * (3 - 2 * f);
  return NOISE[i0] + (NOISE[i1] - NOISE[i0]) * u;
}

function shudder3(t, seed) {
  return (
    sampleNoise(t * 19.3 + seed) * 0.95 +
    sampleNoise(t * 24.7 + seed * 1.73 + 31.4) * 0.60 +
    sampleNoise(t * 29.1 + seed * 2.41 + 87.9) * 0.35
  );
}

export function create(ctx) {
  const disabled = new URLSearchParams(location.search).has('noshake');
  const cam = ctx.camera;

  const slots = [
    { active: false, age: 0, decay: 0.2, rotAmp: 0, posAmp: 0, seed: 0 },
    { active: false, age: 0, decay: 0.2, rotAmp: 0, posAmp: 0, seed: 0 },
    { active: false, age: 0, decay: 0.2, rotAmp: 0, posAmp: 0, seed: 0 },
  ];
  let slotIdx = 0;
  let lastBumpId = ctx.motion?.bumpId ?? 0;

  ctx.shake = { disabled };
  if (disabled) return { update() {} };

  return {
    update(dt, t) {
      const motion = ctx.motion;
      if (motion && motion.bumpId !== lastBumpId) {
        lastBumpId = motion.bumpId;
        const lb = motion.lastBump;
        if (lb && lb.strength >= 0.35) {
          const near = clamp(lb.near, 0, 1);
          const curve = Math.pow(near, 1.25);
          const s = slots[slotIdx];
          slotIdx = (slotIdx + 1) % slots.length;
          s.active = true;
          s.age = 0;
          s.decay = 0.20 + 0.15 * near;
          s.rotAmp = FAR_ROT + (MAX_ROT - FAR_ROT) * curve;
          s.posAmp = FAR_POS + (MAX_POS - FAR_POS) * curve;
          s.seed = (lastBumpId * 17.37) % TABLE_LEN;
        }
      }

      let rx = 0, ry = 0, rz = 0;
      let ox = 0, oy = 0, oz = 0;
      for (let i = 0; i < slots.length; i++) {
        const s = slots[i];
        if (!s.active) continue;
        s.age += dt;
        const env = s.age < ATTACK
          ? s.age / ATTACK
          : Math.exp(-(s.age - ATTACK) / (s.decay * 0.36));
        if (env < 0.004 && s.age >= ATTACK) { s.active = false; continue; }
        const ra = s.rotAmp * env;
        const pa = s.posAmp * env;
        rx += shudder3(t, s.seed + 3.1) * ra;
        ry += shudder3(t, s.seed + 41.7) * ra * 0.75;
        rz += shudder3(t, s.seed + 97.3) * ra * 1.05;
        ox += shudder3(t, s.seed + 131.5) * pa;
        oy += shudder3(t, s.seed + 179.2) * pa;
        oz += shudder3(t, s.seed + 211.8) * pa * 0.5;
      }

      cam.rotation.x += rx;
      cam.rotation.y += ry;
      cam.rotation.z += rz;
      // main.js sets the camera position fresh every frame, so the offset is simply added (review 14 Dec: the
      // old undo of last frame's offset made the flak shudder ping-pong).
      cam.position.x += ox;
      cam.position.y += oy;
      cam.position.z += oz;
    },
  };
}

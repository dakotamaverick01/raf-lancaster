// Layered flak burst sound (NEON-007), adapted from Whiskey 7's sound.js.
// Listens to bomb-bursts/bomb-sky close bursts via ctx.motion.bumpId + ctx.flash.dir and exposes ctx.sound.thump().
// Crack + boom + fuselage rattle + close metallic shrapnel, panned in stereo.
// Uses pre-synthesized 0.65 s crack+boom buffers (0 MB files) + persistent rattle/shrapnel chains so
// total audio nodes (bed + flak) stay <= 38 even at the busiest flak moment (budget <= 40).

const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);
const MAX_CONCURRENT_BURSTS = 2;  // 2 * 4 = 8 transient nodes max (+ 5 persistent = 13 flak nodes max)
const PERSISTENT_NODES = 5;

// Synthesize a 0.65 s crack + boom buffer once at startup (pure math, 0 MB files).
// Includes 70 -> 26 Hz sine boom, low-passed boom noise, and (for near) a 2 ms high-passed crack.
function makeBurstBuffer(ac, withCrack) {
  const sr = ac.sampleRate;
  const len = Math.floor(sr * 1.8);   // 13 Dec: longer rolling tail (owner: flak too thin)
  const buf = ac.createBuffer(1, len, sr);
  const d = buf.getChannelData(0);

  let phase = 0;
  let lp = 0;
  let hpPrev = 0;
  let hpOut = 0;
  const lpAlpha = 1 - Math.exp((-2 * Math.PI * 210) / sr);
  const lpAlpha2 = 1 - Math.exp((-2 * Math.PI * 320) / sr);
  const hpAlpha = Math.exp((-2 * Math.PI * 900) / sr);
  let lp2 = 0;

  for (let i = 0; i < len; i++) {
    const t = i / sr;
    const w = Math.random() * 2 - 1;

    // 1. Boom sine: 70 -> 26 Hz exponential sweep over 0.6 s
    // Phone speakers drop everything under ~150 Hz, so the boom is saturated (tanh): its harmonics at
    // 190-300 Hz carry the weight the ear fills in as a deep "crump" (owner, 13 Dec: flak sounded like pebbles).
    const freq = 95 * Math.pow(42 / 95, Math.min(1, t / 0.9));
    phase += (2 * Math.PI * freq) / sr;
    const sAtk = t < 0.012 ? t / 0.012 : 1;
    const sEnv = sAtk * (Math.exp(-t * 5.2) + 0.25 * Math.exp(-t * 1.7));
    const boomSine = Math.tanh(Math.sin(phase) * 3.2) * sEnv * 0.5;

    // 2. Boom low-passed noise (<= 210 Hz)
    lp += lpAlpha * (w - lp);
    const nAtk = t < 0.01 ? t / 0.01 : 1;
    const nEnv = nAtk * Math.exp(-t * 9.5);
    lp2 += lpAlpha2 * (w - lp2);
    const tail = lp2 * 2.6 * (t < 0.05 ? t / 0.05 : 1) * Math.exp(-t * 1.6);   // rolling rumble
    const boomNoise = lp * nEnv * 1.45 + tail;

    // 3. Sharp crack (> 1.8 kHz, 2 ms attack, ~75 ms decay) for near bursts
    let crack = 0;
    if (withCrack && t < 0.14) {
      hpOut = hpAlpha * (hpOut + w - hpPrev);
      hpPrev = w;
      const cAtk = t < 0.002 ? t / 0.002 : 1;
      const cEnv = cAtk * Math.exp(-Math.max(0, t - 0.002) * 34);
      crack = hpOut * cEnv * 0.5;
    }

    d[i] = clamp(boomSine + boomNoise + crack, -1, 1);
  }
  return buf;
}

export function create(ctx) {
  let ac = null;
  let bed = null;
  let nearBufs = null;
  let farBufs = null;
  let rattleBp = null;
  let rattleGain = null;
  let shrapHp = null;
  let shrapGain = null;
  let shrapPan = null;

  const active = [];  // active one-shot burst records { src, nodes }
  let lastBumpId = ctx.motion?.bumpId ?? 0;
  let lastBurstAt = -1;

  function syncStats() {
    if (!ctx.sound?._setFlakStats) return;
    const persist = ac ? PERSISTENT_NODES : 0;
    ctx.sound._setFlakStats(persist + active.length * 4, active.length);
  }

  function releaseBurst(rec) {
    const idx = active.indexOf(rec);
    if (idx !== -1) active.splice(idx, 1);
    for (let i = 0; i < rec.nodes.length; i++) {
      try { rec.nodes[i].disconnect(); } catch {}
    }
    syncStats();
  }

  function initAudio(context, graph) {
    ac = context;
    bed = graph;

    nearBufs = [makeBurstBuffer(ac, true), makeBurstBuffer(ac, true)];
    farBufs = [makeBurstBuffer(ac, false), makeBurstBuffer(ac, false)];

    // Persistent fuselage rattle chain (2 nodes, zero per-burst allocation).
    rattleBp = ac.createBiquadFilter();
    rattleBp.type = 'bandpass';
    rattleBp.frequency.value = 420;
    rattleBp.Q.value = 7.5;
    rattleGain = ac.createGain();
    rattleGain.gain.value = 0.0001;
    bed.noiseSrc.connect(rattleBp).connect(rattleGain).connect(bed.master);

    // Persistent close shrapnel tick chain (3 nodes, zero per-burst allocation).
    shrapHp = ac.createBiquadFilter();
    shrapHp.type = 'highpass';
    shrapHp.frequency.value = 3400;
    shrapHp.Q.value = 3.2;
    shrapGain = ac.createGain();
    shrapGain.gain.value = 0.0001;
    shrapPan = ac.createStereoPanner ? ac.createStereoPanner() : ac.createGain();
    bed.noiseSrc.connect(shrapHp).connect(shrapGain).connect(shrapPan).connect(bed.master);

    syncStats();
  }

  function triggerBurst(strength = 1, delay = 0, pan = 0) {
    if (!ac || !bed || !ctx.sound?.enabled) return;

    const k = clamp(strength, 0.25, 1.6);
    const near = clamp((k - 0.35) / 1.15, 0, 1);
    const t0 = ac.currentTime + Math.max(0, delay);

    // Avoid firing two bursts on top of each other within 60 ms.
    if (t0 - lastBurstAt < 0.06) return;
    lastBurstAt = t0;

    // Voice cap: stop oldest burst if already at MAX_CONCURRENT_BURSTS so total nodes stay <= 38.
    while (active.length >= MAX_CONCURRENT_BURSTS) {
      const old = active.shift();
      try { old.src.stop(); } catch {}
      for (let i = 0; i < old.nodes.length; i++) {
        try { old.nodes[i].disconnect(); } catch {}
      }
    }

    // 1. Crack + boom one-shot (4 nodes: BufferSource -> lowpass -> gain -> panner -> master)
    const pool = near > 0.28 ? nearBufs : farBufs;
    const src = ac.createBufferSource();
    src.buffer = pool[Math.random() < 0.5 ? 0 : 1];
    src.playbackRate.value = 0.92 + Math.random() * 0.16;

    const lp = ac.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.value = 600 + near * near * 11400;

    const gain = ac.createGain();
    gain.gain.value = 0.55 * k;

    const panner = ac.createStereoPanner ? ac.createStereoPanner() : ac.createGain();
    if (panner.pan) panner.pan.value = clamp(pan, -1, 1);

    src.connect(lp).connect(gain).connect(panner).connect(bed.master);
    const rec = { src, nodes: [src, lp, gain, panner] };
    active.push(rec);
    syncStats();

    src.onended = () => releaseBurst(rec);
    src.start(t0);

    // 2. Fuselage rattle (20-40 ms after boom, decaying over 0.25-0.55 s) on persistent chain
    const rStart = t0 + 0.02 + Math.random() * 0.02;
    const rDec = 0.25 + 0.28 * near;
    const rAmp = (0.10 + 0.22 * near) * Math.min(1.25, k);
    rattleBp.frequency.setValueAtTime(150 + Math.random() * 280, rStart);
    const rg = rattleGain.gain;
    rg.cancelScheduledValues(rStart);
    rg.setValueAtTime(0.0001, rStart);
    rg.exponentialRampToValueAtTime(rAmp, rStart + 0.015);
    rg.exponentialRampToValueAtTime(0.0001, rStart + rDec);

    // 3. Close metallic shrapnel ticks (near > 0.65) on persistent chain
    if (near > 0.85) {   // only very close bursts (owner: ticks sounded like pebbles)
      const count = 2 + Math.floor(Math.random() * 3);
      const sg = shrapGain.gain;
      sg.cancelScheduledValues(t0 + 0.12);
      sg.setValueAtTime(0.0001, t0 + 0.12);
      let tk = t0 + 0.14 + Math.random() * 0.025;
      for (let i = 0; i < count && tk < t0 + 0.56; i++) {
        const dur = 0.003 + Math.random() * 0.005;
        const amp = (0.06 + Math.random() * 0.08) * (0.7 + 0.3 * near);
        if (shrapPan.pan) shrapPan.pan.setValueAtTime((Math.random() * 2 - 1) * 0.9, tk - 0.001);
        sg.setValueAtTime(0.0001, tk);
        sg.linearRampToValueAtTime(amp, tk + 0.001);
        sg.exponentialRampToValueAtTime(0.0001, tk + dur);
        tk += 0.028 + Math.random() * 0.042;
      }
    }

    // 4. Brief engine duck (-3 dB, 0.22 s) on close bursts so the hit punches through
    if (near > 0.68 && ctx.sound?.duck) {
      ctx.sound.duck(3, 0.22);
    }
  }

  if (ctx.sound) {
    ctx.sound.thump = triggerBurst;
    ctx.sound._onReady?.(initAudio);
  }

  // Distant flak: low, muffled crumps every 1.5-4 s under everything, so the sky always sounds dangerous.
  // ctx.sound.flakAmbient (0..1) scales it; the story can lower it outside the target area.
  let nextFar = 3;
  function ambient(dt) {
    nextFar -= dt;
    if (nextFar > 0) return;
    nextFar = 1.5 + Math.random() * 2.5;
    const amt = ctx.sound?.flakAmbient ?? 1;
    if (amt <= 0 || active.length >= 1) return;   // never cut a close burst's tail
    triggerBurst((0.28 + Math.random() * 0.12) * amt, 0, Math.random() * 1.6 - 0.8);
  }

  return {
    update(dt = 0) {
      if (ac && bed && ctx.sound?.enabled) ambient(dt);
      const motion = ctx.motion;
      if (!motion || motion.bumpId === lastBumpId) return;
      lastBumpId = motion.bumpId;
      if (!ac || !bed || !ctx.sound?.enabled) return;

      const lb = motion.lastBump;
      if (!lb || lb.strength < 0.3) return;

      // Project burst direction (from bomb-sky -> ctx.flash.dir) onto camera right axis without allocations.
      let pan = 0;
      const dir = ctx.flash?.dir;
      const q = ctx.camera?.quaternion;
      if (dir && q) {
        const rx = 1 - 2 * (q.y * q.y + q.z * q.z);
        const ry = 2 * (q.x * q.y + q.w * q.z);
        const rz = 2 * (q.x * q.z - q.w * q.y);
        pan = clamp((dir.x * rx + dir.y * ry + dir.z * rz) * 0.85, -0.9, 0.9);
      }
      const near = clamp(lb.near ?? 0.5, 0, 1);
      const delay = (1 - near) * 0.28;
      triggerBurst(lb.strength, delay, pan);
    },
  };
}

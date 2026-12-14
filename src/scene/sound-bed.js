// Four Rolls-Royce Merlin V12 sound bed (NEON-007), adapted from Whiskey 7's sound.js + sound-bed.js.
// Code-made Web Audio (0 MB files): 4 beating Merlins (~2,650 rpm, ~265 Hz firing rate, 80-400 Hz energy),
// exhaust crackle bursts, airframe hum & rattle, and seat-dependent slipstream hiss (cockpit/nose/aft/rear).
// Keeps Whiskey 7's iOS fixes: silent <audio> keep-alive, audioSession='playback', tap/visibility resume.
// Zero per-frame allocations; <= 10 Hz param updates; 25 persistent running nodes.

const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);

// Four Merlin V12s at ~2,650 rpm cruise (12-cyl 4-stroke -> ~265 Hz firing rate).
// Quarter-order oscillators (~66.25 Hz prop pass) with PeriodicWave harmonics at 66, 132.5, 265, 398 Hz.
// Spread 0.5-2 % apart for slow "wow-wow" beating. Inner louder & near centre; outer wider.
const MERLINS = [
  { qHz: 65.75, pan: -0.68, inner: false, phase: 0.4 },  // outer port  (263.0 Hz)
  { qHz: 66.25, pan: -0.22, inner: true,  phase: 1.9 },  // inner port  (265.0 Hz)
  { qHz: 66.60, pan:  0.22, inner: true,  phase: 3.7 },  // inner stbd  (266.4 Hz)
  { qHz: 67.05, pan:  0.68, inner: false, phase: 5.1 },  // outer stbd  (268.2 Hz)
];

// Seat mixes: cockpit loudest & most mechanical; nose muffled with closer engine rumble;
// aft mid-fuselage; rear thinner engines & windier through the open Perspex cut-out.
const SEAT_MIX = {
  cockpit: { eng: 0.44, lp: 650, hp: 42,  exh: 0.28, crackle: 0, air: 0.14, rattle: 1.00, wind: 0.15, windHz: 920 },
  nose:    { eng: 0.38, lp: 350, hp: 36,  exh: 0.30, crackle: 0, air: 0.12, rattle: 0.85, wind: 0.11, windHz: 460 },
  aft:     { eng: 0.34, lp: 460, hp: 65,  exh: 0.21, crackle: 0, air: 0.18, rattle: 1.15, wind: 0.17, windHz: 780 },
  rear:    { eng: 0.20, lp: 430, hp: 140, exh: 0.11, crackle: 0, air: 0.10, rattle: 0.90, wind: 0.46, windHz: 2200 },
};

const UPDATE_INTERVAL = 0.1;  // <= 10 Hz param updates

function noiseBuffer(ac, secs) {
  const buf = ac.createBuffer(1, ac.sampleRate * secs, ac.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  return buf;
}

// Tiny 0.1 s silent 8-bit mono WAV (8 kHz) data URL so iOS plays Web Audio on the silent switch.
function silentWavUrl() {
  const sr = 8000, n = 800, bytes = new Uint8Array(44 + n), v = new DataView(bytes.buffer);
  const str = (o, s) => { for (let i = 0; i < s.length; i++) bytes[o + i] = s.charCodeAt(i); };
  str(0, 'RIFF'); v.setUint32(4, 36 + n, true); str(8, 'WAVE');
  str(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, sr, true); v.setUint32(28, sr, true); v.setUint16(32, 1, true); v.setUint16(34, 8, true);
  str(36, 'data'); v.setUint32(40, n, true);
  bytes.fill(128, 44);
  let bin = '';
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return 'data:audio/wav;base64,' + btoa(bin);
}

function makeMerlinWave(ac, scale) {
  const amps = [0, 0.24, 0.56, 0.34, 0.96, 0.38, 0.26, 0.10, 0.14];
  const real = new Float32Array(amps.length), imag = new Float32Array(amps.length);
  for (let i = 1; i < amps.length; i++) imag[i] = amps[i] * scale;
  return ac.createPeriodicWave(real, imag, { disableNormalization: true });
}

function makePanner(ac, pan = 0) {
  if (!ac.createStereoPanner) return ac.createGain();
  const p = ac.createStereoPanner();
  p.pan.value = pan;
  return p;
}

function makeFilter(ac, type, freq, q) {
  const f = ac.createBiquadFilter();
  f.type = type; f.frequency.value = freq; f.Q.value = q;
  return f;
}

function scheduleBursts(bp, gainNode, now, count, fLo, fSpan, ampBase, durLo, durSpan, gapLo, gapSpan, decayStep) {
  bp.frequency.setValueAtTime(fLo + Math.random() * fSpan, now);
  const g = gainNode.gain;
  g.cancelScheduledValues(now);
  g.setValueAtTime(0.0001, now);
  let t = now + 0.008;
  for (let i = 0; i < count; i++) {
    const peak = (ampBase + Math.random() * ampBase) * (1 - i * decayStep);
    const dur = durLo + Math.random() * durSpan;
    g.setValueAtTime(0.0001, t);
    g.linearRampToValueAtTime(peak, t + 0.003);
    g.exponentialRampToValueAtTime(0.0001, t + dur);
    t += dur + gapLo + Math.random() * gapSpan;
  }
}

export function create(ctx) {
  let ac = null, graph = null, on = true;
  let currentView = SEAT_MIX[ctx.view] ? ctx.view : 'cockpit';
  let flakNodeCount = 0, activeBursts = 0, peakNodeCount = 0, peakActiveBursts = 0;
  const readyCallbacks = [];

  const keep = document.createElement('audio');
  keep.setAttribute('playsinline', '');
  keep.loop = true;
  keep.src = silentWavUrl();

  const tryResume = () => {
    if (!ac || !on || document.visibilityState === 'hidden') return;
    if (ac.state === 'suspended' || ac.state === 'interrupted') {
      ac.resume().catch(() => {});
      keep.play().catch(() => {});
    }
  };

  function applySeat(mix, now, tau) {
    if (!graph) return;
    graph.engineBus.gain.setTargetAtTime(mix.eng, now, tau);
    graph.engineLp.frequency.setTargetAtTime(mix.lp, now, tau);
    graph.engineHp.frequency.setTargetAtTime(mix.hp, now, tau);
    graph.exhGain.gain.setTargetAtTime(mix.exh, now, tau);
    graph.airGain.gain.setTargetAtTime(mix.air, now, tau);
    graph.windGain.gain.setTargetAtTime(mix.wind, now, tau);
    graph.windFilter.frequency.setTargetAtTime(mix.windHz, now, tau);
  }

  function build(context) {
    let bedNodes = 0;
    const tr = (n) => { bedNodes++; return n; };

    // Master chain (4 nodes)
    const master = tr(context.createGain()); master.gain.value = 0;
    const limiter = tr(context.createDynamicsCompressor());
    limiter.threshold.value = -10; limiter.ratio.value = 8;
    master.connect(limiter).connect(context.destination);

    const engineDuck = tr(context.createGain()); engineDuck.gain.value = 1;
    engineDuck.connect(master);

    const white = noiseBuffer(context, 3);
    const noiseSrc = tr(context.createBufferSource());
    noiseSrc.buffer = white; noiseSrc.loop = true; noiseSrc.start();

    // 1. Four Merlins + exhaust + crackle (15 nodes)
    const mix = SEAT_MIX[currentView];
    const engineBus = tr(context.createGain()); engineBus.gain.value = mix.eng;
    const engineLp = tr(makeFilter(context, 'lowpass', mix.lp, 0.7));
    const engineHp = tr(makeFilter(context, 'highpass', mix.hp, 0.6));
    engineBus.connect(engineLp).connect(engineHp).connect(engineDuck);

    const waveInner = makeMerlinWave(context, 0.25);
    const waveOuter = makeMerlinWave(context, 0.15);
    const engines = MERLINS.map((m) => {
      const pan = tr(makePanner(context, m.pan)); pan.connect(engineBus);
      const osc = tr(context.createOscillator());
      osc.setPeriodicWave(m.inner ? waveInner : waveOuter);
      osc.frequency.value = m.qHz;
      osc.connect(pan); osc.start();
      return { osc, qHz: m.qHz, phase: m.phase };
    });

    const exhBp = tr(makeFilter(context, 'bandpass', 250, 0.95));
    const exhGain = tr(context.createGain()); exhGain.gain.value = mix.exh;
    noiseSrc.connect(exhBp).connect(exhGain).connect(engineBus);

    const crackleBp = tr(makeFilter(context, 'bandpass', 880, 2.4));
    const crackleGain = tr(context.createGain()); crackleGain.gain.value = 0.0001;
    noiseSrc.connect(crackleBp).connect(crackleGain).connect(engineBus);

    // 2. Airframe hum & loose-fitting rattle (4 nodes)
    const airBp = tr(makeFilter(context, 'bandpass', 155, 7.5));
    const airGain = tr(context.createGain()); airGain.gain.value = mix.air;
    noiseSrc.connect(airBp).connect(airGain).connect(master);

    const rattleBp = tr(makeFilter(context, 'bandpass', 1020, 13));
    const rattleGain = tr(context.createGain()); rattleGain.gain.value = 0.0001;
    noiseSrc.connect(rattleBp).connect(rattleGain).connect(master);

    // 3. Slipstream hiss (2 nodes)
    const windFilter = tr(makeFilter(context, 'lowpass', mix.windHz, 0.7));
    const windGain = tr(context.createGain()); windGain.gain.value = mix.wind;
    noiseSrc.connect(windFilter).connect(windGain).connect(master);

    peakNodeCount = Math.max(peakNodeCount, bedNodes + flakNodeCount);
    return {
      master, limiter, engineDuck, white, noiseSrc,
      engineBus, engineLp, engineHp, engines,
      exhGain, crackleBp, crackleGain,
      airGain, rattleBp, rattleGain,
      windFilter, windGain, bedNodes,
      nextCrackleAt: context.currentTime + 0.4,
      nextRattleAt: context.currentTime + 3.0 + Math.random() * 4.5,
    };
  }

  const api = {
    get context() { return ac; },
    get output() { return graph?.limiter ?? null; },
    get view() { return currentView; },
    get enabled() { return on; },
    get bedNodeCount() { return graph ? graph.bedNodes : 0; },
    get flakNodeCount() { return flakNodeCount; },
    get nodeCount() { return (graph ? graph.bedNodes : 0) + flakNodeCount; },
    get activeBursts() { return activeBursts; },
    get peakNodeCount() { return peakNodeCount; },
    get peakActiveBursts() { return peakActiveBursts; },

    setView(name) {
      if (!SEAT_MIX[name]) return;
      currentView = name;
      if (ac && graph) applySeat(SEAT_MIX[name], ac.currentTime, 0.25);
    },

    duck(db = 6, secs = 1.0) {
      if (!ac || !graph) return;
      const now = ac.currentTime, lin = Math.pow(10, -Math.abs(db) / 20), hold = Math.max(0.04, secs);
      const g = graph.engineDuck.gain;
      g.cancelScheduledValues(now);
      g.setValueAtTime(g.value, now);
      g.linearRampToValueAtTime(lin, now + 0.025);
      g.setValueAtTime(lin, now + hold);
      g.linearRampToValueAtTime(1.0, now + hold + 0.25);
    },

    // Slow engine fade for the ending (director cue): down by db over secs, and stays down.
    fade(db = 18, secs = 10) {
      if (!ac || !graph) return;
      const now = ac.currentTime, g = graph.engineDuck.gain;
      g.cancelScheduledValues(now);
      g.setValueAtTime(g.value, now);
      g.linearRampToValueAtTime(Math.pow(10, -Math.abs(db) / 20), now + Math.max(0.1, secs));
    },

    thump() {},
    _onReady(fn) { if (ac && graph) fn(ac, graph); else readyCallbacks.push(fn); },
    _setFlakStats(nodes, bursts) {
      flakNodeCount = nodes; activeBursts = bursts;
      const total = (graph ? graph.bedNodes : 0) + flakNodeCount;
      if (total > peakNodeCount) peakNodeCount = total;
      if (bursts > peakActiveBursts) peakActiveBursts = bursts;
    },
  };
  ctx.sound = api;

  const btn = document.createElement('button');
  btn.type = 'button';
  btn.style.cssText = 'position:fixed;top:max(8px,env(safe-area-inset-top));right:max(10px,env(safe-area-inset-right));z-index:6;' +
    'min-height:44px;min-width:44px;padding:0 12px;border-radius:6px;border:1px solid rgba(255,255,255,.25);' +
    'background:rgba(0,0,0,.4);color:#ccc;font:13px ui-monospace,Menlo,monospace;display:none;touch-action:manipulation;';
  const label = () => { btn.textContent = on ? 'Sound on' : 'Sound off'; };
  btn.addEventListener('pointerdown', (e) => e.stopPropagation());
  btn.addEventListener('click', () => {
    on = !on; label();
    if (!ac || !graph) return;
    if (on) {
      tryResume(); keep.play().catch(() => {});
      graph.master.gain.setTargetAtTime(0.9, ac.currentTime, 0.15);
    } else {
      graph.master.gain.setTargetAtTime(0, ac.currentTime, 0.15);
      keep.pause();
    }
  });
  document.body.append(btn);

  document.addEventListener('visibilitychange', tryResume);
  window.addEventListener('pageshow', tryResume);
  window.addEventListener('pointerdown', tryResume, { passive: true });

  document.getElementById('go')?.addEventListener('click', () => {
    if (ac) return;
    try {
      if (navigator.audioSession) navigator.audioSession.type = 'playback';
      keep.play().catch(() => {});
      ac = new (window.AudioContext || window.webkitAudioContext)();
      ac.addEventListener('statechange', tryResume);
      graph = build(ac);
      ac.resume().catch(() => {});
      const t0 = ac.currentTime;
      graph.master.gain.setValueAtTime(0, t0);
      graph.master.gain.setTargetAtTime(on ? 0.9 : 0, t0 + 0.02, 1.1);
      label(); btn.style.display = 'block';
      for (let i = 0; i < readyCallbacks.length; i++) readyCallbacks[i](ac, graph);
      readyCallbacks.length = 0;
    } catch { /* no Web Audio available: carry on silently */ }
  });

  let accum = UPDATE_INTERVAL;
  let lastCtxView = ctx.view;

  return {
    update(dt) {
      if (!ac || !graph || !on) return;
      accum += dt;
      if (accum < UPDATE_INTERVAL) return;
      accum = 0;

      if (ctx.view !== lastCtxView) {
        lastCtxView = ctx.view;
        if (SEAT_MIX[ctx.view]) api.setView(ctx.view);
      }
      const now = ac.currentTime, mix = SEAT_MIX[currentView];
      const jolt = ctx.motion?.jolt || 0, intensity = ctx.motion?.intensity ?? 1;

      const engs = graph.engines;
      for (let i = 0; i < engs.length; i++) {
        const e = engs[i];
        const w = Math.sin(now * (0.17 + i * 0.043) + e.phase) * 0.0045
          + Math.sin(now * (0.067 + i * 0.029) + e.phase * 1.6) * 0.0025;
        e.osc.frequency.setTargetAtTime(e.qHz * (1 + w), now, 0.35);
      }

      const jScale = 1 + clamp(jolt, 0, 2) * 0.08;
      graph.engineBus.gain.setTargetAtTime(mix.eng * jScale, now, 0.16);
      const airMod = 0.72 + 0.28 * Math.sin(now * 0.23 + 0.8) * Math.cos(now * 0.11 + 1.4);
      graph.airGain.gain.setTargetAtTime(mix.air * airMod * jScale, now, 0.25);

      if (mix.crackle > 0 && now >= graph.nextCrackleAt) { // crackle off (owner: "blinking noise", 13 Dec)
        scheduleBursts(graph.crackleBp, graph.crackleGain, now, 2 + Math.floor(Math.random() * 3),
          680, 520, 0.14 * mix.crackle, 0.014, 0.022, 0.015, 0.035, 0);
        graph.nextCrackleAt = now + 0.35 + Math.random() * 0.75;
      }
      if (now >= graph.nextRattleAt) {
        const rScale = mix.rattle * clamp(0.75 + (intensity - 1) * 0.25 + jolt * 0.2, 0.6, 1.5);
        scheduleBursts(graph.rattleBp, graph.rattleGain, now, 3 + Math.floor(Math.random() * 4),
          740, 860, 0.16 * rScale, 0.020, 0.024, 0.012, 0.026, 0.12);
        graph.nextRattleAt = now + 4.0 + Math.random() * 7.5;
      }
    },
  };
}

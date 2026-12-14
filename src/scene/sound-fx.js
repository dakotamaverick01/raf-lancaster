// Bomb-run sound effects (NEON-012): code-made Web Audio (0 MB files), built lazily on
// ctx.sound.context / ctx.sound.output after the first tap.
// API: ctx.sound.fx = { play(name, { gain, pan }), loop(name, on) }
// Budget: 11 idle nodes (<= 25), <= 8 overlapping one-shots, 0 per-frame allocs, <= 10 Hz updates.

const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);
const { sin, exp, min, pow, tanh, random, floor, PI } = Math;
const TAU = PI * 2, UPDATE_INTERVAL = 0.1, MAX_ONESHOTS = 8, PERSIST_NODES = 11;

const LEVELS = {
  doorsOpen: 0.72, doorsClose: 0.68, release: 0.85, rattle: 0.78, photo: 0.36,
  doorsLoop: 0.36, sightLoop: 0.11, windLoop: 0.34,
};
const DUCK = {
  doorsOpen: [2.5, 1.4], doorsClose: [2.0, 1.2],
  release: [4.5, 2.0], rattle: [3.0, 0.7], photo: [1.0, 0.35],
};

const mkBp = (ac, f, q) => { const n = ac.createBiquadFilter(); n.type = 'bandpass'; n.frequency.value = f; n.Q.value = q; return n; };

function makeNoiseBuffer(ac, secs) {
  const len = floor(ac.sampleRate * secs), buf = ac.createBuffer(1, len, ac.sampleRate), d = buf.getChannelData(0);
  for (let i = 0; i < len; i++) d[i] = random() * 2 - 1;
  return buf;
}

function makeSightWave(ac) {
  const a = [0, 0.55, 0.42, 0.3, 0.16, 0.06, 0.1], re = new Float32Array(7), im = new Float32Array(a);
  return ac.createPeriodicWave(re, im, { disableNormalization: false });
}

// Hydraulic whine + mechanical latch/stop clunk for bomb doors opening or closing.
function makeDoorsBuffer(ac, opening) {
  const sr = ac.sampleRate, len = floor(sr * (opening ? 1.65 : 1.55));
  const buf = ac.createBuffer(1, len, sr), d = buf.getChannelData(0);
  let ph = 0, cPh = 0, lp = 0, hpP = 0, hp = 0;
  const lpA = 1 - exp((-TAU * 520) / sr), hpA = exp((-TAU * 1200) / sr);
  for (let i = 0; i < len; i++) {
    const t = i / sr, w = random() * 2 - 1;
    lp += lpA * (w - lp); hp = hpA * (hp + w - hpP); hpP = w;
    let s = 0;
    if (opening && t >= 0.015 && t < 0.06) {
      const dt = t - 0.015, e = min(1, dt / 0.002) * exp(-dt * 95);
      s += (sin(TAU * 920 * dt) * 0.45 + sin(TAU * 2150 * dt) * 0.35 + hp * 0.4) * e * 0.55;
    }
    if (t >= 0.04 && t <= 1.16) {
      const u = clamp((t - 0.04) / 1.1, 0, 1);
      ph += (TAU * (opening ? 390 + 145 * u : 495 - 140 * u) * (1 + 0.014 * sin(TAU * 7.2 * t))) / sr;
      const raw = sin(ph) * 0.55 + sin(2 * ph) * 0.38 + sin(3 * ph) * 0.24 + sin(5 * ph) * 0.1;
      s += tanh(raw * 1.55) * (0.84 + 0.16 * sin(TAU * 31 * t)) * min(1, (t - 0.04) / 0.045) * min(1, (1.16 - t) / 0.055) * 0.42;
    }
    if (t >= 1.12) {
      const dt = t - 1.12, f0 = opening ? 175 : 195, f1 = opening ? 96 : 112, atk = min(1, dt / 0.004);
      cPh += (TAU * f0 * pow(f1 / f0, min(1, dt / 0.14))) / sr;
      const m1 = opening ? 360 : 430, m2 = opening ? 820 : 980;
      s += tanh(sin(cPh) * 2.6) * atk * exp(-dt * 15) * 0.65
        + (sin(TAU * m1 * dt) * 0.42 + sin(TAU * m2 * dt) * 0.28) * atk * exp(-dt * 24) * 0.55
        + (lp * 0.7 + hp * 0.35) * atk * exp(-dt * 38) * 0.45;
    }
    d[i] = clamp(s, -1, 1);
  }
  return buf;
}

// Heavy mechanical clunk-clunk under the floor + long stressed-aluminum airframe creak/groan.
function makeReleaseBuffer(ac) {
  const sr = ac.sampleRate, len = floor(sr * 2.4);
  const buf = ac.createBuffer(1, len, sr), d = buf.getChannelData(0);
  let c1 = 0, c2 = 0, gPh = 0, slip = 0, bp = 0, bp2 = 0, lp = 0;
  const lpA = 1 - exp((-TAU * 420) / sr), bpA = 1 - exp((-TAU * 760) / sr);
  for (let i = 0; i < len; i++) {
    const t = i / sr, w = random() * 2 - 1;
    lp += lpA * (w - lp); bp += bpA * (w - bp); bp2 += bpA * (bp - bp2);
    let s = 0;
    if (t >= 0.015 && t < 0.35) {
      const dt = t - 0.015, atk = min(1, dt / 0.003);
      c1 += (TAU * 192 * pow(102 / 192, min(1, dt / 0.11))) / sr;
      s += tanh(sin(c1) * 3) * atk * exp(-dt * 14) * 0.72 + lp * atk * exp(-dt * 32) * 0.55
        + (sin(TAU * 320 * dt) * 0.42 + sin(TAU * 680 * dt) * 0.28 + sin(TAU * 1240 * dt) * 0.15) * atk * exp(-dt * 26) * 0.5;
    }
    if (t >= 0.21 && t < 0.55) {
      const dt = t - 0.21, atk = min(1, dt / 0.003);
      c2 += (TAU * 225 * pow(122 / 225, min(1, dt / 0.09))) / sr;
      s += tanh(sin(c2) * 2.8) * atk * exp(-dt * 17) * 0.62 + lp * atk * exp(-dt * 36) * 0.42
        + (sin(TAU * 460 * dt) * 0.38 + sin(TAU * 940 * dt) * 0.25 + sin(TAU * 1650 * dt) * 0.14) * atk * exp(-dt * 30) * 0.48;
    }
    if (t >= 0.34 && t <= 2.32) {
      const gt = t - 0.34, u = gt / 1.98, env = min(1, gt / 0.24) * pow(1 - u, 1.35);
      gPh += (TAU * (185 + 50 * sin(PI * min(1, u * 1.15)) - 25 * u)) / sr;
      const gW = sin(gPh) * 0.55 + sin(2 * gPh) * 0.42 + sin(3 * gPh) * 0.28 + sin(4 * gPh) * 0.16;
      slip += (27 - 19 * pow(u, 0.85) + 2.5 * sin(TAU * 3.1 * gt)) / sr;
      const p = exp(-(slip - floor(slip)) * 9.5);
      const crk = (sin(TAU * (410 + 45 * sin(TAU * 1.7 * gt)) * gt) * 0.55 + sin(TAU * (870 - 90 * u) * gt) * 0.35) * p;
      s += (tanh(gW * 1.65) * 0.34 + crk * 0.3 + (bp - bp2) * (0.45 + 0.55 * p) * 0.2) * env;
    }
    d[i] = clamp(tanh(s * 1.05), -1, 1);
  }
  return buf;
}

// Scattered shrapnel on aluminum skin: like gravel thrown on a tin roof (~0.85 s).
function makeRattleBuffer(ac) {
  const sr = ac.sampleRate, len = floor(sr * 0.86);
  const buf = ac.createBuffer(1, len, sr), d = buf.getChannelData(0), hpA = exp((-TAU * 2100) / sr);
  for (let k = 0; k < 22; k++) {
    const i0 = floor((0.008 + pow(random(), 1.35) * 0.72) * sr);
    const end = min(len, i0 + floor((0.025 + random() * 0.055) * sr));
    const amp = 0.28 + random() * 0.68, dec = 32 + random() * 48;
    const f1 = 720 + random() * 580, f2 = 1520 + random() * 1080, f3 = 3050 + random() * 1550;
    let hpP = 0, hp = 0;
    for (let i = i0; i < end; i++) {
      const dt = (i - i0) / sr, w = random() * 2 - 1;
      hp = hpA * (hp + w - hpP); hpP = w;
      const atk = min(1, dt / 0.0006), env = atk * exp(-dt * dec);
      const tin = (sin(TAU * f1 * dt) * 0.45 + sin(TAU * f2 * dt) * 0.38 + sin(TAU * f3 * dt) * 0.22) * env;
      d[i] += (tin + hp * atk * exp(-dt * 190) * 0.75) * amp * 0.62;
    }
  }
  for (let i = 0; i < len; i++) d[i] = tanh(d[i] * 1.15);
  return buf;
}

// Small F24 aerial camera shutter click-clack + electric film-advance whirr (~0.55 s).
function makePhotoBuffer(ac) {
  const sr = ac.sampleRate, len = floor(sr * 0.56);
  const buf = ac.createBuffer(1, len, sr), d = buf.getChannelData(0), hpA = exp((-TAU * 1900) / sr);
  let ph = 0, hpP = 0, hp = 0;
  const click = (t, t0, a, f1, f2) => {
    if (t < t0 || t > t0 + 0.028) return 0;
    const dt = t - t0;
    return (sin(TAU * f1 * dt) * 0.5 + sin(TAU * f2 * dt) * 0.35 + hp * 0.55) * min(1, dt / 0.0008) * exp(-dt * 165) * a;
  };
  for (let i = 0; i < len; i++) {
    const t = i / sr, w = random() * 2 - 1;
    hp = hpA * (hp + w - hpP); hpP = w;
    let s = click(t, 0.01, 0.8, 1750, 3450) + click(t, 0.048, 0.62, 1480, 2950) + click(t, 0.488, 0.45, 1600, 3100);
    if (t >= 0.085 && t <= 0.485) {
      const wt = t - 0.085, u = wt / 0.4;
      ph += (TAU * (420 + 165 * sin(PI * min(1, u * 0.85)) - 40 * u)) / sr;
      const m = sin(ph) * 0.5 + sin(2 * ph) * 0.38 + sin(3 * ph) * 0.22;
      s += (tanh(m * 1.4) * (0.72 + 0.28 * sin(TAU * 48 * wt)) * 0.42 + hp * 0.14) * min(1, wt / 0.025) * min(1, (0.485 - t) / 0.035);
    }
    d[i] = clamp(s, -1, 1);
  }
  return buf;
}

export function create(ctx) {
  if (!ctx.sound) return {};
  let ac = null, g = null, lastEnabled = true, accum = UPDATE_INTERVAL;
  const active = [], wantLoop = { doors: false, sight: false, wind: false }, buttons = {};

  function syncButtons() {
    if (buttons.sight) styleBtn(buttons.sight, wantLoop.sight);
    if (buttons.wind) styleBtn(buttons.wind, wantLoop.wind);
    if (buttons.doorsOpen) styleBtn(buttons.doorsOpen, wantLoop.doors);
  }

  function rampGain(param, target, t0, secs) {
    param.cancelScheduledValues(t0);
    param.setValueAtTime(param.value, t0);
    param.linearRampToValueAtTime(target, t0 + Math.max(0.015, secs));
  }

  function ensureGraph() {
    if (g) return true;
    const context = ctx.sound.context, output = ctx.sound.output;
    if (!context || !output) return false;
    ac = context;

    const fxOut = ac.createGain();
    lastEnabled = !!ctx.sound.enabled;
    fxOut.gain.value = lastEnabled ? 1 : 0;
    fxOut.connect(output);

    const noiseSrc = ac.createBufferSource();
    noiseSrc.buffer = makeNoiseBuffer(ac, 3);
    noiseSrc.loop = true; noiseSrc.start();

    const doorsBp1 = mkBp(ac, 235, 1.1), doorsBp2 = mkBp(ac, 630, 0.85), doorsGain = ac.createGain();
    doorsGain.gain.value = 0;
    noiseSrc.connect(doorsBp1).connect(doorsGain); noiseSrc.connect(doorsBp2).connect(doorsGain); doorsGain.connect(fxOut);

    const windHowlBp = mkBp(ac, 580, 4.2), windRushBp = mkBp(ac, 1480, 0.9), windGain = ac.createGain();
    windGain.gain.value = 0;
    noiseSrc.connect(windHowlBp).connect(windGain); noiseSrc.connect(windRushBp).connect(windGain); windGain.connect(fxOut);

    const sightOsc = ac.createOscillator();
    sightOsc.setPeriodicWave(makeSightWave(ac)); sightOsc.frequency.value = 180;
    const sightBp = mkBp(ac, 540, 1.1), sightGain = ac.createGain(); sightGain.gain.value = 0;
    sightOsc.connect(sightBp).connect(sightGain).connect(fxOut); sightOsc.start();

    const bufs = {
      doorsOpen: makeDoorsBuffer(ac, true), doorsClose: makeDoorsBuffer(ac, false),
      release: makeReleaseBuffer(ac), rattle: [makeRattleBuffer(ac), makeRattleBuffer(ac)], photo: makePhotoBuffer(ac),
    };
    g = { fxOut, noiseSrc, doorsBp1, doorsBp2, doorsGain, windHowlBp, windRushBp, windGain, sightOsc, sightBp, sightGain, bufs };

    const now = ac.currentTime;
    if (wantLoop.doors) rampGain(doorsGain.gain, LEVELS.doorsLoop, now, 1.2);
    if (wantLoop.sight) rampGain(sightGain.gain, LEVELS.sightLoop, now, 0.12);
    if (wantLoop.wind) rampGain(windGain.gain, LEVELS.windLoop, now, 0.25);
    return true;
  }

  function releaseOneShot(rec) {
    const idx = active.indexOf(rec);
    if (idx !== -1) active.splice(idx, 1);
    for (let i = 0; i < rec.nodes.length; i++) try { rec.nodes[i].disconnect(); } catch {}
  }

  function spawnOneShot(buffer, gainVal, panVal) {
    while (active.length >= MAX_ONESHOTS) {
      const old = active.shift();
      try { old.src.stop(); } catch {}
      for (let i = 0; i < old.nodes.length; i++) try { old.nodes[i].disconnect(); } catch {}
    }
    const src = ac.createBufferSource(); src.buffer = buffer;
    const gain = ac.createGain(); gain.gain.value = gainVal;
    const panner = ac.createStereoPanner ? ac.createStereoPanner() : ac.createGain();
    if (panner.pan) panner.pan.value = clamp(panVal, -1, 1);
    src.connect(gain).connect(panner).connect(g.fxOut);
    const rec = { src, nodes: [src, gain, panner] };
    active.push(rec);
    src.onended = () => releaseOneShot(rec);
    src.start(ac.currentTime);
  }

  function play(name, opts = {}) {
    if (name === 'doorsOpen') wantLoop.doors = true;
    else if (name === 'doorsClose') wantLoop.doors = false;
    syncButtons();
    if (!ensureGraph() || !ctx.sound.enabled) return;
    const raw = g.bufs[name];
    if (!raw) return;

    const buf = Array.isArray(raw) ? raw[random() < 0.5 ? 0 : 1] : raw;
    spawnOneShot(buf, (LEVELS[name] ?? 0.6) * (opts.gain ?? 1), opts.pan ?? 0);
    const duck = DUCK[name];
    if (duck && ctx.sound.duck) ctx.sound.duck(duck[0], duck[1]);

    const now = ac.currentTime;
    if (name === 'doorsOpen') {
      const dg = g.doorsGain.gain;
      dg.cancelScheduledValues(now); dg.setValueAtTime(dg.value, now); dg.setValueAtTime(dg.value, now + 0.35);
      dg.linearRampToValueAtTime(LEVELS.doorsLoop * (opts.gain ?? 1), now + 1.75);
    } else if (name === 'doorsClose') {
      rampGain(g.doorsGain.gain, 0, now, 2.0);
    }
  }

  function loop(name, on) {
    const key = name === 'doorsOpen' ? 'doors' : name;
    if (!(key in wantLoop)) return;
    wantLoop[key] = !!on;
    syncButtons();
    if (!ensureGraph()) return;
    const now = ac.currentTime;
    if (key === 'sight') rampGain(g.sightGain.gain, wantLoop.sight ? LEVELS.sightLoop : 0, now, 0.12);
    else if (key === 'wind') rampGain(g.windGain.gain, wantLoop.wind ? LEVELS.windLoop : 0, now, 0.25);
    else if (key === 'doors') rampGain(g.doorsGain.gain, wantLoop.doors ? LEVELS.doorsLoop : 0, now, wantLoop.doors ? 1.2 : 2.0);
  }

  ctx.sound._onReady?.(() => ensureGraph());
  ctx.sound.fx = {
    play, loop,
    names: ['doorsOpen', 'doorsClose', 'release', 'rattle', 'photo', 'sight', 'wind'],
    get nodeCount() { return g ? PERSIST_NODES + active.length * 3 : 0; },
    get idleNodeCount() { return g ? PERSIST_NODES : 0; },
    get activeOneShots() { return active.length; },
    get outputNode() { return g ? g.fxOut : null; },
  };

  if (new URLSearchParams(location.search).has('fxtest')) addTestBar(buttons, wantLoop, play, loop);

  return {
    update(dt) {
      if (!g && !ensureGraph()) return;
      accum += dt;
      if (accum < UPDATE_INTERVAL) return;
      accum = 0;
      const now = ac.currentTime, enabled = !!ctx.sound.enabled;
      if (enabled !== lastEnabled) { lastEnabled = enabled; g.fxOut.gain.setTargetAtTime(enabled ? 1 : 0, now, 0.12); }
      if (!enabled) return;
      if (wantLoop.doors) {
        g.doorsBp1.frequency.setTargetAtTime(235 + 22 * sin(now * 0.73) + 12 * sin(now * 1.91), now, 0.15);
        g.doorsBp2.frequency.setTargetAtTime(630 + 55 * sin(now * 0.51 + 1.2), now, 0.15);
      }
      if (wantLoop.wind) {
        g.windHowlBp.frequency.setTargetAtTime(580 + 95 * sin(now * 0.43 + 0.5) + 42 * sin(now * 1.17), now, 0.18);
        g.windRushBp.frequency.setTargetAtTime(1480 + 140 * sin(now * 0.67 + 2.1), now, 0.18);
      }
      if (wantLoop.sight) g.sightOsc.frequency.setTargetAtTime(180 + 0.5 * sin(now * 0.37), now, 0.25);
    },
  };
}

function styleBtn(btn, on) {
  btn.style.borderColor = on ? '#c9a24a' : 'rgba(255,255,255,.28)';
  btn.style.background = on ? 'rgba(201,162,74,.28)' : 'rgba(0,0,0,.55)';
  btn.style.color = on ? '#f6e7c1' : '#d6d2c8';
}

function addTestBar(buttons, wantLoop, play, loop) {
  const wrap = document.createElement('div');
  wrap.id = 'fxtest-bar';
  wrap.style.cssText = 'position:fixed;left:max(8px,env(safe-area-inset-left));bottom:calc(max(8px,env(safe-area-inset-bottom)) + 38px);z-index:7;display:flex;flex-wrap:wrap;gap:6px;max-width:calc(100vw - 16px);';
  let side = 1;
  for (const [key, isLoop] of [['doorsOpen', 0], ['doorsClose', 0], ['release', 0], ['rattle', 0], ['photo', 0], ['sight', 1], ['wind', 1]]) {
    const b = document.createElement('button');
    b.type = 'button'; b.textContent = key;
    b.style.cssText = 'min-height:36px;padding:0 10px;border-radius:6px;border:1px solid rgba(255,255,255,.28);background:rgba(0,0,0,.55);color:#d6d2c8;font:12px ui-monospace,Menlo,monospace;cursor:pointer;touch-action:manipulation;user-select:none;';
    b.addEventListener('pointerdown', (e) => e.stopPropagation());
    b.addEventListener('click', (e) => {
      e.stopPropagation();
      if (isLoop) loop(key, !wantLoop[key]);
      else if (key === 'rattle') { side = -side; play('rattle', { pan: side * 0.65 }); }
      else play(key);
    });
    buttons[key] = b; wrap.append(b);
  }
  document.body.append(wrap);
}

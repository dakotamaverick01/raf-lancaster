// Intercom and R/T radio voice (13 Dec). Every spoken line goes through here, so voices sound like a 1944
// intercom in a leather helmet: band-limited (carbon-mic band, ~350-3000 Hz), a little grit, an open-mic hiss
// that comes up while someone is "on" with a switch click either side, and the engines ducked under the words.
// Two sounds: 'intercom' (crew, close and clear-ish) and 'rt' (the Master Bomber on VHF: narrower, dirtier,
// more static, slight fading). Code-made, 0 MB; 14 persistent nodes + 1 source per line. Needs sound-bed.js.
// API: ctx.sound.radio.say(bufferOrUrl, { kind: 'intercom'|'rt', gain }) -> Promise (resolves when the line ends).
// Test: ?radio=mic adds a "hold to talk" button: hold, speak, let go, and hear yourself on the intercom.

const KINDS = {
  intercom: { hp: 350, lp: 3000, peakHz: 1800, peakDb: 5, drive: 2.2, hiss: 0.018, gain: 1.0, fade: 0 },
  rt:       { hp: 520, lp: 2400, peakHz: 1500, peakDb: 6, drive: 4.0, hiss: 0.05, gain: 0.75, fade: 0.25 },
};

function makeCurve(drive) {          // soft clip, like an overdriven carbon mic and valve amp
  const n = 1024, c = new Float32Array(n), k = Math.tanh(drive);
  for (let i = 0; i < n; i++) { const x = (i / (n - 1)) * 2 - 1; c[i] = Math.tanh(x * drive) / k; }
  return c;
}

export function create(ctx) {
  if (!ctx.sound) return {};
  let ac = null, g = null;
  const curves = {};
  let busyUntil = 0;

  function build(context, bed) {
    ac = context;
    const f = (type, hz, q) => { const n = ac.createBiquadFilter(); n.type = type; n.frequency.value = hz; n.Q.value = q; return n; };
    const input = ac.createGain();
    const hp1 = f('highpass', 350, 0.7), hp2 = f('highpass', 350, 0.7);
    const peak = f('peaking', 1800, 1.1); peak.gain.value = 5;
    const shaper = ac.createWaveShaper(); shaper.oversample = 'none';
    const lp1 = f('lowpass', 3000, 0.7), lp2 = f('lowpass', 3000, 0.7);
    const out = ac.createGain(); out.gain.value = 0.6;   // voice peaks ~-5 dB, leaves the limiter room
    input.connect(hp1).connect(hp2).connect(peak).connect(shaper).connect(lp1).connect(lp2).connect(out).connect(bed.master);

    // Open-mic hiss, using the bed's looping white noise.
    const hissBp = f('bandpass', 2200, 0.6);
    const hiss = ac.createGain(); hiss.gain.value = 0;
    bed.noiseSrc.connect(hissBp).connect(hiss).connect(lp1);   // band-limited like the voice
    for (const k in KINDS) curves[k] = makeCurve(KINDS[k].drive);
    g = { input, hp1, hp2, peak, shaper, lp1, lp2, out, hiss };
  }
  ctx.sound._onReady(build);

  function click(t, strength) {      // press-to-talk switch: a 6 ms band-passed tick
    const len = Math.floor(ac.sampleRate * 0.006), buf = ac.createBuffer(1, len, ac.sampleRate), d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len) * strength;
    const s = ac.createBufferSource(); s.buffer = buf; s.connect(g.input); s.start(t);
    s.onended = () => s.disconnect();
  }

  function setKind(k, t) {
    const p = KINDS[k] || KINDS.intercom;
    g.hp1.frequency.setValueAtTime(p.hp, t); g.hp2.frequency.setValueAtTime(p.hp, t);
    g.lp1.frequency.setValueAtTime(p.lp, t); g.lp2.frequency.setValueAtTime(p.lp, t);
    g.peak.frequency.setValueAtTime(p.peakHz, t); g.peak.gain.setValueAtTime(p.peakDb, t);
    g.shaper.curve = curves[k] || curves.intercom;
    return p;
  }

  const cache = new Map();
  async function load(src) {
    if (typeof src !== 'string') return src;
    if (!cache.has(src)) cache.set(src, fetch(src).then((r) => r.arrayBuffer()).then((b) => ac.decodeAudioData(b)));
    return cache.get(src);
  }

  async function say(src, opts = {}) {
    if (!ac || !g) return;
    const buffer = await load(src);
    const kind = KINDS[opts.kind] ? opts.kind : 'intercom';
    const t0 = Math.max(ac.currentTime + 0.05, busyUntil);
    const p = setKind(kind, t0);
    const dur = buffer.duration, tOn = t0 + 0.09, tEnd = tOn + dur;
    busyUntil = tEnd + 0.25;

    click(t0, 0.5);
    g.hiss.gain.setValueAtTime(0, t0);
    g.hiss.gain.linearRampToValueAtTime(p.hiss, t0 + 0.03);
    g.hiss.gain.setValueAtTime(p.hiss, tEnd + 0.08);
    g.hiss.gain.linearRampToValueAtTime(0, tEnd + 0.12);
    click(tEnd + 0.1, 0.35);

    const src0 = ac.createBufferSource(); src0.buffer = buffer;
    const lineGain = ac.createGain(); lineGain.gain.value = (opts.gain ?? 1) * p.gain;
    if (p.fade) {                     // R/T: slow uneven fading of the signal
      lineGain.gain.setValueAtTime(lineGain.gain.value, tOn);
      for (let t = 0.35; t < dur; t += 0.35) lineGain.gain.linearRampToValueAtTime((opts.gain ?? 1) * p.gain * (1 - p.fade * Math.random()), tOn + t);
    }
    src0.connect(lineGain).connect(g.input);
    src0.start(tOn);
    setTimeout(() => ctx.sound.duck?.(4, dur + 0.2), Math.max(0, (tOn - ac.currentTime) * 1000));
    return new Promise((res) => { src0.onended = () => { src0.disconnect(); lineGain.disconnect(); res(); }; });
  }

  ctx.sound.radio = { say, kinds: Object.keys(KINDS), preload: (src) => (ac ? load(src).catch(() => null) : null) };

  if (new URLSearchParams(location.search).get('radio') === 'mic') addTalkButton(ctx, say);
  return {};
}

// ?radio=mic test: hold the button, speak, let go; your words play back through the intercom over the engines.
// Tapping "R/T" switches to the Master Bomber's radio sound.
function addTalkButton(ctx, say) {
  let rec = null, chunks = [], stream = null, kind = 'intercom', held = false;
  const wrap = document.createElement('div');
  wrap.style.cssText = 'position:fixed;right:max(12px,env(safe-area-inset-right));bottom:max(12px,env(safe-area-inset-bottom));z-index:7;display:flex;gap:10px;';
  const mk = (txt) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = txt;
    b.style.cssText = 'min-height:56px;padding:0 18px;border-radius:28px;border:1px solid #c9a24a;background:rgba(0,0,0,.6);color:#f0e6d0;font:16px system-ui;touch-action:none;-webkit-user-select:none;user-select:none;';
    b.addEventListener('pointerdown', (e) => e.stopPropagation()); return b; };
  const kindBtn = mk('Intercom'), talk = mk('Hold to talk');
  kindBtn.addEventListener('click', () => { kind = kind === 'intercom' ? 'rt' : 'intercom'; kindBtn.textContent = kind === 'rt' ? 'R/T (Master Bomber)' : 'Intercom'; });
  wrap.append(kindBtn, talk);
  document.body.append(wrap);

  async function start(e) {
    e.preventDefault(); held = true;
    if (rec || !ctx.sound?.context) return;
    try {
      if (navigator.audioSession) navigator.audioSession.type = 'play-and-record';
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: true } });
      chunks = []; rec = new MediaRecorder(stream);
      rec.ondataavailable = (ev) => ev.data.size && chunks.push(ev.data);
      rec.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop()); rec = null;
        if (navigator.audioSession) navigator.audioSession.type = 'playback';
        talk.textContent = 'Hold to talk';
        try {
          const buf = await ctx.sound.context.decodeAudioData(await new Blob(chunks).arrayBuffer());
          await say(buf, { kind, gain: 1.6 });
        } catch (err) { talk.textContent = 'Could not play: ' + err.message; }
      };
      rec.start(); talk.textContent = 'Talking... let go';
      if (!held) setTimeout(stop, 600);   // let go before the mic opened
    } catch (err) { talk.textContent = 'Mic blocked: ' + err.message; }
  }
  const stop = () => { held = false; if (rec && rec.state === 'recording') rec.stop(); };
  talk.addEventListener('pointerdown', start);
  talk.addEventListener('pointerup', stop);
  talk.addEventListener('pointercancel', stop);
  talk.addEventListener('pointerleave', stop);
}

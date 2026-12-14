// Hydraulic whine of the rear turret while it swings (review 14 Dec). Rides on ctx.look.moving (0..1, main.js),
// rear view only. 4 audio nodes, built after the first tap: brown-ish noise -> band-pass -> gain, plus a low
// sawtooth motor tone into the same gain. 0 draws.

export function create(ctx) {
  let g = null, lastOn = false;

  function build() {
    const ac = ctx.sound?.context, out = ctx.sound?.output;
    if (!ac || !out) return false;
    const len = ac.sampleRate * 2, buf = ac.createBuffer(1, len, ac.sampleRate), d = buf.getChannelData(0);
    let b = 0;
    for (let i = 0; i < len; i++) { b = (b + 0.02 * (Math.random() * 2 - 1)) / 1.02; d[i] = b * 3.5; }
    const noise = ac.createBufferSource(); noise.buffer = buf; noise.loop = true;
    const bp = ac.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 340; bp.Q.value = 3;
    const motor = ac.createOscillator(); motor.type = 'sawtooth'; motor.frequency.value = 92;
    const gain = ac.createGain(); gain.gain.value = 0;
    noise.connect(bp).connect(gain);
    motor.connect(gain);
    gain.connect(out);
    noise.start(); motor.start();
    g = { ac, bp, motor, gain };
    return true;
  }

  return {
    update() {
      if (!g && !build()) return;
      const m = ctx.look?.turret && ctx.sound.enabled !== false ? (ctx.look.moving || 0) : 0;
      if (!m && !lastOn) return;
      lastOn = m > 0.001;
      const t = g.ac.currentTime;
      g.gain.gain.setTargetAtTime(0.05 * m, t, 0.08);
      g.motor.frequency.setTargetAtTime(78 + 40 * m, t, 0.12);
      g.bp.frequency.setTargetAtTime(260 + 260 * m, t, 0.12);
    },
  };
}

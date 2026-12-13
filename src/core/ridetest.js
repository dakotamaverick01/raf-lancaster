// Automatic ride test (?ridetest, Claude, 5 Dec, owner r17 "can you automate this test?").
// Rides the story as normal and quietly logs the real frame rate and sharpness (pixel ratio) for each part of the
// night. When it's over it shows one line with a Copy button for the review page note box. Nothing to watch.
// Use: ?story&t=130&ridetest  (flak → red → stand-up → green, about 2.7 minutes). Autores stays on, as in the ride.
// Claude-owned (core). Headless runs only check that it works (e.g. &t=280); their fps numbers mean nothing.
const BUILD = 'c4packs';   // bump on every performance change, so a cached old version shows in the line
const PARTS = [[0, 'cruise'], [135, 'flak'], [200, 'red'], [264, 'green']];   // story times from director.js
const END_AT = 290;

export function createRideTest(ctx) {
  const q = new URLSearchParams(location.search);
  if (!q.has('ridetest') || !q.has('story') || q.has('bench')) return { update() {} };
  const { renderer } = ctx;
  let t = Number(q.get('t')) || 0, last = 0, done = false;
  const stats = {};           // part -> { frames: [], minPr }
  const steps = [];           // [story time, new pixel ratio]
  let pr = null, cap = false;
  const caps = [];            // [story time, true/false] when the clean 30 lock turns on/off

  const badge = document.createElement('div');
  badge.style.cssText = 'position:fixed;right:10px;bottom:10px;z-index:20;padding:4px 10px;border-radius:10px;' +
    'background:rgba(0,0,0,.55);color:#f0e6d0;font:12px system-ui,sans-serif;pointer-events:none;';
  badge.textContent = `Ride test · build ${BUILD}`;   // visible on the start screen: wrong build = old cached files
  document.body.append(badge);

  const partAt = (time) => PARTS.filter(([start]) => time >= start).pop()[1];

  function finish() {
    done = true; badge.remove();
    const parts = PARTS.map(([, k]) => k).filter((k) => stats[k]?.frames.length > 10).map((k) => {
      const f = stats[k].frames, sorted = [...f].sort((a, b) => b - a);
      const avg = Math.round(f.length / f.reduce((a, b) => a + b, 0));
      const low = Math.round(1 / sorted[Math.floor(sorted.length * 0.05)]);   // the slowest 5% of frames
      return `${k} ${avg}/${low} pr${stats[k].minPr}${stats[k].cap ? ' 30lock' : ''}`;
    });
    const stepText = steps.length ? steps.map(([s, p]) => `${Math.round(s)}s→${p}`).join(', ') : 'none';
    const capText = caps.length ? caps.map(([s, on]) => `${Math.round(s)}s ${on ? 'on' : 'off'}`).join(', ') : 'none';
    const line = `[build ${BUILD}${ctx.autoRes?.hold ? ' hold' : ''}] Ride test from t=${Number(q.get('t')) || 0} (avg/low fps, lowest pr): ${parts.join(' · ') || 'too short to measure'}` +
      ` · pr changes: ${stepText} · 30 lock: ${capText} · ${navigator.userAgent.match(/iPhone OS [\d_]+/)?.[0] || 'not iPhone'}`;
    window.__rideTest = line;   // for Claude's headless check

    const panel = document.createElement('div');
    panel.style.cssText = 'position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);z-index:20;max-width:86vw;' +
      'padding:14px 18px;border-radius:12px;background:rgba(0,0,0,.82);color:#f0e6d0;font:15px/1.5 system-ui,sans-serif;text-align:center;';
    panel.addEventListener('pointerdown', (e) => e.stopPropagation());
    const h = document.createElement('div'); h.textContent = 'Ride test done. Tap Copy, then paste it in the review page note box.';
    const pre = document.createElement('div'); pre.textContent = line;
    pre.style.cssText = 'margin:10px 0;font:13px ui-monospace,monospace;word-break:break-word;user-select:all;';
    const btn = document.createElement('button'); btn.textContent = 'Copy';
    btn.style.cssText = 'min-height:44px;padding:0 26px;border-radius:22px;border:1px solid #f0e6d0;background:none;color:#f0e6d0;font-size:16px;';
    btn.onclick = () => navigator.clipboard?.writeText(line)
      .then(() => { btn.textContent = 'Copied'; }, () => { btn.textContent = 'Select the line and copy'; });
    panel.append(h, pre, btn);
    document.body.append(panel);
  }

  return {
    // Called once per frame with the same capped dt the director uses, so its clock follows the story.
    update(dt) {
      const now = performance.now() / 1000, real = last ? now - last : 0;   // real frame time for fps
      last = now;
      if (done || !ctx.started) return;
      t += dt;
      const p = Number(renderer.getPixelRatio().toFixed(2));
      if (pr !== null && p !== pr) steps.push([t, p]);
      pr = p;
      const c = ctx.frameCap === 30;
      if (c !== cap) caps.push([t, c]);
      cap = c;
      const part = partAt(t);
      const s = (stats[part] ||= { frames: [], minPr: p });
      s.minPr = Math.min(s.minPr, p);
      if (c) s.cap = true;
      if (real > 0 && real < 0.5) s.frames.push(real);   // skip loading hitches and background tabs
      const left = Math.max(0, END_AT - t);
      badge.textContent = `Ride test ${BUILD} · ${part} · ${Math.floor(left / 60)}:${String(Math.floor(left % 60)).padStart(2, '0')} left`;
      if (t >= END_AT) finish();
    },
  };
}

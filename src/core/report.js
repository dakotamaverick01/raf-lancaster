// One-tap phone report (Claude, 13 Dec). A small "Copy results" button, bottom-left, on every page except ?bench
// (the bench has its own Copy). It copies one line the owner pastes straight into the chat:
// view, load, sharpness, 30-lock, draws/tris, and the fps history in 10-second steps (avg/slowest frame).
// ?test=look|still&secs=N runs a guided test with a countdown (the test hub, tests.html, links to these).
// Every 10 s also notes autores changes, so "fps 30" can be told apart from "locked to 30 on purpose".
const STEP = 10;

export function createReport(ctx) {
  const q = new URLSearchParams(location.search);
  if (q.has('bench') || q.get('perf') === '0') return { update() {} };
  const btn = document.createElement('button');
  btn.id = 'report';
  btn.textContent = 'Copy results';
  document.body.appendChild(btn);

  // Guided test (?test=look|still&secs=120): a big countdown with what to do, then Done + one Copy button.
  const mode = q.get('test'), secsTotal = Number(q.get('secs') || 120);
  let panel = null, finished = false, testT = 0;
  if (mode) {
    panel = document.createElement('div');
    panel.style.cssText = 'position:fixed;left:50%;top:14%;transform:translateX(-50%);z-index:20;white-space:pre-line;' +
      'padding:10px 20px;border-radius:12px;background:rgba(0,0,0,.6);color:#f0e6d0;font:16px/1.4 system-ui,sans-serif;' +
      'text-align:center;pointer-events:none;';
    panel.textContent = 'Tap to board, then follow this box.';
    document.body.appendChild(panel);
  }
  const todo = mode === 'still' ? "PUT THE PHONE DOWN. DON'T TOUCH IT." : mode === 'watch' ? 'Just watch (sound on). Drag to look around the plane; it swings back for the big moments.'
    : 'LOOK AROUND SLOWLY with your thumb.';
  if (mode === 'watch') panel.style.cssText += 'top:8px;font-size:12px;padding:4px 12px;background:rgba(0,0,0,.35);';
  const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.max(0, Math.ceil(s % 60))).padStart(2, '0')}`;
  function finish() {
    finished = true;
    panel.style.cssText += 'top:50%;transform:translate(-50%,-50%);background:rgba(0,0,0,.85);pointer-events:auto;';
    panel.textContent = 'Done. Tap Copy, then paste it in the chat.\n\n';
    const b = document.createElement('button');
    b.textContent = 'Copy';
    b.style.cssText = 'min-height:48px;padding:0 32px;border-radius:24px;border:1px solid #f0e6d0;background:none;color:#f0e6d0;font-size:18px;';
    b.addEventListener('pointerdown', (e) => e.stopPropagation());
    b.addEventListener('click', () => btn.click());
    panel.appendChild(b);
  }

  const t0 = performance.now();
  const hist = [];   // per window: avg fps / slowest frame's fps / draw ms
  const events = [];
  let frames = 0, time = 0, worst = 0, lastLock = false, lastPr = 0;
  // Draw-time meter (guided tests only, 13 Dec): every 30th frame wait for the graphics chip to finish (like the
  // bench) and note the whole frame's ms. Per 10-s window it shows whether the chip slows as the phone warms up.
  const gl = mode ? ctx.renderer.getContext() : null, px = new Uint8Array(4);
  let drawN = 0, drawSum = 0, drawCnt = 0;
  const slow = [];   // times of single slow frames (> 25 ms), to spot a regular hitch
  // Slow-patch detective (13 Dec, owner's cockpit test: ~8 s of a missed frame every 0.2 s at 88 s, at 39 s the
  // run before). A patch = slow frames less than 1.5 s apart. For each patch: when, how long, how many slow frames,
  // where the camera pointed (yaw/pitch°), flak bursts per second during it, and the script time (JS ms) of its
  // frames against the normal JS ms. JS about normal = the graphics chip (or heat) is the bottleneck, not our code
  // or garbage collection. Big single hitches (> 45 ms) are listed apart with their own JS ms.
  const patches = [], big = [];
  let touching = 0;   // fingers on the screen: a patch only while dragging points at touch handling, not drawing
  addEventListener('pointerdown', () => { touching++; }, true);
  const lift = () => { touching = Math.max(0, touching - 1); };
  addEventListener('pointerup', lift, true); addEventListener('pointercancel', lift, true);
  let patch = null, jsSum = 0, jsN = 0, lastBump = ctx.motion?.bumpId ?? 0, bumpsAll = 0, runT = 0;
  const deg = (r) => Math.round((((r * 180) / Math.PI) % 360 + 540) % 360 - 180);
  const fmtPatch = (p) => `${p.at}s for ${p.len.toFixed(1)}s: ${p.n} slow, look ${p.yaw}/${p.pitch}, ` +
    `flak ${(p.bumps / Math.max(p.len, 1)).toFixed(1)}/s, touch ${Math.round((100 * p.touch) / p.frames)}%, js ${(p.js / p.frames).toFixed(1)}ms`;

  function line() {
    const info = ctx.lastInfo || ctx.renderer.info.render;
    const secs = Math.round((performance.now() - t0) / 1000);
    const ua = navigator.userAgent.match(/iPhone OS [\d_]+|Android [\d.]+|Mac OS X [\d_]+/)?.[0] ?? 'other';
    return `RAF Lancaster test · ${location.search || '(no options)'} · view ${ctx.view ?? '?'} · load ${ctx.load ?? 1}` +
      ` · ${secs}s · pr ${ctx.renderer.getPixelRatio().toFixed(2)}${ctx.frameCap === 30 ? ' · LOCKED 30' : ''}` +
      ` · draws ${info.calls} tris ${(info.triangles / 1000).toFixed(0)}k · ${ua.replace(/_/g, '.')}` +
      `\nfps per ${STEP}s (avg/slowest${gl ? '/draw ms' : ''}): ${hist.join(' ') || 'none yet'}` +
      (events.length ? `\nchanges: ${events.join(' · ')}` : '') +
      (slow.length ? `\nslow frames at (s): ${slow.slice(-20).join(' ')}` : '') +
      `\nslow patches (${patches.length + (patch ? 1 : 0)}): ${[...patches, ...(patch ? [patch] : [])].slice(-8).map(fmtPatch).join(' · ') || 'none'}` +
      ` · normal js ${jsN ? (jsSum / jsN).toFixed(1) : '?'}ms, flak ${runT > 0 ? (bumpsAll / runT).toFixed(1) : '?'}/s` +
      (big.length ? `\nbig hitches (s:js ms): ${big.slice(-12).join(' ')}` : '');
  }

  btn.addEventListener('click', async (e) => {
    e.stopPropagation();
    const text = line();
    try { await navigator.clipboard.writeText(text); btn.textContent = 'Copied ✓'; }
    catch { window.prompt('Copy this:', text); }
    setTimeout(() => { btn.textContent = 'Copy results'; }, 1500);
  });

  return {
    // jsMs: script time of this frame (main.js measures it), to tell our code apart from the graphics chip.
    update(dt, jsMs = 0) {
      if (!ctx.started) return;
      if (gl && ++drawN % 30 === 0) {
        const w0 = performance.now();
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
        drawSum += jsMs + performance.now() - w0; drawCnt++;
      }
      if (panel && !finished) {
        testT += dt;
        panel.textContent = `${todo}\n${mmss(secsTotal - testT)} left`;
        if (testT >= secsTotal) finish();
      }
      frames++; time += dt; worst = Math.max(worst, dt);
      const nowS = (performance.now() - t0) / 1000;
      const bumped = ctx.motion && ctx.motion.bumpId !== lastBump;
      if (bumped) { lastBump = ctx.motion.bumpId; bumpsAll++; }
      runT += dt;
      const isSlow = dt > (ctx.frameCap ? 0.045 : 0.025);   // at the 30 lock a slow frame is a missed 30
      if (dt > 0.045 && nowS > 3) big.push(`${nowS.toFixed(1)}:${jsMs.toFixed(0)}`);
      if (patch && nowS - patch.last > 1.5) { patch.len = patch.last - patch.start; if (patch.n >= 4) patches.push(patch); patch = null; }   // 1–3 slow frames = a hitch, not a patch
      if (isSlow) {
        slow.push(nowS.toFixed(1));
        if (!patch) {
          patch = { start: nowS, at: Math.round(nowS), last: nowS, len: 0, n: 0, js: 0, frames: 0, bumps: 0, touch: 0,
            yaw: deg(ctx.camera.rotation.y), pitch: deg(ctx.camera.rotation.x) };
        }
        patch.n++; patch.last = nowS;
      }
      if (patch) {
        patch.len = Math.max(patch.len, nowS - patch.start); patch.js += jsMs; patch.frames++; if (touching) patch.touch++;
        if (bumped) patch.bumps++;
      } else if (dt < 0.02) { jsSum += jsMs; jsN++; }
      const secs = Math.round((performance.now() - t0) / 1000);
      const lock = ctx.frameCap === 30, pr = ctx.renderer.getPixelRatio();
      if (lock !== lastLock) { events.push(`${secs}s ${lock ? '30-lock on' : '30-lock off'}`); lastLock = lock; }
      if (lastPr && pr !== lastPr) events.push(`${secs}s pr ${pr.toFixed(2)}`);
      lastPr = pr;
      if (time >= STEP) {
        hist.push(`${Math.round(frames / time)}/${Math.round(1 / worst)}${drawCnt ? '/' + (drawSum / drawCnt).toFixed(1) : ''}`);
        drawSum = 0; drawCnt = 0;
        frames = 0; time = 0; worst = 0;
      }
    },
  };
}

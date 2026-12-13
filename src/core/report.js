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
  const todo = mode === 'still' ? "PUT THE PHONE DOWN. DON'T TOUCH IT." : 'LOOK AROUND SLOWLY with your thumb.';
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
  const hist = [];
  const events = [];
  let frames = 0, time = 0, worst = 0, lastLock = false, lastPr = 0;
  const slow = [];   // times of single slow frames (> 25 ms), to spot a regular hitch

  function line() {
    const info = ctx.lastInfo || ctx.renderer.info.render;
    const secs = Math.round((performance.now() - t0) / 1000);
    const ua = navigator.userAgent.match(/iPhone OS [\d_]+|Android [\d.]+|Mac OS X [\d_]+/)?.[0] ?? 'other';
    return `RAF Lancaster test · ${location.search || '(no options)'} · view ${ctx.view ?? '?'} · load ${ctx.load ?? 1}` +
      ` · ${secs}s · pr ${ctx.renderer.getPixelRatio().toFixed(2)}${ctx.frameCap === 30 ? ' · LOCKED 30' : ''}` +
      ` · draws ${info.calls} tris ${(info.triangles / 1000).toFixed(0)}k · ${ua.replace(/_/g, '.')}` +
      `\nfps per ${STEP}s (avg/slowest): ${hist.join(' ') || 'none yet'}` +
      (events.length ? `\nchanges: ${events.join(' · ')}` : '') +
      (slow.length ? `\nslow frames at (s): ${slow.slice(-40).join(' ')}` : '');
  }

  btn.addEventListener('click', async (e) => {
    e.stopPropagation();
    const text = line();
    try { await navigator.clipboard.writeText(text); btn.textContent = 'Copied ✓'; }
    catch { window.prompt('Copy this:', text); }
    setTimeout(() => { btn.textContent = 'Copy results'; }, 1500);
  });

  return {
    update(dt) {
      if (!ctx.started) return;
      if (panel && !finished) {
        testT += dt;
        panel.textContent = `${todo}\n${mmss(secsTotal - testT)} left`;
        if (testT >= secsTotal) finish();
      }
      frames++; time += dt; worst = Math.max(worst, dt);
      if (dt > 0.025 && !ctx.frameCap) slow.push(((performance.now() - t0) / 1000).toFixed(1));
      const secs = Math.round((performance.now() - t0) / 1000);
      const lock = ctx.frameCap === 30, pr = ctx.renderer.getPixelRatio();
      if (lock !== lastLock) { events.push(`${secs}s ${lock ? '30-lock on' : '30-lock off'}`); lastLock = lock; }
      if (lastPr && pr !== lastPr) events.push(`${secs}s pr ${pr.toFixed(2)}`);
      lastPr = pr;
      if (time >= STEP) {
        hist.push(`${Math.round(frames / time)}/${Math.round(1 / worst)}`);
        frames = 0; time = 0; worst = 0;
      }
    },
  };
}

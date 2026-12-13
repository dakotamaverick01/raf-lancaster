// One-tap phone report (Claude, 13 Dec). A small "Copy results" button, bottom-left, on every page except ?bench
// (the bench has its own Copy). It copies one line the owner pastes straight into the chat:
// view, load, sharpness, 30-lock, draws/tris, and the fps history in 10-second steps (avg/slowest frame).
// Every 10 s also notes autores changes, so "fps 30" can be told apart from "locked to 30 on purpose".
const STEP = 10;

export function createReport(ctx) {
  const q = new URLSearchParams(location.search);
  if (q.has('bench') || q.get('perf') === '0') return { update() {} };
  const btn = document.createElement('button');
  btn.id = 'report';
  btn.textContent = 'Copy results';
  document.body.appendChild(btn);

  const t0 = performance.now();
  const hist = [];
  const events = [];
  let frames = 0, time = 0, worst = 0, lastLock = false, lastPr = 0;

  function line() {
    const info = ctx.renderer.info.render;
    const secs = Math.round((performance.now() - t0) / 1000);
    const ua = navigator.userAgent.match(/iPhone OS [\d_]+|Android [\d.]+|Mac OS X [\d_]+/)?.[0] ?? 'other';
    return `RAF Lancaster test · ${location.search || '(no options)'} · view ${ctx.view ?? '?'} · load ${ctx.load ?? 1}` +
      ` · ${secs}s · pr ${ctx.renderer.getPixelRatio().toFixed(2)}${ctx.frameCap === 30 ? ' · LOCKED 30' : ''}` +
      ` · draws ${info.calls} tris ${(info.triangles / 1000).toFixed(0)}k · ${ua.replace(/_/g, '.')}` +
      `\nfps per ${STEP}s (avg/slowest): ${hist.join(' ') || 'none yet'}` +
      (events.length ? `\nchanges: ${events.join(' · ')}` : '');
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
      frames++; time += dt; worst = Math.max(worst, dt);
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

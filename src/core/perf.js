// On-screen readout for phone testing: frames per second (avg and worst in the
// last 2 s), draw calls and triangles. Hide it with ?perf=0 in the address.
export function createPerf(ctx) {
  const el = document.getElementById('perf');
  if (new URLSearchParams(location.search).get('perf') === '0') { el.remove(); return { update() {} }; }
  ctx.renderer.info.autoReset = false;
  let frames = 0, time = 0, worst = 0;
  return {
    update(dt) {
      frames++; time += dt; worst = Math.max(worst, dt);
      if (time >= 2) {
        const info = ctx.renderer.info.render;
        const pr = Number(ctx.renderer.getPixelRatio().toFixed(2));
        const g = ctx.post?.enabled ? `g${ctx.post.grade}` : 'off';
        const sh = ctx.renderer.shadowMap.enabled ? ' · sh' : '';
        el.textContent =
          `fps ${(frames / time).toFixed(0)}  worst ${(1 / worst).toFixed(0)}\n` +
          `draws ${info.calls}  tris ${(info.triangles / 1000).toFixed(1)}k · pr ${pr} · ${g}${sh}`;
        frames = 0; time = 0; worst = 0;
      }
      const r = ctx.renderer.info.render;
      if (r.calls) ctx.lastInfo = { calls: r.calls, triangles: r.triangles };   // report.js reads this (info is reset here)
      ctx.renderer.info.reset();
    },
  };
}

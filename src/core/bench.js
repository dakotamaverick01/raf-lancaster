// Phone speed test v5 (?bench). Claude-owned (core). Performance plan P0 (v2), P1 (v3: splits the main lit pass), 5 Dec.
// One link, phone down ~6 min: ?story&t=215&bench
// 1. Heat soak: the full scene runs ~3 min so we measure the WARM phone (the one that matters).
// 2. Then each part is switched off in turn (story frozen, flak still live). v3 phases split r19's ~26 ms main pass:
//    light groups, shadows, surface maps, outside, MSAA. Switching lights/shadow type recompiles shaders (SETTLE).
//    For each it records:
//    fps (avg / slowest 5%), CPU ms (our JavaScript per frame) and draw ms (drawing, with the GPU forced to
//    finish on every 4th frame by reading back one pixel). ms numbers don't have Safari's 60/30 cliff.
// 3. Result: Save to the review page (perf/ collection) or Copy. ?bench=short is Claude's headless run.
// v4 (r20 lesson): the phone heats up during the test, so a part measured late looks slower than one measured early.
// Every test now sits between two 'all' readings and its saving is measured against their average.
// v5 (r21 lesson): after 'noshadow' the phone kept drawing without shadows until a later phase forced brand-new
// shaders (likely reuse of a cached shader). Now: recompile() disposes the shader so it is really rebuilt, the
// shadow tests are split (moon shadow / jump shadow), 'noshadow' runs last, and a restore that doesn't come back
// (an 'all' reading far below the middle one) is flagged in the result line. The old 'pcf' test is gone (NEON-040 made
// PCF the default; its undo would have switched the soft filter back on).
const TESTS = [
  ['lamps', '4 cabin lamps off'],
  ['fills', 'Fill lights off (sky, door, rear, front)'],
  ['red', 'Red light and jump spot off'],
  ['moon', 'Moonlight off'],
  ['moonsh', 'Moon shadow off (light stays)'],
  ['jumpsh', 'Jump-light shadow off (light stays)'],
  ['maps', 'Surface detail maps off'],
  ['outside', 'Outside world hidden'],
  ['msaa', 'Anti-aliasing off'],
  ['noshadow', 'Shadows fully off'],
];
const PHASES = [['all', 'Everything on']];
for (const t of TESTS) PHASES.push(t, ['all', 'Everything on']);
const REVIEW = 'https://claude.ai/artifact/Pc5h9NwVJH5R9fZH3Ra3NR';
const SYNC_EVERY = 4;

export function createBench(ctx, post) {
  const q = new URLSearchParams(location.search);
  if (!q.has('bench')) return null;
  const short = q.get('bench') === 'short';
  const SOAK = short ? 4 : Number(q.get('soak') ?? 180), SETTLE = short ? 1 : 3, MEASURE = short ? 2 : 6;
  const { THREE, renderer, scene, camera } = ctx;
  const gl = renderer.getContext();
  const px = new Uint8Array(4);
  const basePr = renderer.getPixelRatio();

  const panel = document.createElement('div');
  panel.style.cssText = 'position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);z-index:20;max-width:86vw;' +
    'padding:14px 18px;border-radius:12px;background:rgba(0,0,0,.78);color:#f0e6d0;font:15px/1.5 system-ui,sans-serif;text-align:center;pointer-events:none;';
  panel.addEventListener('pointerdown', (e) => e.stopPropagation());
  panel.textContent = 'Speed test v5: tap start, then put the phone down for about 6 minutes. Keep the screen on (Low Power Mode off, not charging).';
  document.body.append(panel);

  let phase = -1, clock = 0, done = false, last = 0, n = 0, syncN = 0, compiled = false;
  let acc = null; const results = []; let cpuBy = {};
  const fresh = () => ({ frames: [], cpu: [], draw: [], draws: 0, tris: 0 });

  // Light groups, found once (lighting.js colours: lamps warm, red = jump light, moon = the directional light).
  let groups = null;
  function findGroups() {
    groups = { lamps: [], fills: [], red: [], moon: [] };
    scene.traverse((o) => {
      if (!o.isLight) return;
      const hex = o.color.getHex();
      if (o.isDirectionalLight) groups.moon.push(o);
      else if (hex === 0xe29c58) groups.lamps.push(o);
      else if (hex === 0xff2816) groups.red.push(o);
      else if (o.isPointLight || o.isHemisphereLight) groups.fills.push(o);
    });
  }
  const stash = new Map();
  function recompile() { scene.traverse((o) => { for (const m of [].concat(o.material || [])) { m.dispose(); m.needsUpdate = true; } }); }
  function setMaps(off) {
    scene.traverse((o) => {
      for (const m of [].concat(o.material || [])) {
        if (off) {
          const keep = { normalMap: m.normalMap, roughnessMap: m.roughnessMap, metalnessMap: m.metalnessMap, aoMap: m.aoMap };
          if (!Object.values(keep).some(Boolean)) continue;
          stash.set(m, keep); Object.assign(m, { normalMap: null, roughnessMap: null, metalnessMap: null, aoMap: null });
        } else if (stash.has(m)) Object.assign(m, stash.get(m));
        m.needsUpdate = true;
      }
    });
    if (!off) stash.clear();
  }
  // Each phase switches one thing; undo() puts it back before the next phase.
  function apply(key) {
    if (!groups) findGroups();
    if (groups[key]) for (const l of groups[key]) l.visible = false;   // lights: shaders recompile with fewer
    if (key === 'shadows') ctx.shadowEvery = 1e9;
    if (key === 'noshadow') { renderer.shadowMap.enabled = false; recompile(); }
    if (key === 'moonsh') for (const l of groups.moon) { l.castShadow = false; }
    if (key === 'jumpsh') for (const l of groups.red) if (l.isSpotLight) { l.userData.benchSh = l.castShadow; l.castShadow = false; }
    if (key === 'moonsh' || key === 'jumpsh') { renderer.shadowMap.needsUpdate = true; recompile(); }
    if (key === 'maps') setMaps(true);
    if (key === 'msaa') post.setSamples?.(0);
    const pr = key === 'pr2' ? 2 : basePr;
    if (renderer.getPixelRatio() !== pr) { renderer.setPixelRatio(pr); post.setSize(innerWidth, innerHeight); }
  }
  function undo(key) {
    if (groups?.[key]) for (const l of groups[key]) l.visible = true;
    if (key === 'shadows') ctx.shadowEvery = 2;
    if (key === 'noshadow') { renderer.shadowMap.enabled = true; renderer.shadowMap.needsUpdate = true; recompile(); }
    if (key === 'moonsh') for (const l of groups.moon) l.castShadow = true;
    if (key === 'jumpsh') for (const l of groups.red) if (l.isSpotLight) l.castShadow = l.userData.benchSh ?? true;
    if (key === 'moonsh' || key === 'jumpsh') { renderer.shadowMap.needsUpdate = true; recompile(); }
    if (key === 'maps') setMaps(false);
    if (key === 'msaa') post.setSamples?.(4);
    if (key === 'outside') for (const o of scene.children) if (o !== ctx.plane && !o.isLight) o.visible = true;
  }
  // Re-applied every frame, after the scene modules (they may set their own visibility each frame).
  function hide(key) {
    const b = ctx.plane?.getObjectByName('lightBeams'); if (b) b.visible = key !== 'beams';
    const f = scene.getObjectByName('flakFx'); if (f && key === 'flak') f.visible = false;
    for (const m of [ctx.stick?.mesh, ctx.stick?.standing]) if (m?.isObject3D) m.visible = key !== 'men';
    if (key === 'outside') for (const o of scene.children) if (o !== ctx.plane && !o.isLight) o.visible = false;
  }
  const avg = (a) => (a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0);
  const r1 = (x) => Math.round(x * 10) / 10;

  function close() {
    const f = acc.frames, sorted = [...f].sort((a, b) => b - a);
    const key = PHASES[phase][0];
    results.push({
      k: key,
      fps: Math.round(f.length / f.reduce((a, b) => a + b, 0)),
      low: Math.round(1 / sorted[Math.floor(sorted.length * 0.05)]),
      cpu: r1(avg(acc.cpu)), draw: r1(avg(acc.draw)),
      pr: Number(renderer.getPixelRatio().toFixed(2)), draws: acc.draws, tris: Math.round(acc.tris / 1000),
    });
  }

  function finish() {
    done = true; hide('none');
    const top = Object.entries(cpuBy).sort((a, b) => b[1] - a[1]).slice(0, 4)
      .map(([k, v]) => `${k} ${r1(v / Math.max(1, n))}`).join(', ');
    const ua = navigator.userAgent.match(/iPhone OS [\d_]+/)?.[0] || 'not iPhone';
    // Saving of each test = average of the 'all' readings either side minus the test's own draw ms.
    const saves = [];
    for (let i = 1; i < results.length - 1; i += 2) {
      const base = (results[i - 1].draw + results[i + 1].draw) / 2;
      saves.push(`${results[i].k} ${r1(base - results[i].draw)}`);
    }
    const allR = results.filter((r) => r.k === 'all').map((r) => r.draw);
    const alls = allR.join('→');
    // A restore that didn't come back reads far cheaper than the first 'all' (r21: 22.5 → 10.2). Flag it.
    const mid = [...allR].sort((x, y) => x - y)[allR.length >> 1];
    const bad = allR.some((d) => d < mid * 0.75) ? ' · ⚠ an all-on reading dropped >25%: a restore may have failed' : '';
    const line = `Bench v5 (soak ${SOAK}s, pr ${results[0].pr}; ms saved): ` + saves.join(' · ') +
      ` · all draw ms over time: ${alls} · fps first/last ${results[0].fps}/${results.at(-1).fps}` +
      ` · draws ${results[0].draws} tris ${results[0].tris}k · cpu top: ${top} · ${ua}${bad}`;
    const record = { v: 5, at: new Date().toISOString(), soak: SOAK, ua, results, cpuTop: top, url: location.search };
    window.__bench = { line, record };   // for Claude's headless check

    panel.innerHTML = ''; panel.style.pointerEvents = 'auto';
    const h = document.createElement('div'); h.textContent = 'Done. Tap Save (opens the review page and saves it), or Copy.';
    const pre = document.createElement('div'); pre.textContent = line;
    pre.style.cssText = 'margin:10px 0;font:12px ui-monospace,monospace;word-break:break-word;user-select:all;max-height:40vh;overflow:auto;';
    const btn = (label, fn) => {
      const b = document.createElement('button'); b.textContent = label;
      b.style.cssText = 'min-height:44px;margin:0 6px;padding:0 22px;border-radius:22px;border:1px solid #f0e6d0;background:none;color:#f0e6d0;font-size:16px;';
      b.onclick = () => fn(b); return b;
    };
    const save = btn('Save', () => { location.href = `${REVIEW}#perf=${encodeURIComponent(JSON.stringify(record))}`; });
    const copy = btn('Copy', (b) => navigator.clipboard?.writeText(line)
      .then(() => { b.textContent = 'Copied'; }, () => { b.textContent = 'Select the line and copy'; }));
    panel.append(h, pre, save, copy);
  }

  return {
    // Called once per frame after the scene modules, with this frame's CPU timings from main.js.
    // Returns 'plain' when the plain renderer should draw instead of the film look.
    update(cpuMs, byModule) {
      const now = performance.now() / 1000, dt = last ? now - last : 0;   // real frame time, not the capped dt
      last = now;
      if (done || !ctx.started) return null;
      if (!compiled) { compiled = true; try { renderer.compile(scene, camera); } catch { /* best effort */ } }
      if (phase < 0) {
        phase = 0; clock = -SOAK; acc = fresh(); apply('all');
        navigator.wakeLock?.request('screen').catch(() => {});   // r20: the phone slept mid-test
      }
      if (dt > (short ? 30 : 2)) { if (clock >= 0) { clock = 0; acc = fresh(); } return PHASES[phase][0] === 'post' ? 'plain' : 'film'; }   // woke from sleep: redo this phase
      clock += dt;
      const key = PHASES[phase][0];
      if (clock < 0) {
        panel.textContent = `Speed test v5: warming the phone up, ${Math.ceil(-clock)} s. Leave it still.`;
      } else {
        if (clock > SETTLE && dt > 0) {
          acc.frames.push(dt); acc.cpu.push(cpuMs);
          if (key === 'all') { n++; for (const k in byModule) cpuBy[k] = (cpuBy[k] || 0) + byModule[k]; }   // CPU split per part
        }
        if (clock >= SETTLE + MEASURE) {
          close(); undo(PHASES[phase][0]); phase++; clock = 0; acc = fresh();
          if (phase >= PHASES.length) { finish(); return null; }
          apply(PHASES[phase][0]);
        }
        panel.textContent = `Speed test v5, ${phase + 1} of ${PHASES.length}: ${PHASES[phase][1]}. Leave the phone still.`;
      }
      hide(PHASES[phase][0]);
      return PHASES[phase][0] === 'post' ? 'plain' : 'film';
    },
    // Called around the draw. Every SYNC_EVERY-th frame it forces the GPU to finish, so draw ms is real.
    timeDraw(drawFn) {
      if (done || !ctx.started || phase < 0 || clock < SETTLE) { drawFn(); return; }
      const sync = (++syncN % SYNC_EVERY) === 0;
      const t0 = performance.now();
      drawFn();
      if (!sync) return;
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      acc.draw.push(performance.now() - t0);
      const info = renderer.info.render; acc.draws = info.calls; acc.tris = info.triangles;
    },
  };
}

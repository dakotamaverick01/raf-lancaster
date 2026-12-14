// RAF Lancaster — entry point. Wires core pieces and scene modules, runs the frame loop.
import { createRenderer } from './core/renderer.js';
import { createPerf } from './core/perf.js';
import { createPost } from './core/post.js';
import { createBench } from './core/bench.js';
import { createAutoRes } from './core/autores.js';
import { createReport } from './core/report.js';
import * as flash from './scene/flash.js';
import * as lancInside from './scene/lanc-inside.js';
import * as lancCrew from './scene/lanc-crew.js';
import * as lancKit from './scene/lanc-kit.js';
import * as lancNose from './scene/lanc-nose.js';
import * as lancAft from './scene/lanc-aft.js';
import * as lancAir from './scene/lanc-air.js';
import * as motion from './scene/motion.js';
import * as shake from './scene/shake.js';
import * as bombRaid from './scene/bomb-raid.js';
import * as bombGround from './scene/bomb-ground.js';
import * as bombGroundVideo from './scene/bomb-ground-video.js';
import * as bombMarkers from './scene/bomb-markers.js';
import * as bombBombers from './scene/bomb-bombers.js';
import * as bombDrop from './scene/bomb-drop.js';
import * as bombSky from './scene/bomb-sky.js';
import * as soundBed from './scene/sound-bed.js';
import * as soundFlak from './scene/sound-flak.js';
import * as soundRadio from './scene/sound-radio.js';
import * as soundFx from './scene/sound-fx.js';
import * as director from './scene/director.js';

const VALID_LOADS = new Set([0.5, 1, 1.5, 2]);
const LOOK_SPEED = 0.005;
const PITCH_LIMIT = 1.3;

const q = new URLSearchParams(location.search);
const ctx = createRenderer(document.getElementById('app'));
const viewName = lancInside.VIEWS[q.get('view')] ? q.get('view') : 'cockpit';
const qLoad = parseFloat(q.get('load'));
ctx.view = viewName;
ctx.load = VALID_LOADS.has(qLoad) ? qLoad : 1;
ctx.benchTargets = {};

// Fixed-seat drag-to-look (no walking), matching Whiskey 7's drag feel.
// ?cam=x,y,z,yaw,pitch: review-only free camera (Claude's posing shots); the view's modules stay the same.
const camQ = (q.get('cam') || '').split(',').map(Number);
const seat = camQ.length === 5 && camQ.every(Number.isFinite)
  ? { x: camQ[0], y: camQ[1], z: camQ[2], yaw: camQ[3], pitch: camQ[4] } : lancInside.VIEWS[viewName];
// ?run (S4): the director owns the camera (ctx.shot); a drag looks around on top of it, as far as the seat's
// ctx.shot.look allows. Let go and the look stays put; after 4 s idle it drifts slowly home, and at the big
// moments (ctx.shot.pull) it swings back quickly. Every cut re-centres it.
const directed = q.has('run');
let idle = 0, lastCut = 0;
const clampLook = () => {
  const L = ctx.shot?.look; if (!L) return;
  yaw = Math.max(-L.yaw, Math.min(L.yaw, yaw)); pitch = Math.max(-L.down, Math.min(L.up, pitch));
};
let yaw = directed ? 0 : seat.yaw, pitch = directed ? 0 : seat.pitch;
let lookId = null, lookX = 0, lookY = 0;
const dom = ctx.renderer.domElement;
dom.addEventListener('pointerdown', (e) => {
  if (lookId !== null) return;
  lookId = e.pointerId; lookX = e.clientX; lookY = e.clientY;
  dom.setPointerCapture(e.pointerId);
});
dom.addEventListener('pointermove', (e) => {
  if (e.pointerId !== lookId) return;
  yaw -= (e.clientX - lookX) * LOOK_SPEED;
  pitch = Math.max(-PITCH_LIMIT, Math.min(PITCH_LIMIT, pitch - (e.clientY - lookY) * LOOK_SPEED));
  if (directed) clampLook();
  lookX = e.clientX; lookY = e.clientY;
});
const releaseLook = (e) => { if (e.pointerId === lookId) lookId = null; };
dom.addEventListener('pointerup', releaseLook);
dom.addEventListener('pointercancel', releaseLook);

ctx.camera.fov = 50; // vertical; ~90° across on a phone held sideways, like the target frames (owner, 13 Dec)
ctx.camera.position.set(seat.x, seat.y, seat.z);
ctx.camera.rotation.set(pitch, yaw, 0);
ctx.camera.updateProjectionMatrix();

const SCENE_MODULES = [
  ['flash', flash],
  ['lanc-inside', lancInside],
  ['lanc-aft', lancAft],
  ['lanc-kit', lancKit],
  ['lanc-nose', lancNose],
  ['lanc-air', lancAir],
  ['lanc-crew', lancCrew],
  ['motion', motion],
  ['shake', shake],
  ['bomb-raid', bombRaid],
  q.get('ground') === 'video' ? ['bomb-ground-video', bombGroundVideo] : ['bomb-ground', bombGround],   // NEON-003 A/B
  ['bomb-markers', bombMarkers],
  ['bomb-bombers', bombBombers],
  ['bomb-drop', bombDrop],
  ['bomb-sky', bombSky],
];
if (q.has('raidtest')) ctx.raidTest = q.get('raidtest');
if (!q.has('nosound')) {
  SCENE_MODULES.push(['sound-bed', soundBed], ['sound-flak', soundFlak], ['sound-radio', soundRadio]);
  SCENE_MODULES.push(['sound-fx', soundFx]);
}
SCENE_MODULES.push(['director', director]);   // last: plays the run (?run) once everything else exists
const modules = SCENE_MODULES.map(([, m]) => m.create(ctx));
const names = SCENE_MODULES.map(([n]) => n);

const post = createPost(ctx);
ctx.renderFrame = () => post.render();   // director.js draws each seat once under the black (no hitch at cuts)
window.addEventListener('resize', () => post.setSize(window.innerWidth, window.innerHeight));
const perf = createPerf(ctx);
const perfEl = document.getElementById('perf');
const bench = createBench(ctx, post);
const autoRes = createAutoRes(ctx, post);
const report = createReport(ctx);   // ?: one-tap "Copy results" for phone tests
if (q.has('debug')) window.__lanc = ctx;

document.getElementById('go').addEventListener('click', () => {
  document.getElementById('start').remove();
  ctx.started = true;
  try { ctx.renderer.compile(ctx.scene, ctx.camera); } catch { /* best effort: build shaders now, not mid-look */ }
});

let last = performance.now(), odd = false, shadowN = 0;
ctx.shadowEvery = 2;
const byModule = {};

function frame(now) {
  requestAnimationFrame(frame);
  if (!bench && ctx.frameCap === 30 && (odd = !odd)) return;
  const f0 = performance.now();   // script time of the whole frame, for the slow-patch report
  const dt = Math.min((now - last) / 1000, 0.1);
  last = now;
  const t = now / 1000;
  const c0 = performance.now();

  if (ctx.shot) {
    const s = ctx.shot;
    if (s.cut !== lastCut) { lastCut = s.cut; yaw = pitch = 0; idle = 0; }
    clampLook();
    idle = lookId === null ? idle + dt : 0;
    const rate = lookId !== null ? 0 : s.pull ? 2.2 : idle > 4 ? 0.35 : 0;   // per second
    if (rate) { const k = Math.exp(-dt * rate); yaw *= k; pitch *= k; }
    ctx.camera.position.set(s.x, s.y, s.z);
    ctx.camera.rotation.set(s.pitch + pitch, s.yaw + yaw, 0);
  } else {
    ctx.camera.position.set(seat.x, seat.y, seat.z);
    ctx.camera.rotation.set(pitch, yaw, 0);
  }

  for (let i = 0; i < modules.length; i++) {
    if (!bench) { modules[i].update?.(dt, t); continue; }
    const m0 = performance.now();
    modules[i].update?.(dt, t);
    byModule[names[i]] = performance.now() - m0;
  }
  const cpuMs = performance.now() - c0;

  const every = ctx.frameCap === 30 ? 1 : ctx.shadowEvery;
  if (++shadowN >= every) { shadowN = 0; ctx.renderer.shadowMap.needsUpdate = true; }

  if (bench) {
    const mode = bench.update(cpuMs, byModule);
    bench.timeDraw(mode === 'plain' ? () => ctx.renderer.render(ctx.scene, ctx.camera) : () => post.render());
  } else {
    post.render();
  }

  perf.update(dt);
  if (perfEl && perfEl.textContent && !perfEl.textContent.includes('load ')) {
    perfEl.textContent += ` · load ${ctx.load} · ${ctx.view}`;
  }
  autoRes.update();
  report.update(dt, performance.now() - f0);
}
requestAnimationFrame(frame);

// Automatic resolution + clean 30 (Claude, Performance plan P1-D, 5 Dec; first version 5 Dec from ?bench).
// When the frame rate sags: step sharpness down 2 → 1.75 → 1.5 (never lower: the r18 ride test showed 1.25 looks
// soft and doesn't save flak). If 1.5 still can't hold 60, lock to a clean 30 (ctx.frameCap, main.js) instead of a
// 40-ish judder. Fix from r18: a sharpness change rebuilds the film-look buffers (a hitch); the old version counted
// that hitch as low fps and slid to the floor in 4 s. Now the first second after any change is ignored.
// Once per RETRY seconds it tries one step back up and keeps it only if fps holds; each failed try doubles the wait.
// Story ride (r24, 5 Dec: clean 30 accepted from flak on): once the 30 lock engages it stays on to the end, no
// retries (each retry was a 3-s judder). Free roam keeps retrying.
// Off with ?pr=… (fixed ratio), ?bench, or ?autores=0. ?cap=30 forces the 30 lock (testing).
const ALL_STEPS = [2, 1.75, 1.5];   // with the 1.5 start (P1-A) only the 30 lock is left below it
// RAF Lancaster, 13 Dec: owner's warm bench showed 9 ms (room for 60) yet free roam sat at 30. One 2-s window
// under 55 fps (a hitch while turning to look, a shader compiling) was enough to lock 30 for 30–120 s. Now it needs
// LOW_RUNS slow windows in a row, and ignores the first WARMUP seconds after boarding.
const WARMUP = 10, LOW_RUNS = 3;
const WINDOW = 2, SETTLE = 1, LOW_FPS = 55, HIGH_FPS = 58, RETRY = 30, RETRY_MAX = 120;

export function createAutoRes(ctx, post) {
  const q = new URLSearchParams(location.search);
  if (q.get('cap') === '30') ctx.frameCap = 30;
  // Steady 30 throughout (owner, 13 Dec): a warm iPhone slows the graphics chip ~1.45x within ~40 s (cockpit 11 -> 16 ms,
  // phone-down draw-time meter), so 60 can't hold with an AAA look. Everything runs locked 30 (budget <= 26 ms warm).
  // ?fps=60 brings back the old 60-with-fallback behaviour below, for testing only.
  const fps60 = q.get('fps') === '60';
  if (!fps60 && !q.has('bench')) ctx.frameCap = 30;
  if (!fps60 || q.has('pr') || q.has('bench') || q.get('autores') === '0') return { update() {} };
  const { renderer } = ctx;
  const start = renderer.getPixelRatio();
  const STEPS = [start, ...ALL_STEPS.filter((s) => s < start - 1e-6)];   // never above the starting ratio
  const CAP = STEPS.length;                 // the level past the last sharpness step = locked 30
  let level = 0, frames = 0, time = 0, sinceChange = 0, last = 0;
  let triedUp = false, wait = RETRY, lowRun = 0, sinceStart = 0;
  const holdLock = q.has('story');            // story: the 30 lock, once on, stays on
  ctx.autoRes = { level: 0, cap30: false, hold: holdLock };

  function set(i) {
    const prev = level;
    level = i; sinceChange = 0; frames = 0; time = 0;
    ctx.frameCap = i >= CAP ? 30 : undefined;
    if (i < CAP && (prev >= CAP || STEPS[prev] !== STEPS[i])) {
      if (renderer.getPixelRatio() !== STEPS[i]) { renderer.setPixelRatio(STEPS[i]); post.setSize(innerWidth, innerHeight); }
    }
    ctx.autoRes = { level: i, cap30: i >= CAP, hold: holdLock };
  }

  return {
    update() {
      const now = performance.now() / 1000, dt = last ? now - last : 0;
      last = now;
      if (!ctx.started || dt <= 0 || dt > 0.5) return;   // skip loading hitches and background tabs
      sinceChange += dt; sinceStart += dt;
      if (sinceStart < WARMUP || sinceChange < SETTLE) return;   // skip loading/shader hitches after boarding
      frames++; time += dt;
      if (time < WINDOW) return;
      const fps = frames / time;
      frames = 0; time = 0;
      const target = level >= CAP ? 29 : LOW_FPS;          // at the 30 lock, "too slow" means under 30
      lowRun = fps < target ? lowRun + 1 : 0;
      if (lowRun >= LOW_RUNS && level < CAP) {             // only a sustained slowdown, not a one-off hitch
        lowRun = 0;
        if (triedUp) wait = Math.min(RETRY_MAX, wait * 2);   // the last step up didn't hold: wait longer next time
        triedUp = false;
        set(level + 1);
      } else if (level > 0 && !(holdLock && level >= CAP) && sinceChange > wait && (level >= CAP ? fps >= 29.5 : fps >= HIGH_FPS)) {
        triedUp = true;
        set(level - 1);
      } else if (triedUp && sinceChange > WINDOW * 3) {
        triedUp = false;                                   // the step up held
        wait = RETRY;
      }
    },
  };
}

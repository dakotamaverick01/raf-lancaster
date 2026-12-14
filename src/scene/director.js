// The director (S4): plays the 3 min 45 s run from run-script.js. Cuts between seats (lanc-inside applyView),
// moves the camera (ctx.shot, main.js adds the owner's peek on top and springs it back), fades to and from
// black, shows the title/end cards and the lines as subtitles, and fires the raid cues on ctx.raid / ctx.sound.fx
// / ctx.drop when those exist (NEON-011/012/013); until then it just skips them. Active only with ?run.
// Cost: a few DOM writes per second and a handful of numbers per frame; no draws.
import { VIEWS, applyView } from './lanc-inside.js';
import { LENGTH, SHOTS, BLACK, CARDS, LINES, VOICED, TRAVEL, LEVEL, TURN, CUES, LOOK, PULL } from './run-script.js';

const voiceUrl = (id) => `assets/voices/${id}.mp3`;

const ease = (x) => x * x * (3 - 2 * x);
function keys(list, t) {               // eased value from [[t, v], ...]
  if (t <= list[0][0]) return list[0][1];
  for (let i = 1; i < list.length; i++) {
    const [t1, v1] = list[i];
    if (t <= t1) { const [t0, v0] = list[i - 1]; return v0 + (v1 - v0) * ease((t - t0) / Math.max(1e-6, t1 - t0)); }
  }
  return list[list.length - 1][1];
}
function camKeys(cam, t) {             // [[t, yaw, pitch], ...] -> [yaw, pitch]
  return [keys(cam.map((k) => [k[0], k[1]]), t), keys(cam.map((k) => [k[0], k[2]]), t)];
}

function el(css, parent = document.body) {
  const d = document.createElement('div');
  d.style.cssText = css;
  parent.appendChild(d);
  return d;
}

export function create(ctx) {
  const q = new URLSearchParams(location.search);
  if (!q.has('run')) return {};
  const startAt = parseFloat(q.get('from')) || 0;   // review: ?run&from=110 starts at the bomb doors

  const black = el('position:fixed;inset:0;background:#000;z-index:8;pointer-events:none;opacity:1;');
  const card = el('position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);z-index:9;pointer-events:none;' +
    'color:#e9dfc8;font:600 22px/1.5 Georgia,serif;letter-spacing:.06em;text-align:center;white-space:pre-line;' +
    'opacity:0;transition:opacity 1.2s;max-width:86vw;');
  const sub = el('position:fixed;left:50%;bottom:calc(7vh + env(safe-area-inset-bottom));transform:translateX(-50%);' +
    'z-index:9;pointer-events:none;max-width:78vw;text-align:center;color:#f3ead6;font:17px/1.35 system-ui,sans-serif;' +
    'text-shadow:0 0 6px #000,0 0 2px #000;opacity:0;transition:opacity .25s;');
  const credit = el('position:fixed;right:12px;bottom:8px;z-index:9;pointer-events:none;color:#8a8270;' +
    'font:11px system-ui,sans-serif;opacity:0;transition:opacity 1.2s;');
  credit.textContent = 'Voices: elevenlabs.io';

  ctx.shot = { x: 0, y: 0, z: 0, yaw: 0, pitch: 0, look: LOOK.cockpit, pull: false, cut: 0 };
  let t = startAt, shotI = -1, cueI = 0, lineI = -1, cardI = -1, warmed = 0, done = false, loadT = 0;
  const toLoad = [...new Set(LINES.filter((l) => VOICED.has(l[4]) && l[0] >= startAt).map((l) => l[4]))];
  const subsOn = q.get('subs') !== '0';
  while (cueI < CUES.length && CUES[cueI][0] < startAt - 12) cueI++;   // ?from: replay the last 12 s of cues at board
  // ...and the long-burning greens from any time before, so a mid-run start still shows the aiming point.
  let lateGreens = CUES.filter((c) => c[0] < startAt - 12 && c[1] === 'raid.markers.green');

  function cut(i) {
    shotI = i;
    ctx.shot.cut++;   // main.js re-centres the look at every cut
    ctx.shot.look = LOOK[SHOTS[i].view] || LOOK.cockpit;
    if (ctx.view !== SHOTS[i].view) applyView(ctx, SHOTS[i].view);
  }

  // Draw every seat once under the black so its shaders and textures are ready before the first real cut
  // (no hitch at a cut). Done at board and again at 6 s for models that loaded late.
  function warm() {
    const keep = ctx.view, c = ctx.camera, p = c.position.clone(), r = c.rotation.clone();
    for (const v of ['nose', 'aft', 'rear', 'cockpit']) {
      const s = VIEWS[v];
      applyView(ctx, v);
      ctx.air?.show(v);   // the seat's cabin air too, so its shaders are ready
      c.position.set(s.x, s.y, s.z); c.rotation.set(s.pitch, s.yaw, 0); c.updateMatrixWorld();
      ctx.renderFrame?.();
    }
    applyView(ctx, keep);
    c.position.copy(p); c.rotation.copy(r);
  }

  function fire(what) {
    const [sys, a, b, c] = what.split('.');
    try {
      if (sys === 'raid' && ctx.raid?.[a]) ctx.raid[a](b);
      else if (sys === 'fx' && ctx.sound?.fx) {
        if (a === 'loop') ctx.sound.fx.loop?.(b, c === 'on');
        else ctx.sound.fx.play?.(a, b ? { pan: b === 'left' ? -0.6 : b === 'right' ? 0.6 : 0 } : {});
      } else if (sys === 'drop' && ctx.drop?.[a]) ctx.drop[a]();
      else if (sys === 'turretFx' && ctx.turretFx?.[a]) ctx.turretFx[a]();
      else if (sys === 'sound' && ctx.sound?.[a]) ctx.sound[a](Number(b), Number(c));
    } catch (e) { console.warn('cue', what, e); }
  }

  function end() {
    done = true;
    const again = document.createElement('button');
    again.textContent = 'Fly it again';
    again.style.cssText = 'position:fixed;left:50%;bottom:16vh;transform:translateX(-50%);z-index:10;min-height:48px;' +
      'padding:0 28px;border-radius:24px;border:1px solid #e9dfc8;background:none;color:#e9dfc8;font:16px system-ui;';
    again.addEventListener('click', () => location.reload());
    document.body.appendChild(again);
  }

  return {
    update(dt) {
      if (!ctx.started) return;
      if (warmed === 0 || (warmed === 1 && t > 6)) { warm(); warmed++; }
      if (lateGreens.length) { lateGreens.forEach((c) => fire(c[1])); lateGreens = []; }
      t += dt;
      // Voices load one at a time, in order, mostly under the opening black (14 Dec: loading all 32 at once
      // stuttered the first 35 s on the phone).
      if (ctx.sound?.radio?.preload && ctx.sound.context && (loadT -= dt) <= 0 && toLoad.length) {
        loadT = 0.35;
        ctx.sound.radio.preload(voiceUrl(toLoad.shift()));
      }

      let i = shotI < 0 ? 0 : shotI;
      while (i + 1 < SHOTS.length && t >= SHOTS[i + 1].at) i++;
      if (i !== shotI) cut(i);
      const shot = SHOTS[i], seat = VIEWS[shot.view];
      const [dy, dp] = camKeys(shot.cam, t);
      // Bombs gone: the plane, 4 tons lighter, leaps up (stronger 14 Dec: a sharp rise and a nose-up kick).
      let lift = 0, kick = 0;
      if (shot.lift && t > shot.lift) {
        const u = t - shot.lift;
        lift = 0.5 * Math.min(1, u / 0.3) * Math.exp(-Math.max(0, u - 0.3) / 2.2);
        kick = 0.06 * Math.sin(Math.min(1, u / 0.35) * Math.PI * 0.5) * Math.exp(-u / 1.4);
      }
      Object.assign(ctx.shot, { x: seat.x, y: seat.y + lift, z: seat.z, yaw: seat.yaw + dy, pitch: seat.pitch + dp + kick });

      ctx.shot.pull = PULL.some(([a, b]) => t >= a && t < b);

      black.style.opacity = keys(BLACK, t).toFixed(3);
      const ci = CARDS.findIndex(([a, b]) => t >= a && t < b);
      if (ci !== cardI) {
        cardI = ci;
        card.style.opacity = ci < 0 ? '0' : '1';
        if (ci >= 0) card.textContent = CARDS[ci][2];
        credit.style.opacity = ci >= 0 && CARDS[ci][3] === 'end' ? '1' : '0';
      }

      // Subtitles (until the voices come; then they stay as an option).
      let li = -1;
      for (let k = 0; k < LINES.length && LINES[k][0] <= t; k++) li = k;
      const show = li >= 0 && t < LINES[li][0] + Math.max(2.0, LINES[li][2].length * 0.068);
      if (li !== lineI && li >= 0 && t - LINES[li][0] < 0.5 && VOICED.has(LINES[li][4])) {
        ctx.sound?.radio?.say(voiceUrl(LINES[li][4]), { kind: LINES[li][3] });
      }
      if (li !== lineI) { lineI = li; if (li >= 0) sub.innerHTML = `<b style="font-size:13px;letter-spacing:.08em;color:#c9b98f">${LINES[li][1].toUpperCase()}${LINES[li][3] === 'rt' ? ' (RADIO)' : ''}</b><br>${LINES[li][2]}`; }
      sub.style.opacity = show && subsOn ? '1' : '0';

      if (ctx.raid) {
        ctx.raid.scripted = true;
        ctx.raid.setTravel?.(TRAVEL.from * (1 - (t - TRAVEL.t0) / (TRAVEL.tZero - TRAVEL.t0)));
        ctx.raid.setLevel?.(keys(LEVEL, t));
        ctx.raid.setTurn?.(keys(TURN, t));
      }
      while (cueI < CUES.length && CUES[cueI][0] <= t) fire(CUES[cueI++][1]);
      if (!done && t >= LENGTH) end();
    },
  };
}

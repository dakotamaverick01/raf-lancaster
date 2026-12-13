// src/core/sldebug.js — ?sldebug: on-screen switches for every searchlight candidate (Claude, 5 Dec, r29).
// Goal: the owner switches each light off/on live while passes run and points at the "alien scan" himself.
// Each owner module reads SL every frame (cheap boolean checks, no cost when ?sldebug is absent):
//   spot   lighting.js   borrowed jump spot that slides along the cabin during a cabin sweep
//   shafts beams.js      searchlight shafts in the window haze during a cabin sweep
//   glass  lighting.js   all window panes tint cold-white during a cabin sweep
//   cones  flak-beams.js outside searchlight cones + their ground/cloud glows
//   wash   flak-beams.js close-pass glow outside the windows when an outside cone swings onto the plane
// Live dots: CABIN = a cabin sweep is running (lighting.js), OUTSIDE = an outside cone is on the plane.
// Fire buttons start one of each on demand, so random timing stops getting in the way.

export const SL_DEBUG = /[?&]sldebug/.test(location.search);
export const SL = {
  spot: true, shafts: true, glass: true, cones: true,
  wash: /[?&]slwash=1/.test(location.search),   // r29: the owner found the wash IS the alien scan → off (?slwash=1 = old)
  fireCabin: false, fireOutside: false,   // set by the panel, cleared by the owner module
  cabinNow: 0, outsideNow: 0,             // written by the owner modules, read by the panel
};

const ROWS = [
  ['spot', 'Spot', 'sliding spot inside'],
  ['shafts', 'Shafts', 'window haze shafts'],
  ['glass', 'Glass', 'panes go white'],
  ['cones', 'Cones', 'outside beams'],
  ['wash', 'Wash', 'glow at windows on close pass'],
];

export function initSlDebug(ctx) {
  if (!SL_DEBUG) return;
  // Free roam has no story to start the flak: keep the outside cones running the whole time.
  if (!/[?&]story/.test(location.search)) ctx.flakFx?.setActive(true);

  const css = 'min-height:34px;padding:0 8px;border-radius:6px;font:600 12px/1 system-ui,sans-serif;' +
    'border:1px solid rgba(255,255,255,.35);color:#fff;-webkit-tap-highlight-color:transparent;';
  const wrap = document.createElement('div');
  wrap.style.cssText = 'position:fixed;top:max(8px,env(safe-area-inset-top));left:50%;transform:translateX(-50%);' +
    'z-index:20;display:flex;flex-wrap:wrap;gap:4px;justify-content:center;max-width:96vw;' +
    'padding:4px;border-radius:8px;background:rgba(0,0,0,.55);';
  const stop = (e) => e.stopPropagation();
  wrap.addEventListener('pointerdown', stop);
  wrap.addEventListener('pointermove', stop);
  wrap.addEventListener('pointerup', stop);

  const btn = (label, onTap) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    b.style.cssText = css;
    b.addEventListener('click', onTap);
    wrap.append(b);
    return b;
  };
  const paint = (b, on) => {
    b.style.background = on ? 'rgba(70,150,90,.85)' : 'rgba(150,40,40,.85)';
    b.style.textDecoration = on ? 'none' : 'line-through';
  };

  const toggles = ROWS.map(([key, label, hint]) => {
    const b = btn(label, () => { SL[key] = !SL[key]; paint(b, SL[key]); });
    b.title = hint;
    paint(b, SL[key]);
    return [key, b];
  });

  // Live dots + fire buttons on a second line
  const br = document.createElement('div');
  br.style.cssText = 'flex-basis:100%;height:0;';
  wrap.append(br);
  const dot = (label) => {
    const d = document.createElement('span');
    d.textContent = '● ' + label;
    d.style.cssText = 'font:600 12px/34px system-ui,sans-serif;padding:0 6px;color:#555;';
    wrap.append(d);
    return d;
  };
  const cabinDot = dot('CABIN');
  const fireC = btn('Fire cabin', () => { SL.fireCabin = true; });
  const outDot = dot('OUTSIDE');
  const fireO = btn('Fire outside', () => { SL.fireOutside = true; });
  for (const b of [fireC, fireO]) b.style.background = 'rgba(60,80,120,.85)';
  const allBtn = btn('All on (incl. wash)', () => {
    for (const [key, b] of toggles) { SL[key] = true; paint(b, true); }
  });
  allBtn.style.background = 'rgba(80,80,80,.85)';
  document.body.append(wrap);

  setInterval(() => {
    cabinDot.style.color = SL.cabinNow > 0.05 ? '#9fd0ff' : '#555';
    outDot.style.color = SL.outsideNow > 0.05 ? '#9fd0ff' : '#555';
  }, 100);
}

// Hands at work for the posed crew (stage 3, owner 14 Dec: "their hands just kinda hang there").
// Each frame, after the mixer: slow breathing, then each hand does its job (writing, tapping the Morse key,
// turning a dial, small yoke corrections, flicking switches) by two-bone IK to a moving point, fingers aimed
// along the surface; now and then a bigger beat (navigator checks the Gee box, wireless op presses his earphone)
// with the head glancing at it. three's mixer only rewrites a bone when its clip value changes, so every bone
// touched here is put back (restoreWork) before the next mixer update instead of piling up.
import * as THREE from 'three';
import { reach, turnBone, addLocal } from './crew-pose.js';

const TOUCH = ['spine_02', 'spine_03', 'neck_01', 'Head', 'upperarm_l', 'lowerarm_l', 'hand_l', 'upperarm_r', 'lowerarm_r', 'hand_r'];
const smooth = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
const _p = new THREE.Vector3(), _h = new THREE.Vector3(), _m = new THREE.Vector3(), _d = new THREE.Vector3();
const _hq = new THREE.Quaternion(), _hd = new THREE.Vector3();

export function restoreWork(man) {
  if (man.snap) TOUCH.forEach((n, i) => man.bones[n].quaternion.copy(man.snap[i]));
}

function rng(man) { man.seed = (man.seed * 16807) % 2147483647; return (man.seed - 1) / 2147483646; }

// Offset (plane coords, metres) of a hand doing `act` at time t.
function actOffset(act, t, st) {
  switch (act) {
    case 'write': {   // pencil loops along a line, a new line every ~5 s, a pause to think now and then
      const line = Math.floor(t / 5.2), u = (t % 5.2) / 5.2, think = Math.sin(t * 0.37 + st.ph) > 0.75 ? 0 : 1;
      return [Math.sin(t * 8.7) * 0.008 * think + (line % 3) * 0.02 - 0.02, Math.max(0, Math.sin(t * 8.7 + 1)) * 0.004 * think,
        (u - 0.5) * 0.07 * think + Math.cos(t * 6.1) * 0.006 * think];
    }
    case 'key': {     // Morse: bursts of taps, rests between groups
      const burst = Math.sin(t * 0.9 + st.ph) > -0.2, tap = Math.sin(t * 38) > 0.2 && Math.sin(t * 5.3) > -0.3;
      return [0, burst && tap ? -0.012 : 0, 0];
    }
    case 'tune': return [Math.sin(t * 1.7 + st.ph) * 0.004, Math.sin(t * 0.6) * 0.006, Math.cos(t * 1.7 + st.ph) * 0.006];
    case 'yoke': return [Math.sin(t * 0.5 + st.ph) * 0.012, Math.sin(t * 0.8) * 0.01 + Math.sin(t * 2.3) * 0.003, 0];
    case 'hold': { const k = Math.floor(t / 7 + st.ph); return [Math.sin(k * 2.1) * 0.015, 0, Math.cos(k * 1.7) * 0.02]; }
    default: return [0, 0, 0];
  }
}

// Engineer flicks between spots on his panel: eased moves, holds of 2-4 s.
function spotOffset(spots, t, st) {
  if (!spots) return null;
  if (t >= st.spotT) { st.from = st.to || spots[0]; st.to = spots[Math.floor(st.rand() * spots.length)]; st.spotT = t + 2 + st.rand() * 2.5; st.spot0 = t; }
  const k = smooth((t - st.spot0) / 0.6);
  return st.from.map((v, i) => v + (st.to[i] - v) * k);
}

export function workFrame(man, plane, t) {
  const b = man.bones, pose = man.pose, st = man.work || (man.work = { ph: Math.random() * 6.28, spotT: 0, nextEv: 4 + Math.random() * 6, ev: null });
  if (!man.snap) { man.seed = Math.floor(st.ph * 1e5) + 7; st.rand = () => rng(man); man.snap = TOUCH.map(() => new THREE.Quaternion()); }
  TOUCH.forEach((n, i) => man.snap[i].copy(b[n].quaternion));

  // breathing and a slight head settle
  const br = 0.5 - 0.5 * Math.cos(t * 1.25 + st.ph), s = Math.sin(t * 0.21 + st.ph) * 0.6 + Math.sin(t * 0.13 + st.ph * 2) * 0.4;
  addLocal(b.spine_02, -0.018 * br, 0, 0); addLocal(b.spine_03, -0.012 * br, 0, 0); addLocal(b.Head, 0.01 * s, 0.02 * s, 0);
  man.root.updateMatrixWorld(true);

  // occasional beat (glance + reach)
  const evs = pose.events || [];
  if (!st.ev && evs.length && t > st.nextEv) { st.ev = evs[Math.floor(st.rand() * evs.length)]; st.ev0 = t; }
  let w = 0, evPt = null;
  if (st.ev) {
    const e = st.ev, u = t - st.ev0;
    w = smooth(u / 0.7) * (1 - smooth((u - e.dur + 0.7) / 0.7));
    if (u > e.dur) { st.ev = null; st.nextEv = t + e.gap[0] + st.rand() * (e.gap[1] - e.gap[0]); w = 0; }
    else if (e.to === 'ear') { b.Head.getWorldPosition(_m); plane.worldToLocal(_m); evPt = [_m.x + e.off[0], _m.y + e.off[1], _m.z + e.off[2]]; }
    else evPt = e.to;
  }

  man.holder.getWorldQuaternion(_hq);
  for (const side of ['l', 'r']) {
    const h = pose.hands?.[side];
    if (!h?.at) continue;
    const spot = spotOffset(h.spots, t, st);
    const base = spot || h.at, off = actOffset(h.act, t, st);
    let tgt = [base[0] + off[0], base[1] + off[1], base[2] + off[2]];
    let tip = h.tip;
    if (evPt && st.ev.hand === side) { tgt = tgt.map((v, i) => v + (evPt[i] - v) * w); if (st.ev.tip && w > 0.5) tip = st.ev.tip; }
    plane.localToWorld(_p.set(...tgt));
    const sg = side === 'l' ? 1 : -1;
    const pole = new THREE.Vector3(...(pose.pole?.[side] || [sg * 0.7, -0.6, -0.5])).applyQuaternion(_hq).normalize();
    const hand = b['hand_' + side];
    reach(b['upperarm_' + side], b['lowerarm_' + side], hand, _p, pole);
    // fingers along the surface: aim hand -> middle knuckle in the `tip` direction (plane coords)
    if (tip) {
      hand.getWorldPosition(_h); b['middle_01_' + side].getWorldPosition(_m);
      _d.set(...tip).transformDirection(plane.matrixWorld);
      turnBone(hand, _m.sub(_h), _d, 0.85);
    }
  }
  // glance at the beat
  if (evPt && st.ev.look && w > 0.01) {
    plane.localToWorld(_p.set(...(st.ev.lookAt || evPt)));
    b.Head.getWorldPosition(_h);
    _hd.copy(man.root.userData.headFwd).applyQuaternion(b.Head.getWorldQuaternion(new THREE.Quaternion()));
    turnBone(b.Head, _hd, _p.sub(_h), 0.6 * w);
  }
}

// Station poses for the Lancaster crew (stage 3). Each man starts from a seated Whiskey 7 clip frame, then
// code bends his spine, turns his head to what he is looking at and reaches his hands (two-bone IK) to points
// in the aircraft (yoke horns, nav table, radio). A slow "work loop" (small hand/head drift) is baked into one
// AnimationClip per man at load, so the mixer and crew-layer.js (breathing, sway, flinch) run as before.
import * as THREE from 'three';

const KEYS = 13;
const _v0 = new THREE.Vector3(), _v1 = new THREE.Vector3(), _v2 = new THREE.Vector3(), _v3 = new THREE.Vector3();
const _q0 = new THREE.Quaternion(), _q1 = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
const _e = new THREE.Euler();
const ID = new THREE.Quaternion();

// Rotate `bone` (in world space) by the rotation taking direction `cur` to `want`, scaled by frac.
function turnBone(bone, cur, want, frac = 1) {
  _q0.setFromUnitVectors(_v2.copy(cur).normalize(), _v3.copy(want).normalize());
  if (frac < 1) _q0.copy(ID).slerp(_q0, frac);
  bone.parent.getWorldQuaternion(_q1);
  _q2.copy(_q1).invert().multiply(_q0).multiply(_q1);
  bone.quaternion.premultiply(_q2);
  bone.updateMatrixWorld(true);
}

function wpos(o, out) { return o.getWorldPosition(out); }

// Two-bone IK: upper -> lower -> hand reaches `target` (world), elbow bends toward `pole` (world direction).
function reach(upper, lower, hand, target, pole) {
  const S = wpos(upper, new THREE.Vector3()), E = wpos(lower, new THREE.Vector3()), H = wpos(hand, new THREE.Vector3());
  const a = S.distanceTo(E), b = E.distanceTo(H);
  const toT = target.clone().sub(S);
  const d = Math.min(Math.max(toT.length(), Math.abs(a - b) + 1e-3), a + b - 1e-3);
  const dir = toT.normalize();
  const x = (a * a - b * b + d * d) / (2 * d), h = Math.sqrt(Math.max(a * a - x * x, 0));
  const side = pole.clone().sub(dir.clone().multiplyScalar(pole.dot(dir))).normalize();
  const Ew = S.clone().addScaledVector(dir, x).addScaledVector(side, h);
  turnBone(upper, E.clone().sub(S), Ew.clone().sub(S));
  const E2 = wpos(lower, new THREE.Vector3()), H2 = wpos(hand, new THREE.Vector3());
  turnBone(lower, H2.sub(E2), S.clone().addScaledVector(dir, d).sub(E2));
}

function addLocal(bone, x, y, z) {
  if (!bone) return;
  bone.quaternion.multiply(_q0.setFromEuler(_e.set(x, y, z, 'XYZ')));
}

function solveHands(bones, holder, plane, pose, ph) {
  const w1 = Math.sin(ph), w2 = Math.sin(ph * 2 + 1.3);
  const hq = holder.getWorldQuaternion(new THREE.Quaternion());
  for (const s of ['l', 'r']) {
    const tgt = pose.hands?.[s];
    if (!tgt) continue;
    const dr = pose.drift?.[s] || [0, 0, 0];
    const p = plane.localToWorld(new THREE.Vector3(tgt[0] + dr[0] * w1, tgt[1] + dr[1] * w2, tgt[2] + dr[2] * w1));
    const sg = s === 'l' ? 1 : -1;
    const pole = new THREE.Vector3(...(pose.pole?.[s] || [sg * 0.7, -0.6, -0.5])).applyQuaternion(hq).normalize();
    reach(bones['upperarm_' + s], bones['lowerarm_' + s], bones['hand_' + s], p, pole);
    if (pose.wrist?.[s]) addLocal(bones['hand_' + s], ...pose.wrist[s]);
  }
}

// Working men skip Whiskey 7's crew-layer (its bench sway and flinches threw these poses around, owner 14 Dec):
// just slow breathing and a slight settle, then the hands are pinned back on what they hold.
// three's mixer only rewrites a bone when its clip value changes, and these poses hold the spine still, so the
// life offsets are taken off again (undoLife) before each mixer update instead of piling up frame after frame.
const LIFE = ['spine_02', 'spine_03', 'Head'];
export function undoLife(man) {
  if (!man.lifeQ) return;
  LIFE.forEach((n, i) => man.bones[n].quaternion.multiply(man.lifeQ[i].clone().invert()));
}
export function calmLife(man, t) {
  const b = man.bones, ph = man.lifePhase ?? (man.lifePhase = Math.random() * 6.28);
  const br = 0.5 - 0.5 * Math.cos(t * 1.25 + ph);
  const s = Math.sin(t * 0.21 + ph) * 0.6 + Math.sin(t * 0.13 + ph * 2) * 0.4;
  const rot = [[-0.018 * br, 0, 0], [-0.012 * br, 0, 0], [0.01 * s, 0.025 * s, 0]];
  man.lifeQ = man.lifeQ || LIFE.map(() => new THREE.Quaternion());
  LIFE.forEach((n, i) => {
    man.lifeQ[i].setFromEuler(_e.set(...rot[i], 'XYZ'));
    b[n].quaternion.multiply(man.lifeQ[i]);
  });
}

// After the life layer has added breathing, sway and flinches, put the hands back on what they hold.
export function pinHands(man, plane) {
  const pose = man.pose;
  if (!pose?.hands) return;
  const ph = ((man.action.time % pose.period) / pose.period) * Math.PI * 2;
  man.root.updateMatrixWorld(true);
  solveHands(man.bones, man.holder, plane, pose, ph);
}

// Bake one looping clip for this man. `pose` (plane coords, metres):
//   lean: {spine_01:[x,y,z], ...} local euler radians; look: [x,y,z]; hands: {l:[x,y,z], r:[x,y,z]};
//   drift: {l:[dx,dy,dz], r:[...], look:[...]} amplitude of the slow work loop; period seconds.
export function bakeStationClip(root, holder, plane, baseClip, pose, name) {
  const bones = {};
  root.traverse((o) => { if (o.isBone) bones[o.name] = o; });
  const list = Object.values(bones);
  const mixer = new THREE.AnimationMixer(root);
  mixer.clipAction(baseClip).play();
  mixer.update(pose.baseT ?? 1.2);
  const baseQ = list.map((b) => b.quaternion.clone());
  const basePos = list.map((b) => b.position.clone());
  mixer.stopAllAction(); mixer.uncacheRoot(root);
  plane.updateMatrixWorld(true);

  // head's forward axis, in head space, from the man's facing (+Z in his own space)
  list.forEach((b, i) => { b.quaternion.copy(baseQ[i]); b.position.copy(basePos[i]); });
  holder.updateMatrixWorld(true);
  const fwdW = new THREE.Vector3(0, 0, 1).applyQuaternion(holder.getWorldQuaternion(new THREE.Quaternion()));
  const headFwd = fwdW.clone().applyQuaternion(bones.Head.getWorldQuaternion(new THREE.Quaternion()).invert());
  const toWorld = (p) => plane.localToWorld(new THREE.Vector3(...p));
  pose.period = pose.period || 6;
  const period = pose.period;
  const times = [], qv = list.map(() => []);

  for (let k = 0; k < KEYS; k++) {
    const t = (k / (KEYS - 1)) * period, ph = (k / (KEYS - 1)) * Math.PI * 2;
    const w1 = Math.sin(ph), w2 = Math.sin(ph * 2 + 1.3);
    list.forEach((b, i) => { b.quaternion.copy(baseQ[i]); b.position.copy(basePos[i]); });
    for (const [bn, r] of Object.entries(pose.lean || {})) addLocal(bones[bn], ...r);
    root.updateMatrixWorld(true);
    solveHands(bones, holder, plane, pose, ph);
    if (pose.look) {
      const dl = pose.drift?.look || [0, 0, 0];
      const tgt = toWorld([pose.look[0] + dl[0] * w2, pose.look[1] + dl[1] * w1, pose.look[2] + dl[2] * w2]);
      for (const [bn, f] of [['neck_01', 0.4], ['Head', 1]]) {
        const hp = wpos(bones.Head, new THREE.Vector3());
        const cur = headFwd.clone().applyQuaternion(bones.Head.getWorldQuaternion(new THREE.Quaternion()));
        turnBone(bones[bn], cur, tgt.sub(hp), f);
        tgt.add(hp);
      }
    }
    times.push(t);
    list.forEach((b, i) => qv[i].push(b.quaternion.x, b.quaternion.y, b.quaternion.z, b.quaternion.w));
  }
  const tracks = list.map((b, i) => new THREE.QuaternionKeyframeTrack(`${b.name}.quaternion`, times, qv[i]));
  baseClip.tracks.filter((tr) => tr.name.endsWith('.position')).forEach((tr) => {
    const b = bones[tr.name.split('.')[0]];
    if (b) tracks.push(new THREE.VectorKeyframeTrack(tr.name, [0, period], [...b.position.toArray(), ...b.position.toArray()]));
  });
  return new THREE.AnimationClip(name, period, tracks);
}

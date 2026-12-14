// Hero props for the pilot's cockpit: the owner's Meshy AI models (instrument panel, control column, pilot's seat,
// engineer's fuel panel, throttle quadrant, nav table, radio stack,
// Gee box, oxygen bottles, crew panels, fuse box),
// slimmed for the phone (Draco, 1024 textures, ~20k tris each). They replace the baked Blender panel
// face and yoke: cutBoxes() deletes the old geometry they cover, once, when cockpit.glb loads.
import * as THREE from 'three';
import { attachFlashShader } from './flash.js';

// Scene coords inside the plane (x starboard, y up, -z forward). Old panel face is z = -3.35.
export const PROPS = [
  // 1.90 x 0.78 model units -> 1.58 m wide; back sits on the old panel face, top tucks under the coaming.
  { file: 'assets/models/meshy-panel.glb', name: 'meshyPanel', scale: 0.83, pos: [0, 0.915, -3.295], glow: 0.35 },
  // 1.0 x 1.9 units -> ~0.48 m wheel, column stands on the floor where the old one did.
  { file: 'assets/models/meshy-yoke.glb', name: 'meshyYoke', scale: 0.48, pos: [-0.44, 0.457, -2.99], glow: 0 },
  // 1.4 x 1.9 x 1.35 units -> 0.64 m wide, pan at ~0.3 m where the pilot sits; faces forward (turned 180°).
  { file: 'assets/models/meshy-seat.glb', name: 'meshySeat', scale: 0.46, pos: [-0.44, 0.437, -2.53], rotY: Math.PI, glow: 0 },
  // Flight engineer's fuel panel on the starboard wall: 1.9 x 1.72 units -> 0.66 x 0.6 m, faces port (turned -90°).
  { file: 'assets/models/meshy-engineer-panel.glb', name: 'meshyEngPanel', scale: 0.35, pos: [0.83, 0.88, -2.55], rotY: -Math.PI / 2, glow: 0.35 },
  // Throttle quadrant on the old pedestal (top y 0.68): 8 levers in a row across, pushed forward (turned 90°).
  { file: 'assets/models/meshy-throttles.glb', name: 'meshyThrottles', scale: 0.17, pos: [-0.02, 0.842, -2.86], rotY: Math.PI / 2, glow: 0 },
  // Behind the curtain (aft hull): navigator's table + seat against the port wall, chair toward the aisle,
  // and the wireless operator's T1154/R1155 stack on his desk, faces turned to the aisle so they read from forward.
  { file: 'assets/models/meshy-nav-table.glb', name: 'meshyNavTable', scale: 0.6, pos: [-0.58, 0.572, -0.6], rotY: Math.PI / 2, glow: 0 },
  { file: 'assets/models/meshy-radio.glb', name: 'meshyRadio', scale: 0.3, pos: [-0.79, 1.04, 0.65], rotY: Math.PI / 2, glow: 0.2 },
  // Gee indicator on a shelf above the nav table, screen toward the navigator; oxygen bottle rack on the starboard floor.
  { file: 'assets/models/meshy-gee.glb', name: 'meshyGee', scale: 0.2, pos: [-0.70, 1.26, -0.30], rotY: 0, glow: 0.35 },
  { file: 'assets/models/meshy-oxygen.glb', name: 'meshyOxygen', scale: 0.4, pos: [0.52, 0.113, 1.0], rotY: Math.PI / 2, glow: 0 },
  // Wall dressing: crew oxygen/intercom panel at three stations (pilot port wall, engineer starboard, wireless op),
  // an open fuse box on the port cockpit wall. Backs sit on the skin; faces point into the cabin.
  { file: 'assets/models/meshy-crew-panel.glb', name: 'meshyCrewPanelPilot', scale: 0.18, pos: [-0.89, 0.75, -1.95], rotY: Math.PI / 2, glow: 0.2 },
  { file: 'assets/models/meshy-crew-panel.glb', name: 'meshyCrewPanelEng', scale: 0.18, pos: [0.885, 0.75, -1.45], rotY: -Math.PI / 2, glow: 0.2 },
  { file: 'assets/models/meshy-crew-panel.glb', name: 'meshyCrewPanelWop', scale: 0.18, pos: [-0.92, 1.1, 1.25], rotY: Math.PI / 2, glow: 0.2 },
  { file: 'assets/models/meshy-fuse-box.glb', name: 'meshyFuseBoxStbd', scale: 0.17, pos: [0.877, 1.1, 0.6], rotY: -Math.PI / 2, glow: 0 },
  { file: 'assets/models/meshy-crew-panel.glb', name: 'meshyCrewPanelStbdAft', scale: 0.18, pos: [0.92, 1.05, 1.9], rotY: -Math.PI / 2, glow: 0.2 },
  { file: 'assets/models/meshy-fuse-box.glb', name: 'meshyFuseBox', scale: 0.17, pos: [-0.74, 0.5, -2.62], rotY: Math.PI / 2, glow: 0 },
];

// Old geometry the props cover (triangles wholly inside are dropped).
export const CUTS = [
  { min: [-0.66, -0.01, -3.12], max: [-0.22, 1.07, -2.86] },   // old spectacle yoke + column
  { min: [-0.80, 0.58, -3.346], max: [0.80, 1.235, -3.27] },   // old dial bezels, dial faces, toggles
  { min: [-0.76, -0.01, -2.85], max: [-0.12, 1.34, -2.18] },   // old pilot's seat + armour plate
  { min: [0.70, 0.62, -3.10], max: [1.00, 1.22, -2.00] },      // old engineer's panel, dials, fuel cocks
  { min: [-0.20, 0.70, -3.10], max: [0.16, 1.00, -2.62] },     // old throttle levers (pedestal kept)
  // Blackout-curtain frames behind the seats (owner: hid the nav/radio stations). The roof hoop they share
  // is rebuilt in lanc-kit.js.
  { min: [-0.97, 0.12, -1.30], max: [-0.07, 1.82, -1.21] },
  { min: [0.59, 0.12, -1.30], max: [0.97, 1.82, -1.21] },
];

const _v = new THREE.Vector3();

export function cutBoxes(root, cuts = CUTS) {
  const boxes = cuts.map((c) => new THREE.Box3(new THREE.Vector3(...c.min), new THREE.Vector3(...c.max)));
  root.updateMatrixWorld(true);
  const rootInv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  root.traverse((obj) => {
    if (!obj.isMesh || (obj.name || '').includes('Glass')) return;
    const geo = obj.geometry;
    const pos = geo.attributes.position;
    const m = new THREE.Matrix4().multiplyMatrices(rootInv, obj.matrixWorld);
    const inside = new Uint8Array(pos.count);
    for (let i = 0; i < pos.count; i++) {
      _v.fromBufferAttribute(pos, i).applyMatrix4(m);
      inside[i] = boxes.some((b) => b.containsPoint(_v)) ? 1 : 0;
    }
    const src = geo.index ? geo.index.array : null;
    const n = src ? src.length : pos.count;
    const keep = [];
    for (let t = 0; t < n; t += 3) {
      const a = src ? src[t] : t, b = src ? src[t + 1] : t + 1, c = src ? src[t + 2] : t + 2;
      if (!(inside[a] && inside[b] && inside[c])) keep.push(a, b, c);
    }
    if (keep.length === n) return;
    geo.setIndex(keep);
  });
}

export function loadProps(ctx, group, loader) {
  // A prop used more than once (crew panel x4, fuse box x2) loads and decodes once; the repeats are clones that
  // share its geometry, textures and material (review 14 Dec). Repeats of one file share the same glow.
  const cache = new Map();
  return PROPS.map((p) => {
    const first = !cache.has(p.file);
    if (first) cache.set(p.file, loader.loadAsync(p.file).then((gltf) => { prep(gltf.scene, p); return gltf.scene; }));
    return cache.get(p.file).then((tpl) => {
      const root = first ? tpl : tpl.clone();
      root.name = p.name;
      root.scale.setScalar(p.scale);
      root.position.set(...p.pos);
      root.rotation.y = p.rotY || 0;
      group.add(root);
    }).catch((err) => console.error(`[lanc-cockpit] Failed to load ${p.file}:`, err));
  });

  function prep(root, p) {
      root.traverse((obj) => {
        if (!obj.isMesh) return;
        const mat = obj.material;
        // Night cockpit: worn black paint, sheen from the moon, cockpit lamp and flak (ctx.flash).
        mat.roughness = Math.max(mat.roughness ?? 1, 0.45);
        mat.metalness = Math.min(mat.metalness ?? 0, 0.6);
        if (mat.map) mat.map.anisotropy = 4;
        if (p.glow > 0 && mat.map) {
          // Luminous dial paint under the UV lamps: white numerals and needles glow green, black stays black.
          mat.emissive = new THREE.Color(0x98ffaa);
          mat.emissiveMap = mat.map;
          mat.emissiveIntensity = p.glow;
        }
        obj.material = attachFlashShader(mat, ctx, 'lanc_cockpit_prop');
        obj.castShadow = false;
        obj.receiveShadow = true;
      });
  }
}

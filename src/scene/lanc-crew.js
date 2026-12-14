// Seven animated Lancaster crew stand-ins: pilot, flight engineer, bomb aimer (prone in nose),
// navigator, wireless operator, mid-upper gunner, rear gunner.
// Uses Whiskey 7's skinned Meshy men, idle clips, and crew-layer.js (breathing, sway, flinch).
// Both out-of-sight gunners still animate every frame so their CPU/skinning cost is measured.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';
import { loadMeshyRig, meshyVariant } from './meshy-man.js';
import { createCrewLayer } from './crew-layer.js';
import { bakeStationClip } from './crew-pose.js';
import { workFrame, restoreWork } from './crew-work.js';

// Station poses (plane coords, metres; see crew-pose.js). Men without one keep a seated Whiskey 7 idle.
const POSES = {
  // hands: at = rest point, act = what the hand does (crew-work.js), tip = finger direction, spots = places it moves between.
  'Pilot': { lean: { spine_02: [0.06, 0, 0] }, look: [-0.40, 1.30, -7], drift: { look: [0.25, 0.08, 0] }, period: 14,
    hands: { l: { at: [-0.60, 0.80, -2.92], act: 'yoke' }, r: { at: [-0.28, 0.80, -2.92], act: 'yoke' } },
    events: [{ hand: 'r', to: [-0.02, 0.92, -2.86], tip: [0, -0.3, -1], dur: 3.2, gap: [10, 18], look: true }] },  // throttles
  'Engineer': { lean: { spine_02: [0.08, 0, 0] }, look: [0.83, 0.92, -2.55], drift: { look: [0, 0.05, 0.12] }, period: 16,
    hands: { r: { at: [0.74, 0.95, -2.45], tip: [1, 0, 0], spots: [[0.74, 0.95, -2.45], [0.74, 0.86, -2.60], [0.72, 1.02, -2.35], [0.73, 0.90, -2.30]] } } },
  'Navigator': { lean: { spine_01: [-0.08, 0, 0], spine_03: [0.06, 0, 0] }, look: [-0.72, 0.74, -0.58], drift: { look: [0, 0, -0.06] }, period: 11,
    hands: { r: { at: [-0.72, 0.77, -0.66], act: 'write', tip: [-1, -0.2, -0.3] }, l: { at: [-0.70, 0.77, -0.42], act: 'hold', tip: [-1, -0.25, 0.2] } },
    events: [{ hand: 'r', to: [-0.64, 1.18, -0.34], tip: [-1, 0.3, 0], dur: 3.5, gap: [12, 20], look: true }] },          // Gee box
  'Wireless Op': { lean: { spine_01: [-0.06, 0, 0], spine_02: [0.03, 0, 0] }, look: [-0.76, 1.02, 0.62], drift: { look: [0, 0.04, 0.05] }, period: 13,
    hands: { r: { at: [-0.62, 0.79, 0.52], act: 'key', tip: [-1, -0.3, 0] }, l: { at: [-0.66, 1.0, 0.80], act: 'tune', tip: [-1, 0, 0] } },
    events: [{ hand: 'l', to: 'ear', off: [0, 0.02, 0.10], dur: 3, gap: [9, 16] }] },                                         // presses his earphone
};

const DRACO_CDN = 'https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/libs/draco/gltf/';
const CLIPS_JSON = 'assets/men/anims/clips.json';
const NEAR_COUNT = 3;
const SHADOW_LAYER = 1;
const NOLAYER = new URLSearchParams(location.search).has('nolayer');

// Crew positions in aircraft local coordinates (-Z forward, +X starboard, +Y up).
// Whiskey 7's Meshy rig faces +Z in local bind pose, so yaw = PI faces forward (-Z).
const CREW = [
  { role: 'Pilot',       body: 1, pos: [-0.44, 0.30, -2.56], yaw: Math.PI,          pitch: 0,    side: -1, idle: 'idle_stoic' },
  { role: 'Engineer',    body: 1, pos: [0.46,  0.28, -2.35], yaw: Math.PI + 0.18,   pitch: 0,    side: 1,  idle: 'idle_nervous' },
  { role: 'Bomb Aimer',  body: 1, pos: [-0.16, -0.06, -4.35], yaw: Math.PI,         pitch: 1.50, side: -1, idle: 'idle_window' },
  { role: 'Navigator',   body: 2, pos: [-0.30, 0.24, -0.58], yaw: -Math.PI / 2,     pitch: 0,    side: -1, idle: 'idle_fidget' },
  { role: 'Wireless Op', body: 2, pos: [-0.30, 0.24,  0.65], yaw: -Math.PI / 2,     pitch: 0,    side: -1, idle: 'idle_stoic' },
  { role: 'Mid-Upper',   body: 1, pos: [0.0,   1.10,  4.20], yaw: 0,                pitch: 0,    side: 1,  idle: 'idle_nervous' },
  { role: 'Rear Gunner', body: 1, pos: [0.0,   0.48, 10.18], yaw: 0,                pitch: 0,    side: -1, idle: 'idle_stoic' },
];

function seeded(seed) {
  return () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
}

async function loadClips() {
  const res = await fetch(CLIPS_JSON, { cache: 'no-store' });
  const manifest = await res.json();
  const list = Array.isArray(manifest) ? manifest : manifest.clips || [];
  const files = [...new Set(list.map((e) => e.file).filter(Boolean))];
  const clipMap = new Map();
  const draco = new DRACOLoader();
  draco.setDecoderPath(DRACO_CDN);
  const loader = new GLTFLoader();
  loader.setDRACOLoader(draco);
  try {
    for (const file of files) {
      const gltf = await loader.loadAsync(file.startsWith('assets/') ? file : `assets/men/anims/${file}`);
      for (const c of gltf.animations || []) clipMap.set(c.name, c);
    }
  } finally {
    draco.dispose();
  }
  return list.filter((m) => clipMap.has(m.name)).map((m) => ({ name: m.name, clip: clipMap.get(m.name) }));
}

function pickIdle(entries, name, rand) {
  const exact = entries.find((e) => e.name === name);
  if (exact) return exact.clip;
  const idles = entries.filter((e) => e.name.startsWith('idle_') && !/^idle_(hooked|stand)/.test(e.name));
  return (idles[Math.floor(rand() * idles.length)] || entries[0]).clip;
}

const _frustum = new THREE.Frustum();
const _pv = new THREE.Matrix4();
const _sphere = new THREE.Sphere(new THREE.Vector3(), 1.2);

export function create(ctx) {
  const group = new THREE.Group();
  group.name = 'crewGroup';
  ctx.plane.add(group);

  const layer = createCrewLayer(ctx);
  const men = [];
  let ready = false;
  let bumpTimer = 4.5, lifeT = 0;

  ctx.crew = Object.freeze({ group, men });

  let lodView = null;
  const OCC_LAYER = 3;   // glow.js OCCLUDER_LAYER
  function updateLod() {
    const camPos = ctx.camera.position;
    const order = men.map((m, i) => ({ i, d: m.holder.position.distanceToSquared(camPos) }))
      .sort((a, b) => a.d - b.d);
    for (let rank = 0; rank < order.length; rank++) {
      const m = men[order[rank].i];
      const isNear = rank < NEAR_COUNT;
      m.isNear = isNear;
      if (m.nearMesh && m.farMesh) {
        m.nearMesh.visible = isNear;
        m.farMesh.visible = true;
        m.farMesh.castShadow = isNear;
        const occ = m.farMesh.layers.isEnabled(OCC_LAYER);
        m.farMesh.layers.set(isNear ? SHADOW_LAYER : 0);
        if (occ) m.farMesh.layers.enable(OCC_LAYER);   // keep the glow-occluder tag (glow.js)
      }
    }
  }

  (async () => {
    const [r1, r2, entries] = await Promise.all([
      loadMeshyRig(1),
      loadMeshyRig(2),
      loadClips(),
    ]);
    const rigs = { 1: r1, 2: r2 };
    const rand = seeded(1943);

    for (const spec of CREW) {
      // In the nose view the camera IS the bomb aimer (looking through the Mk XIV sight).
      const rig = rigs[spec.body];
      const cloned = cloneSkinned(rig.scene);
      let nearMesh = null, farMesh = null;
      const mat = meshyVariant(rig.baseMaterial, spec.role, ctx);

      cloned.traverse((obj) => {
        if (!obj.isSkinnedMesh) return;
        obj.material = mat;
        obj.frustumCulled = false;
        obj.receiveShadow = true;
        if (obj.name === 'man_near') nearMesh = obj;
        else if (obj.name === 'man_far') farMesh = obj;
      });
      if (nearMesh && farMesh) {
        nearMesh.castShadow = false;
        nearMesh.layers.set(0);
        farMesh.castShadow = true;
        farMesh.layers.set(0);
      }

      const holder = new THREE.Group();
      holder.name = `crew_${spec.role.replace(/\s+/g, '_')}`;
      holder.position.set(...spec.pos);
      holder.rotation.set(spec.pitch, spec.yaw, 0, 'YXZ');
      holder.add(cloned);
      group.add(holder);

      const pose = POSES[spec.role];
      const clip = pose
        ? bakeStationClip(cloned, holder, ctx.plane, pickIdle(entries, 'idle_nervous', rand), pose, `station_${spec.role}`)
        : pickIdle(entries, spec.idle, rand);
      const mixer = new THREE.AnimationMixer(cloned);
      const action = mixer.clipAction(clip);
      action.setLoop(THREE.LoopRepeat, Infinity);
      action.timeScale = 0.74 + rand() * 0.22;
      action.play();
      action.time = rand() * clip.duration;
      mixer.update(0);

      const man = {
        seat: spec.role,
        pose,
        idle: spec.idle,
        side: spec.side,
        holder,
        root: cloned,
        nearMesh,
        farMesh,
        mixer,
        action,
        isNear: false,
      };
      layer.initMan(man, rand);
      if (!pose) layer.applyMan(man);
      man.root.updateMatrixWorld(true);
      men.push(man);
    }

    updateLod();
    ready = true;
  })();

  return {
    update(dt) {
      if (!ready || !men.length) return;
      // The nearest men get the detailed mesh and cast shadows: re-pick at every cut (review 14 Dec: picked once
      // at load from the cockpit, so the wireless operator stayed low-detail right by the lens in the cabin).
      if (ctx.view !== lodView) { lodView = ctx.view; updateLod(); }
      // Gentle periodic flak bump so flinch + camera shudder exercise in NEON-001.
      if (!ctx.flashControlled && ctx.motion) {
        bumpTimer -= dt;
        if (bumpTimer <= 0) {
          bumpTimer = 5.5 + Math.random() * 4.5;
          ctx.motion.bump(0.65, { near: 0.45 });
        }
      }
      layer.stepTimers(men, dt);
      lifeT += dt;
      // Only draw and animate men the camera can see (we only ever see one crew position at a time).
      // A hidden man banks his time and catches up in one step when he comes back into view.
      ctx.camera.updateMatrixWorld();
      _pv.multiplyMatrices(ctx.camera.projectionMatrix, ctx.camera.matrixWorldInverse);
      _frustum.setFromProjectionMatrix(_pv);
      for (let i = 0; i < men.length; i++) {
        const m = men[i];
        m.holder.getWorldPosition(_sphere.center);
        _sphere.center.y += 0.6;
        // In the nose view the camera IS the bomb aimer (looking through the Mk XIV sight): never draw him there.
        // Same for the rear gunner in the rear view (14 Dec: drawn around the camera, his body blacked out the
        // searchlights and fires in the glow pass, which draws both sides of every face).
        const own = (m.seat === 'Bomb Aimer' && ctx.view === 'nose') || (m.seat === 'Rear Gunner' && ctx.view === 'rear');
        const seen = !own && _frustum.intersectsSphere(_sphere);
        m.holder.visible = seen;
        m.banked = (m.banked || 0) + dt;
        if (!seen) continue;
        if (m.pose) restoreWork(m);
        m.mixer.update(m.banked);
        m.banked = 0;
        if (m.pose) { if (!NOLAYER) workFrame(m, ctx.plane, lifeT); }
        else if (!NOLAYER) layer.applyMan(m);
        m.root.updateMatrixWorld(true);
      }
    },
  };
}

// Real Frazer-Nash FN20 rear turret + aft fuselage + twin oval Lancaster fins & rudders
// loaded from assets/models/rear-turret.glb (built & baked by tools/blender/rear_turret.py).
// Turret_Opaque, Turret_Perspex, and the four Browning .303 guns turn around the turret ring
// centre (ctx.rearTurret = { pivot, setYaw(rad) }); Tail_Opaque stays fixed to the fuselage.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { cutBoxes } from './lanc-cockpit-props.js';
import { attachFlashShader } from './flash.js';
import { nightFill } from './night.js';

const DRACO_CDN = 'https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/libs/draco/gltf/';
const TURRET_GLB = 'assets/models/rear-turret.glb';
const FROST_TEX = 'assets/models/rear-turret-frost.png';
const RING = [0, 0.45, 10.68]; // turret base-ring centre (matches TURRET_ORIGIN in rear_turret.py)
const MAX_YAW = 1.55;

function hookFlash(mat, mats, ctx, tag) {
  if (ctx) return attachFlashShader(mat, ctx, tag);
  if (mats?.fuselage?.onBeforeCompile) {
    mat.onBeforeCompile = mats.fuselage.onBeforeCompile;
    mat.customProgramCacheKey = () => tag;
  }
  return mat;
}

// Claude (14 Dec): the owner's Meshy Browning .303 replaces Neon's four baked guns (cut at load).
// Meshy gun lies along X, muzzle at -X, feed chute on +Z; 1.9 m long in the file -> 0.55 scale = 1.05 m.
const GUN_GLB = 'assets/models/meshy-browning.glb';
const GUNS = [[0.215, 0.965], [0.295, 0.940]]; // [x, y] per side (inboard, outboard); breech z 10.88
// Local to Turret_Opaque (whose origin is at RING).
const GUN_CUTS = [-1, 1].map((s) => ({
  min: [s > 0 ? 0.165 : -0.345, 0.86 - RING[1], 10.83 - RING[2]],
  max: [s > 0 ? 0.345 : -0.165, 1.03 - RING[1], 11.92 - RING[2]],
}));

function addGuns(pivot, loader, ctx) {
  return loader.loadAsync(GUN_GLB).then((gltf) => {
    const src = gltf.scene;
    src.traverse((o) => {
      if (!o.isMesh) return;
      const m = o.material;
      m.roughness = Math.max(m.roughness, 0.45);
      m.metalness = Math.min(m.metalness, 0.6);
      m.emissive = new THREE.Color(0xffffff);
      m.emissiveMap = m.map;
      m.color.setScalar(0.55);
      m.emissiveIntensity = 0.05; // dark silhouette with a little steel, like the turret bake
      if (ctx) attachFlashShader(m, ctx, 'lanc_rear_gun');
      o.castShadow = false;
    });
    for (const side of [-1, 1]) for (const [x, y] of GUNS) {
      const pitch = new THREE.Group();
      pitch.position.set(side * x - RING[0], y - RING[1], 10.845 + 0.523 - RING[2]);
      pitch.rotation.x = 0.06;
      const gun = src.clone();
      gun.scale.set(0.55, 0.55, 0.55 * side); // chute outboard on both sides (mirror for port)
      gun.rotation.y = Math.PI / 2;
      pitch.add(gun);
      pivot.add(pitch);
    }
  }).catch((err) => console.error('[lanc-rear] Browning:', err));
}

function createRearPerspexMaterial(mats, ctx) {
  const texLoader = new THREE.TextureLoader();
  const frostTex = texLoader.load(FROST_TEX);
  frostTex.wrapS = frostTex.wrapT = THREE.ClampToEdgeWrapping;
  frostTex.anisotropy = 4;

  // Single see-through material with strictly edge-only frost (pane centers = 0.0 in frostTex),
  // no refraction, catches fire/flak glow along frosted rims via ctx.flash.
  const mat = new THREE.MeshLambertMaterial({
    color: 0xdce9fa,
    emissive: 0x3b4d62,
    emissiveMap: frostTex,
    emissiveIntensity: 0.12,   // Claude: 0.36 made the frost rims a glowing orange halo after the film bloom
    alphaMap: frostTex,
    transparent: true,
    opacity: 0.55,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  return hookFlash(mat, mats, ctx, 'lanc_rear_perspex');
}

export function buildRearSection(mats, ctx = null) {
  const group = new THREE.Group();
  group.name = 'lancRear';

  const pivot = new THREE.Group();
  pivot.name = 'rearTurretPivot';
  pivot.position.set(RING[0], RING[1], RING[2]);
  group.add(pivot);

  const setYaw = (rad) => {
    const v = Number.isFinite(rad) ? rad : 0;
    pivot.rotation.y = Math.max(-MAX_YAW, Math.min(MAX_YAW, v));
  };
  if (ctx) ctx.rearTurret = { pivot, setYaw };

  const qTurret = parseFloat(new URLSearchParams(location.search).get('turret'));
  if (Number.isFinite(qTurret)) setYaw(qTurret);

  const perspexMat = createRearPerspexMaterial(mats, ctx);

  const draco = new DRACOLoader();
  draco.setDecoderPath(DRACO_CDN);
  const loader = new GLTFLoader();
  loader.setDRACOLoader(draco);

  loader.loadAsync(TURRET_GLB)
    .then((gltf) => {
      const root = gltf.scene;
      root.name = 'rearTurretGlbRoot';

      let bakedMat = null;
      const toPivot = [];

      root.traverse((obj) => {
        if (!obj.isMesh) return;
        const name = obj.name || '';
        const srcMat = obj.material;

        if (name.includes('Perspex')) {
          obj.material = perspexMat;
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 2;
        } else {
          if (!bakedMat) {
            const bakedMap = srcMat?.map || null;
            if (bakedMap) {
              bakedMap.colorSpace = THREE.SRGBColorSpace;
              bakedMap.anisotropy = 4;
            }
            // Single shared MeshLambertMaterial for Turret_Opaque + Tail_Opaque.
            bakedMat = new THREE.MeshLambertMaterial({
              color: 0xffffff,
              map: bakedMap,
              emissive: 0xffffff,
              emissiveMap: bakedMap,
              emissiveIntensity: 0.78 * (ctx?.night?.fill ?? 1),
              side: THREE.DoubleSide,
            });
            if (ctx) nightFill(ctx, bakedMat, 0.78);
            hookFlash(bakedMat, mats, ctx, 'lanc_rear_baked');
          }
          obj.material = bakedMat;
          obj.castShadow = false;
          obj.receiveShadow = true;
          if (name.startsWith('Turret_')) cutBoxes(obj, GUN_CUTS);
        }
        if (srcMat && srcMat !== obj.material && srcMat.dispose) srcMat.dispose();
        if (name.startsWith('Turret_')) toPivot.push(obj);
      });

      for (const obj of toPivot) {
        obj.position.set(0, 0, 0);
        pivot.add(obj);
      }

      group.add(root);
      return addGuns(pivot, loader, ctx);
    })
    .catch((err) => console.error('[lanc-rear] Failed to load rear-turret.glb:', err))
    .finally(() => draco.dispose());

  return group;
}

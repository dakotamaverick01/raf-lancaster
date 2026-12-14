// Real Frazer-Nash FN20 rear turret + aft fuselage + twin oval Lancaster fins & rudders
// loaded from assets/models/rear-turret.glb (built & baked by tools/blender/rear_turret.py).
// Uses 1 baked-AO MeshLambertMaterial + 1 see-through edge-frosted perspex material (no refraction),
// both hooked into ctx.flash (2 draw calls total, <= 12k tris, no new lights).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { cutBoxes } from './lanc-cockpit-props.js';
import { attachFlashShader } from './flash.js';
import { nightFill } from './night.js';

const DRACO_CDN = 'https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/libs/draco/gltf/';
const TURRET_GLB = 'assets/models/rear-turret.glb';
const FROST_TEX = 'assets/models/rear-turret-frost.png';

function hookFlash(mat, mats, ctx, tag) {
  if (ctx) return attachFlashShader(mat, ctx, tag);
  // lanc-inside.js currently calls buildRearSection(mats) without ctx; reuse the live flash
  // onBeforeCompile closure already attached to mats.fuselage so ctx.flash works immediately.
  if (mats?.fuselage?.onBeforeCompile) {
    mat.onBeforeCompile = mats.fuselage.onBeforeCompile;
    mat.customProgramCacheKey = () => tag;
  }
  return mat;
}

// Claude: the saw-tooth ice strip round the clear-vision cut-out read as crude. Drop its triangles at load
// (they are the only perspex faces mapped to the frost border v 0.934..0.9985 inside the cut-out box).
function dropIceRim(geo) {
  const idx = geo.index, uv = geo.attributes.uv, pos = geo.attributes.position;
  if (!idx || !uv) return;
  const keep = [];
  for (let t = 0; t < idx.count; t += 3) {
    let rim = true;
    for (let k = 0; k < 3; k++) {
      const i = idx.getX(t + k), v = uv.getY(i), x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
      if (!(v > 0.934 && v < 0.9985 && Math.abs(x) < 0.16 && y > 0.93 && y < 1.37 && z > 11.0 && z < 11.2)) { rim = false; break; }
    }
    if (!rim) keep.push(idx.getX(t), idx.getX(t + 1), idx.getX(t + 2));
  }
  geo.setIndex(keep);
}

// Claude (14 Dec): the owner's Meshy Browning .303 replaces Neon's four baked guns (cut at load).
// Meshy gun lies along X, muzzle at -X, feed chute on +Z; 1.9 m long in the file -> 0.55 scale = 1.05 m.
const GUN_GLB = 'assets/models/meshy-browning.glb';
const GUNS = [[0.215, 0.965], [0.295, 0.940]]; // [x, y] per side (inboard, outboard); breech z 10.88
const GUN_CUTS = [-1, 1].map((s) => ({
  min: [s > 0 ? 0.165 : -0.345, 0.86, 10.83], max: [s > 0 ? 0.345 : -0.165, 1.03, 11.92] }));

function addGuns(group, loader, ctx) {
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
      pitch.position.set(side * x, y, 10.845 + 0.523);
      pitch.rotation.x = 0.06;
      const gun = src.clone();
      gun.scale.set(0.55, 0.55, 0.55 * side); // chute outboard on both sides (mirror for port)
      gun.rotation.y = Math.PI / 2;
      pitch.add(gun);
      group.add(pitch);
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

  const perspexMat = createRearPerspexMaterial(mats, ctx);

  const draco = new DRACOLoader();
  draco.setDecoderPath(DRACO_CDN);
  const loader = new GLTFLoader();
  loader.setDRACOLoader(draco);

  loader.loadAsync(TURRET_GLB)
    .then((gltf) => {
      const root = gltf.scene;
      root.name = 'rearTurretGlbRoot';

      root.traverse((obj) => {
        if (!obj.isMesh) return;
        const name = obj.name || '';
        const srcMat = obj.material;

        if (name.includes('Perspex')) {
          dropIceRim(obj.geometry);
          obj.material = perspexMat;
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 2;
        } else {
          const bakedMap = srcMat?.map || null;
          if (bakedMap) {
            bakedMap.colorSpace = THREE.SRGBColorSpace;
            bakedMap.anisotropy = 4;
          }
          // Lightweight MeshLambertMaterial with baked AO + soft fill + live ctx.flash.
          const mat = new THREE.MeshLambertMaterial({
            color: 0xffffff,
            map: bakedMap,
            emissive: 0xffffff,
            emissiveMap: bakedMap,
            emissiveIntensity: 0.78 * (ctx?.night?.fill ?? 1),
            side: THREE.DoubleSide,
          });
          if (ctx) nightFill(ctx, mat, 0.78);
          obj.material = hookFlash(mat, mats, ctx, 'lanc_rear_baked');
          obj.castShadow = false;
          obj.receiveShadow = true;
          cutBoxes(obj, GUN_CUTS);
        }
        if (srcMat && srcMat !== obj.material && srcMat.dispose) srcMat.dispose();
      });

      group.add(root);
      return addGuns(group, loader, ctx);
    })
    .catch((err) => console.error('[lanc-rear] Failed to load rear-turret.glb:', err))
    .finally(() => draco.dispose());

  return group;
}

// Real Avro Lancaster bomb aimer's nose section and Mk XIV sighting head loaded from
// assets/models/nose.glb (built & baked by tools/blender/nose.py).
// Keeps Mk14Head and Mk14Line as separate named meshes so the sighting head can be swapped
// independently. Uses 1 shared baked-AO MeshStandardMaterial (low 0.1 self-glow, roughness 0.5,
// metalness 0.45) + 1 edge-frosted perspex material + 1 additive emissive reticle, all <= 4 draws
// and hooked into ctx.flash (no new lights).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { attachFlashShader } from './flash.js';
import { nightFill } from './night.js';

const DRACO_CDN = 'https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/libs/draco/gltf/';
const NOSE_GLB = 'assets/models/nose.glb';

// Recommended VIEWS.nose for the 50-degree vertical lens (frames blister ring, Mk XIV sight,
// optically flat aiming panel, prone cushion, and bomb-release "tit").
export const NOSE_VIEW = { x: 0.10, y: 0.30, z: -4.28, yaw: 0.07, pitch: -0.20, area: 'forward' };

export function create(ctx) {
  const group = new THREE.Group();
  group.name = 'lancNoseModel';
  group.visible = ctx.view !== 'rear';
  ctx.plane.add(group);

  const noseState = { group, root: null, head: null, line: null };
  ctx.nose = noseState;

  const draco = new DRACOLoader();
  draco.setDecoderPath(DRACO_CDN);
  const loader = new GLTFLoader();
  loader.setDRACOLoader(draco);

  loader.loadAsync(NOSE_GLB)
    .then((gltf) => {
      const root = gltf.scene;
      root.name = 'noseGlbRoot';

      let sharedBakedMat = null;

      root.traverse((obj) => {
        if (!obj.isMesh) return;
        const name = obj.name || '';
        const srcMat = obj.material;

        if (name === 'Mk14Line') {
          const lineMap = srcMat?.emissiveMap || srcMat?.map || null;
          if (lineMap) {
            lineMap.colorSpace = THREE.SRGBColorSpace;
            lineMap.anisotropy = 4;
          }
          // Additive emissive amber-green sword reticle so it glows cleanly through post.js bloom
          // without darkening the burning town behind the tilted reflector glass.
          obj.material = new THREE.MeshBasicMaterial({
            color: new THREE.Color(1.4, 1.9, 0.55),
            map: lineMap,
            transparent: true,
            opacity: 0.95,
            blending: THREE.AdditiveBlending,
            depthWrite: false,
            side: THREE.DoubleSide,
          });
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 3;
          noseState.line = obj;
        } else if (name.toLowerCase().includes('glass')) {
          const frostMap = srcMat?.map || null;
          if (frostMap) {
            frostMap.wrapS = frostMap.wrapT = THREE.ClampToEdgeWrapping;
            frostMap.anisotropy = 4;
          }
          // Clear center, crystalline rime frost only around frame rims; subtle emissive so
          // film bloom never turns frost edges into a bright halo, plus live ctx.flash.
          const glassMat = new THREE.MeshLambertMaterial({
            color: 0xdce9fa,
            emissive: 0x3b4d62,
            emissiveMap: frostMap,
            emissiveIntensity: 0.12,
            alphaMap: frostMap,
            transparent: true,
            opacity: 0.62,
            depthWrite: false,
            side: THREE.DoubleSide,
          });
          obj.material = attachFlashShader(glassMat, ctx, 'lanc_nose_perspex');
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 2;
        } else {
          // Baked matt-black nose interior & Mk14Head: low self-glow (0.1), worn-metal sheen
          // (roughness 0.5, metalness 0.45) + ctx.flash so flak and fires catch metal edges.
          if (!sharedBakedMat) {
            const bakedMap = srcMat?.map || null;
            if (bakedMap) {
              bakedMap.colorSpace = THREE.SRGBColorSpace;
              bakedMap.anisotropy = 4;
            }
            const mat = new THREE.MeshStandardMaterial({
              color: 0xffffff,
              map: bakedMap,
              emissive: 0xffffff,
              emissiveMap: bakedMap,
              emissiveIntensity: 0.1 * (ctx.night?.fill ?? 1),
              roughness: 0.5,
              metalness: 0.45,
              side: THREE.DoubleSide,
            });
            nightFill(ctx, mat, 0.1);
            sharedBakedMat = attachFlashShader(mat, ctx, 'lanc_nose_baked');
          }
          obj.material = sharedBakedMat;
          obj.castShadow = false;
          obj.receiveShadow = true;
          if (name === 'Mk14Head') noseState.head = obj;
        }

        if (srcMat && srcMat !== obj.material && srcMat.dispose) srcMat.dispose();
      });

      noseState.root = root;
      group.add(root);
    })
    .catch((err) => console.error('[lanc-nose] Failed to load nose.glb:', err))
    .finally(() => draco.dispose());

  return { update() {} };
}

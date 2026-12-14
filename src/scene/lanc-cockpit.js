// Real Avro Lancaster cockpit loaded from assets/models/cockpit.glb (built & baked by tools/blender/cockpit.py).
// Uses lightweight MeshLambertMaterial with baked AO + matt-black + green dial spill (no live 2K normal/roughness
// maps), emissive green UV instrument dials, shared edge-frosted canopy glass, and ctx.flash for flak/searchlights.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { attachFlashShader } from './flash.js';
import { createCanopyMaterial } from './lanc-glass.js';
import { cutBoxes, loadProps } from './lanc-cockpit-props.js';
import { attachWear } from './lanc-wear.js';
import { nightFill } from './night.js';

const DRACO_CDN = 'https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/libs/draco/gltf/';
const COCKPIT_GLB = 'assets/models/cockpit.glb';

export function create(ctx, sharedCanopyMat = null) {
  const group = new THREE.Group();
  group.name = 'lancCockpitModel';
  group.visible = ctx.view !== 'rear';
  ctx.plane.add(group);

  const canopyMat = sharedCanopyMat || createCanopyMaterial(ctx);

  const draco = new DRACOLoader();
  draco.setDecoderPath(DRACO_CDN);
  const loader = new GLTFLoader();
  loader.setDRACOLoader(draco);

  const props = loadProps(ctx, group, loader);
  const main = loader.loadAsync(COCKPIT_GLB)
    .then((gltf) => {
      const root = gltf.scene;
      root.name = 'cockpitGlbRoot';

      root.traverse((obj) => {
        if (!obj.isMesh) return;
        const name = obj.name || '';
        const srcMat = obj.material;

        if (name.includes('Glass')) {
          obj.material = canopyMat;
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 2;
        } else if (name.includes('Dial')) {
          const dialMap = srcMat?.emissiveMap || srcMat?.map || null;
          if (dialMap) {
            dialMap.colorSpace = THREE.SRGBColorSpace;
            dialMap.anisotropy = 4;
          }
          obj.material = new THREE.MeshLambertMaterial({
            color: 0x060a07,
            emissive: 0x98ffaa,
            emissiveMap: dialMap,
            emissiveIntensity: 1.85,
          });
          obj.castShadow = false;
          obj.receiveShadow = false;
        } else {
          // Baked matt-black cockpit interior with AO and green UV dial spill; unlit-ish + ctx.flash.
          const bakedMap = srcMat?.map || null;
          if (bakedMap) {
            bakedMap.colorSpace = THREE.SRGBColorSpace;
            bakedMap.anisotropy = 4;
          }
          // Lighting pass (Claude, 13 Dec; owner: "flight simulator 98"): the bake no longer lights itself
          // (it was 0.72 self-glow = evenly lit green board). Mostly dark now, worn-metal sheen catches the
          // moon, the cockpit lamp and flak (ctx.flash); each dial glows on its own.
          const mat = new THREE.MeshStandardMaterial({
            color: 0xffffff,
            map: bakedMap,
            emissive: 0xffffff,
            emissiveMap: bakedMap,
            emissiveIntensity: 0.1 * (ctx.night?.fill ?? 1),
            roughness: 0.48,
            metalness: 0.45,
            side: THREE.DoubleSide,
          });
          const fm = ctx.inside?.mats?.fuselage;   // shared PaintedMetal014 set (lanc-inside.js)
          attachWear(mat, fm?.map, fm?.normalMap, { repaint: 0x5d6a4b, fill: 0.4 * (ctx.night?.fill ?? 1) });   // walls RAF interior green (owner's photos)
          nightFill(ctx, mat, 0.1, 0.4);
          obj.material = attachFlashShader(mat, ctx, 'lanc_cockpit_baked');
          obj.castShadow = false;
          obj.receiveShadow = true;
        }
        if (srcMat && srcMat !== obj.material && srcMat.dispose) srcMat.dispose();
      });

      cutBoxes(root); // Meshy panel + yoke replace the baked ones
      group.add(root);
    })
    .catch((err) => console.error('[lanc-cockpit] Failed to load cockpit.glb:', err));
  Promise.allSettled([main, ...props]).then(() => draco.dispose());

  ctx.cockpit = { group };
  return { update() {} };
}

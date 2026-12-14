// Aft fuselage dressing (z = -1.25 .. 2.38) loaded from assets/models/aft-fuselage.glb
// (built & baked by tools/blender/fuselage_aft.py).
// Adds longitudinal stringers, detailed riveted main spar + hydraulic pipes, astrodome, folded-down
// rest bunk with rolled blanket, overhead cable trays/escape hatch/lamps, clustered wall equipment,
// flare chute, Elsan can, and stiffened aft bulkhead door.
// Budget: 2 draws (AftFuselage baked + AftGlass Perspex), <= 30k tris, no new lights.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { attachFlashShader } from './flash.js';
import { attachWear } from './lanc-wear.js';
import { nightFill } from './night.js';

const DRACO_CDN = 'https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/libs/draco/gltf/';
const AFT_GLB = 'assets/models/aft-fuselage.glb';

export function create(ctx) {
  const group = new THREE.Group();
  group.name = 'lancAftModel';
  const parent = ctx.inside?.forwardGroup || ctx.plane;
  parent.add(group);
  if (!ctx.inside?.forwardGroup) group.visible = ctx.view !== 'rear';

  const draco = new DRACOLoader();
  draco.setDecoderPath(DRACO_CDN);
  const loader = new GLTFLoader();
  loader.setDRACOLoader(draco);

  const glassMat = ctx.inside?.mats?.canopy || new THREE.MeshPhysicalMaterial({
    color: 0x8aa8c8,
    roughness: 0.18,
    metalness: 0.05,
    transparent: true,
    opacity: 0.24,
    depthWrite: false,
    side: THREE.DoubleSide,
  });

  loader.loadAsync(AFT_GLB)
    .then((gltf) => {
      const root = gltf.scene;
      root.name = 'aftFuselageGlbRoot';

      root.traverse((obj) => {
        if (!obj.isMesh) return;
        const name = obj.name || '';
        const srcMat = obj.material;

        if (name.includes('Glass')) {
          obj.material = glassMat;
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 2;
        } else {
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
            emissiveIntensity: 0.22 * (ctx.night?.fill ?? 1),
            roughness: 0.72,
            metalness: 0.26,
            side: THREE.DoubleSide,
          });
          const fm = ctx.inside?.mats?.fuselage;
          attachWear(mat, fm?.map, fm?.normalMap, { chip: 0.22, bump: 0.45, fill: 0.28 * (ctx.night?.fill ?? 1) });
          nightFill(ctx, mat, 0.22, 0.28);
          obj.material = attachFlashShader(mat, ctx, 'lanc_aft_baked');
          obj.castShadow = false;
          obj.receiveShadow = true;
        }
        if (srcMat && srcMat !== obj.material && srcMat.dispose) srcMat.dispose();
      });

      group.add(root);
    })
    .catch((err) => console.error('[lanc-aft] Failed to load aft-fuselage.glb:', err))
    .finally(() => draco.dispose());

  ctx.aft = { group };
  return { update() {} };
}

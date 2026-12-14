// Stand-in skinned Meshy men carried over from Whiskey 7 (w7_rig skeleton, 2K atlas).
// Each crewman gets a skin/grime/stubble variant and shares the ctx.flash shader term.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { attachFlashShader } from './flash.js';

const DRACO_CDN = 'https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/libs/draco/gltf/';
const TINT = new THREE.Color(0.76, 0.74, 0.70);
const SKINS = [
  [1.04, 1.00, 0.98],
  [1.06, 0.92, 0.88],
  [0.94, 0.92, 0.80],
  [0.84, 0.74, 0.64],
  [0.74, 0.64, 0.55],
];

// New RAF aircrew (stage 3): 1 = Irvin jacket + mask (pilot, engineer, aimer, gunners), 2 = battledress + Mae West.
const CREW_FILES = new URLSearchParams(location.search).has('oldcrew') ? {} : { 1: 'assets/men/crew/crew1.gltf', 2: 'assets/men/crew/crew2.gltf', 3: 'assets/men/crew/crew1.gltf' };
const cached = new Map();
const variants = new Map();

function hash(str) {
  let h = 2166136261;
  for (const c of str) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return (h >>> 0) / 4294967296;
}

const GLSL_NOISE = `
varying vec3 vBody;
uniform vec3 uSkin; uniform float uGrime, uStubble, uSeed;
float w7h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float w7n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(w7h(i), w7h(i + vec2(1, 0)), f.x), mix(w7h(i + vec2(0, 1)), w7h(i + vec2(1, 1)), f.x), f.y); }`;

const GLSL_PAINT = `
#include <map_fragment>
{
#ifdef USE_ROUGHNESSMAP
  float sk = texture2D(roughnessMap, vRoughnessMapUv).b;
#else
  float sk = 0.0;
#endif
  float skin = smoothstep(0.3, 0.45, sk), face = smoothstep(0.8, 0.95, sk) * step(1.0, vBody.y);
  vec3 col = diffuseColor.rgb * mix(vec3(1.0), uSkin, skin);
  float g = w7n(vBody.xy * 38. + uSeed * 7.) * .6 + w7n(vBody.xy * 9. + uSeed * 3.) * .4;
  col *= 1. - skin * uGrime * smoothstep(.35, .85, g) * .55;
  float jaw = smoothstep(1.14, 1.11, vBody.y) * smoothstep(1.05, 1.075, vBody.y);
  col = mix(col, col * vec3(.5, .47, .45), face * jaw * uStubble * (.55 + .45 * w7n(vBody.xy * 170.)));
  diffuseColor.rgb = col;
}`;

function makeVariant(base, key, ctx) {
  const r = hash(key), r2 = hash(key + 'b'), r3 = hash(key + 'c');
  const u = {
    uSkin: { value: new THREE.Vector3(...SKINS[Math.floor(r * SKINS.length) % SKINS.length]) },
    uGrime: { value: 0.15 + r2 * 0.45 },
    uStubble: { value: r3 > 0.35 ? 0.35 + r3 * 0.55 : 0 },
    uSeed: { value: r * 10 },
  };
  const m = base.clone();
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vBody;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvBody = position;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>' + GLSL_NOISE)
      .replace('#include <map_fragment>', GLSL_PAINT);
  };
  m.customProgramCacheKey = () => 'lancmeshyface';
  attachFlashShader(m, ctx, 'lancflash');
  return m;
}

export function meshyVariant(base, key, ctx) {
  if (!variants.has(key)) variants.set(key, makeVariant(base, key, ctx));
  return variants.get(key);
}

export async function loadMeshyRig(bodyId = 1) {
  const key = String(bodyId);
  if (!cached.has(key)) {
    const draco = new DRACOLoader();
    draco.setDecoderPath(DRACO_CDN);
    const loader = new GLTFLoader();
    loader.setDRACOLoader(draco);
    cached.set(key, loader.loadAsync((CREW_FILES[key] || `assets/men/meshy/man${key}.gltf`)).finally(() => draco.dispose()));
  }
  const gltf = await cached.get(key);
  let nearMesh = null, farMesh = null, base = null;
  gltf.scene.traverse((obj) => {
    if (!obj.isSkinnedMesh) return;
    const m = obj.material;
    if (!m.userData.lancReady) {
      m.color.copy(TINT);
      m.metalness = 0;
      m.metalnessMap = null;
      m.roughness = 1;
      m.side = THREE.FrontSide;
      m.userData.lancReady = true;
    }
    base = m;
    obj.frustumCulled = false;
    obj.castShadow = true;
    obj.receiveShadow = true;
    if (obj.name === 'man_near') nearMesh = obj;
    else if (obj.name === 'man_far') farMesh = obj;
  });
  return { scene: gltf.scene, nearMesh, farMesh, baseMaterial: base };
}

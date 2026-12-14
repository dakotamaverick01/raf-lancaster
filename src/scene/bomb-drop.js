// Bombs away (NEON-013 / NEON-013c): drops the 4,000 lb "cookie" followed by 10 tumbling
// 250 lb SBC incendiary containers from assets/models/bombs.glb.
// Dark green, near-black silhouettes with a thin orange firelight rim on their undersides
// and a crisp white glint on cold searchlight flashes (ctx.flash).
// Budget: <= 2 draw calls while falling (1 Cookie Mesh + 1 InstancedMesh of 10 SBCs),
// 0 draw calls and 0 work when idle or outside the nose view; 1,206 tris; 0 lights.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { attachFlashShader } from './flash.js';

const DRACO_CDN = 'https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/libs/draco/gltf/';
const BOMBS_GLB = 'assets/models/bombs.glb';

const SBC_COUNT = 10;
const SBC_INTERVAL = 0.12;   // seconds between consecutive SBC releases
const MAX_DURATION = 8.0;    // hide & stop updating after 8 s
const MAX_DROP_Y = -600.0;   // hide & stop updating once below 600 m under us
const DROPTEST_PERIOD = 8.0; // ?droptest repeats release() every 8 s

// Deterministic PRNG so tumble/scatter feels organic and repeatable.
function seeded(seed) {
  let s = seed | 0;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

// Inject a thin fiery-orange underside rim + brief white searchlight glint while keeping
// the upper/main body a dark green, near-black silhouette against the burning ground.
// Chained with attachFlashShader(mat, ctx) so it runs strictly off ctx.flash (no live lights).
function buildBombMaterial(bakedMap, ctx) {
  if (bakedMap) {
    bakedMap.colorSpace = THREE.SRGBColorSpace;
    bakedMap.anisotropy = 4;
  }
  const mat = new THREE.MeshStandardMaterial({
    color: 0x384234,         // deep dull dark green silhouette base
    map: bakedMap || null,
    emissive: 0x000000,      // no self-glow
    emissiveIntensity: 0.0,
    roughness: 0.48,
    metalness: 0.28,
    fog: false,              // stay crisp silhouettes against the fires down to 600 m
  });

  mat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vBombWorldN;')
      .replace(
        '#include <beginnormal_vertex>',
        `#include <beginnormal_vertex>
        vec3 bLocalN = objectNormal;
        #ifdef USE_INSTANCING
          bLocalN = mat3(instanceMatrix) * bLocalN;
        #endif
        vBombWorldN = normalize(mat3(modelMatrix) * bLocalN);`
      );
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vBombWorldN;')
      .replace(
        '#include <opaque_fragment>',
        `{
          vec3 bN = normalize(vBombWorldN);
          // Thin orange firelight rim strictly on the underside facing the burning town.
          float underRim = pow(max(-bN.y, 0.0), 2.5);
          vec3 fireRim = uFlashWarm * (0.72 + uFlashWarmStr * 1.15) * underRim;
          // Brief white searchlight glint on grazing flanks during cold flashes.
          float slDot = pow(max(dot(bN, normalize(uFlashDir)), 0.0), 5.0);
          vec3 slGlint = uFlashCold * uFlashColdStr * slDot * 1.25;
          // Keep the silhouette dark; add only the thin rim + brief glint.
          outgoingLight = outgoingLight * 0.22 + fireRim * (0.40 + diffuseColor.rgb * 1.4) + slGlint;
        }
        #include <opaque_fragment>`
      );
  };
  mat.customProgramCacheKey = () => 'bomb_drop_rim';
  return attachFlashShader(mat, ctx, 'bomb_drop_flash');
}

export function create(ctx) {
  const q = new URLSearchParams(location.search);
  const dropTest = q.has('droptest');

  const group = new THREE.Group();
  group.name = 'bombDropGroup';
  group.visible = false;
  ctx.plane.add(group);

  let cookieMesh = null;
  let sbcMesh = null;
  let ready = false;
  let pendingRelease = false;

  // Drop simulation state (plane-local coordinates: +X starboard, +Y up, -Z forward).
  let active = false;
  let elapsed = 0;
  let testTimer = 0.6; // first ?droptest release shortly after start
  let dropCount = 0;

  const dummy = new THREE.Object3D();
  const sbcParams = Array.from({ length: SBC_COUNT }, () => ({
    delay: 0,
    xOff: 0,
    yOff: 0,
    zOff: 0,
    vx: 0,
    vy: 0,
    vz: 0,
    rx0: 0,
    ry0: 0,
    rz0: 0,
    wx: 0,
    wy: 0,
    wz: 0,
  }));

  const cookieState = {
    x0: 0, y0: 0, z0: 0,
    vx: 0, vy: 0, vz: 0,
    rx0: 0, ry0: 0, rz0: 0,
    wx: 0, wy: 0, wz: 0,
  };

  function setupDrop(seedOffset) {
    const rand = seeded(19440813 + seedOffset * 97);

    // Cookie launches beneath the nose blister (clear of the Mk XIV sight and nose floor shelf,
    // threading through the lower-right glass over the burning town & searchlights).
    cookieState.x0 = 2.9;
    cookieState.y0 = -2.2;
    cookieState.z0 = -12.5;
    cookieState.vx = 1.2;
    cookieState.vy = -1.2;
    cookieState.vz = -6.0;
    cookieState.rx0 = -0.68;
    cookieState.ry0 = -0.45;
    cookieState.rz0 = 0.22;
    cookieState.wx = -0.16;
    cookieState.wy = 0.08;
    cookieState.wz = 0.28;

    for (let i = 0; i < SBC_COUNT; i++) {
      const p = sbcParams[i];
      p.delay = (i + 1) * SBC_INTERVAL;
      p.xOff = 2.6 + (rand() - 0.5) * 0.80;
      p.yOff = -1.9 + (rand() - 0.5) * 0.40;
      p.zOff = -12.0 + (rand() - 0.5) * 0.80;
      p.vx = 1.1 + (rand() - 0.5) * 0.75;
      p.vy = -1.1 + (rand() - 0.5) * 0.50;
      p.vz = -5.8 + (rand() - 0.5) * 0.90;
      p.rx0 = -0.62 + (rand() - 0.5) * 0.6;
      p.ry0 = -0.42 + (rand() - 0.5) * 0.8;
      p.rz0 = (rand() - 0.5) * 1.6;
      p.wx = (rand() - 0.5) * 2.4;
      p.wy = (rand() - 0.5) * 1.8;
      p.wz = (rand() - 0.5) * 3.0;
    }
  }

  function release() {
    if (!ready) {
      pendingRelease = true;
      return;
    }
    dropCount++;
    setupDrop(dropCount);
    elapsed = 0;
    active = true;
    group.visible = ctx.view === 'nose';
    // Hide all SBC instances until their staggered release delay arrives.
    dummy.position.set(0, -9999, 0);
    dummy.scale.set(0, 0, 0);
    dummy.updateMatrix();
    for (let i = 0; i < SBC_COUNT; i++) sbcMesh.setMatrixAt(i, dummy.matrix);
    sbcMesh.instanceMatrix.needsUpdate = true;
  }

  ctx.drop = { release };

  // Load assets/models/bombs.glb (Cookie + SBC sharing 1 baked 512x512 texture).
  const draco = new DRACOLoader();
  draco.setDecoderPath(DRACO_CDN);
  const loader = new GLTFLoader();
  loader.setDRACOLoader(draco);

  loader.loadAsync(BOMBS_GLB)
    .then((gltf) => {
      let cookieGeo = null;
      let sbcGeo = null;
      let bakedMap = null;

      gltf.scene.traverse((obj) => {
        if (!obj.isMesh) return;
        const name = (obj.name || '').toLowerCase();
        if (!bakedMap && obj.material?.map) bakedMap = obj.material.map;
        if (name.includes('cookie')) cookieGeo = obj.geometry;
        else if (name.includes('sbc')) sbcGeo = obj.geometry;
      });

      if (!cookieGeo || !sbcGeo) {
        console.warn('[bomb-drop] Missing Cookie or SBC mesh in bombs.glb');
        return;
      }

      const mat = buildBombMaterial(bakedMap, ctx);

      cookieMesh = new THREE.Mesh(cookieGeo, mat);
      cookieMesh.name = 'bombCookie';
      cookieMesh.castShadow = false;
      cookieMesh.receiveShadow = false;
      cookieMesh.frustumCulled = false;

      sbcMesh = new THREE.InstancedMesh(sbcGeo, mat, SBC_COUNT);
      sbcMesh.name = 'bombSBCs';
      sbcMesh.castShadow = false;
      sbcMesh.receiveShadow = false;
      sbcMesh.frustumCulled = false;
      sbcMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);

      group.add(cookieMesh, sbcMesh);
      ready = true;
      if (pendingRelease) {
        pendingRelease = false;
        release();
      }
    })
    .catch((err) => console.error('[bomb-drop] Failed to load bombs.glb:', err))
    .finally(() => draco.dispose());

  return {
    update(dt) {
      if (dropTest && ctx.started && ready) {
        testTimer -= dt;
        if (testTimer <= 0) {
          release();
          testTimer = DROPTEST_PERIOD;
        }
      }

      if (!active || !ready) return;

      elapsed += dt;
      const g = 7.6;
      const az = -5.0; // review 14 Dec: slower, closer fall so the stick stays big and tumbles out of the bottom of the panel

      const tc = elapsed;
      const cy = cookieState.y0 + cookieState.vy * tc - 0.5 * g * tc * tc;

      if (elapsed > MAX_DURATION || cy < MAX_DROP_Y) {
        active = false;
        group.visible = false;
        return;
      }

      // Only visible in the nose view (invisible from cockpit, aft, rear).
      const inNose = ctx.view === 'nose';
      group.visible = inNose;
      if (!inNose) return;

      // Update Cookie
      const cx = cookieState.x0 + cookieState.vx * tc + 0.5 * 0.8 * tc * tc;
      const cz = cookieState.z0 + cookieState.vz * tc + 0.5 * az * tc * tc;
      cookieMesh.position.set(cx, cy, cz);
      cookieMesh.rotation.set(
        cookieState.rx0 + cookieState.wx * tc,
        cookieState.ry0 + cookieState.wy * tc,
        cookieState.rz0 + cookieState.wz * tc
      );

      // Update 10 staggered, tumbling SBC containers
      for (let i = 0; i < SBC_COUNT; i++) {
        const p = sbcParams[i];
        const ts = elapsed - p.delay;
        if (ts < 0) {
          dummy.position.set(0, -9999, 0);
          dummy.scale.set(0, 0, 0);
        } else {
          const sx = p.xOff + p.vx * ts + 0.5 * 0.7 * ts * ts;
          const sy = p.yOff + p.vy * ts - 0.5 * (g * 0.92) * ts * ts;
          const sz = p.zOff + p.vz * ts + 0.5 * (az * 0.94) * ts * ts;
          dummy.position.set(sx, sy, sz);
          dummy.rotation.set(
            p.rx0 + p.wx * ts,
            p.ry0 + p.wy * ts,
            p.rz0 + p.wz * ts
          );
          dummy.scale.set(1, 1, 1);
        }
        dummy.updateMatrix();
        sbcMesh.setMatrixAt(i, dummy.matrix);
      }
      sbcMesh.instanceMatrix.needsUpdate = true;
    },
  };
}

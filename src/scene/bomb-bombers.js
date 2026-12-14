// Formation of ~30 Lancaster-shaped stand-ins (~2.8k tris each, instanced, 1 draw call),
// faint Merlin exhaust glows (1 draw call), 1 coned bomber lit hard white ahead of us,
// and 1 doomed bomber going down burning with a trailing flame/smoke streak.
import * as THREE from 'three';
import { buildLancasterStandinGeo, NACELLE_EXHAUST_OFFSETS } from './bomb-bomber-geo.js';

const BOMBER_BASE = 30;
const TRAIL_PTS = 18;

function seeded(seed) {
  let s = seed | 0;
  return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
}

const EXHAUST_VS = /* glsl */ `
attribute vec4 aP, aC;
varying vec2 vU;
varying vec4 vC;
void main() {
  vU = uv; vC = aC;
  vec4 mv = modelViewMatrix * vec4(aP.xyz, 1.0);
  mv.xy += position.xy * aP.w;
  gl_Position = projectionMatrix * mv;
}`;

const EXHAUST_FS = /* glsl */ `
varying vec2 vU;
varying vec4 vC;
void main() {
  vec2 d = (vU - 0.5) * 2.0;
  float r2 = dot(d, d);
  if (r2 >= 1.0) discard;
  float mask = exp(-r2 * 6.0) * 0.9 + (1.0 - r2) * 0.2;
  gl_FragColor = vec4(vC.rgb * (vC.a * mask), 1.0);
}`;

export function create(ctx) {
  const load = ctx.load || 1;
  const count = Math.max(6, Math.round(BOMBER_BASE * load));
  const rand = seeded(194405);

  const root = new THREE.Group();
  root.name = 'bombersGroup';
  ctx.scene.add(root);

  // 1. Instanced Lancaster airframes (~2.8k tris each, 1 draw call).
  const geo = buildLancasterStandinGeo();
  const mat = new THREE.MeshBasicMaterial({
    color: 0xffffff,
    fog: false,
  });
  const mesh = new THREE.InstancedMesh(geo, mat, count);
  mesh.name = 'formationBombers';
  mesh.frustumCulled = false;
  root.add(mesh);

  // 2. Faint exhaust glows + doomed bomber flame trail (1 draw call).
  const maxGlows = count * 4 + TRAIL_PTS;
  const gGeo = new THREE.InstancedBufferGeometry();
  gGeo.setIndex([0, 1, 2, 0, 2, 3]);
  gGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]), 3));
  gGeo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2));
  const aP = new THREE.InstancedBufferAttribute(new Float32Array(maxGlows * 4), 4);
  const aC = new THREE.InstancedBufferAttribute(new Float32Array(maxGlows * 4), 4);
  aP.setUsage(THREE.DynamicDrawUsage);
  aC.setUsage(THREE.DynamicDrawUsage);
  gGeo.setAttribute('aP', aP);
  gGeo.setAttribute('aC', aC);
  const gMat = new THREE.ShaderMaterial({
    vertexShader: EXHAUST_VS,
    fragmentShader: EXHAUST_FS,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
    fog: false,
  });
  const gMesh = new THREE.Mesh(gGeo, gMat);
  gMesh.name = 'bomberExhausts';
  gMesh.frustumCulled = false;
  root.add(gMesh);

  // Slot 0 = coned bomber ahead of us; slot 1 = doomed burning bomber going down.
  const ships = Array.from({ length: count }, (_, i) => {
    if (i === 0) {
      return { role: 'coned', x: -24, y: 12, z: -205, p: 0.4, spd: 0.35 };
    }
    if (i === 1) {
      return { role: 'doomed', x: 118, y: 24, z: -290, p: 0, spd: 1 };
    }
    const rear = i % 3 === 0;
    const side = i % 2 === 0 ? 1 : -1;
    return {
      role: 'stream',
      x: side * (55 + rand() * 340),
      y: -75 + rand() * 195,
      z: rear ? (70 + rand() * 360) : -(90 + rand() * 440),
      p: rand() * Math.PI * 2,
      spd: 0.25 + rand() * 0.4,
    };
  });

  // Per-instance tint: coned bomber bright cool white; stream bombers dark silhouette; doomed burning amber.
  const colDark = new THREE.Color(0x131720);
  const colConed = new THREE.Color(0xc8dcff);
  const colDoom = new THREE.Color(0x522614);
  for (let i = 0; i < count; i++) {
    mesh.setColorAt(i, i === 0 ? colConed : i === 1 ? colDoom : colDark);
  }
  if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;

  // Exposed read-only anchor for searchlight master cone.
  const conedPos = { x: -24, y: 12, z: -205 };
  ctx.conedBomber = conedPos;

  // Preallocated math objects (zero per-frame allocations).
  const dummy = new THREE.Object3D();
  const pArr = aP.array;
  const cArr = aC.array;

  ctx.benchTargets.bombers = root;

  let doomAge = 0;
  const DOOM_LOOP = 26;
  let lastScripted = null;

  return {
    update(dt, t) {
      const scripted = !!ctx.raid?.scripted;
      if (scripted !== lastScripted) {
        lastScripted = scripted;
        mesh.setColorAt(0, scripted ? colDark : colConed);
        if (count > 1) mesh.setColorAt(1, scripted ? colDark : colDoom);
        if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
      }

      doomAge = (doomAge + dt) % DOOM_LOOP;
      const du = doomAge / DOOM_LOOP;

      let gn = 0;
      for (let i = 0; i < count; i++) {
        const s = ships[i];
        let x, y, z, rx = 0, ry = 0, rz = 0;
        const isConed = !scripted && s.role === 'coned';
        const isDoom = !scripted && s.role === 'doomed';

        if (isConed) {
          x = s.x + Math.sin(t * 0.22) * 14;
          y = s.y + Math.sin(t * 0.34) * 5;
          z = s.z + Math.cos(t * 0.16) * 8;
          rz = Math.sin(t * 0.28) * 0.08;
          conedPos.x = x; conedPos.y = y; conedPos.z = z;
        } else if (isDoom) {
          // Gentle burning spiral dive then reset smoothly.
          x = s.x + Math.sin(du * 2.2) * 45 + du * 65;
          y = s.y - du * du * 420;
          z = s.z + du * 120;
          rx = -0.25 - du * 0.48;
          rz = -0.42 - Math.sin(t * 1.4) * 0.12;
          ry = du * 0.35;
        } else {
          x = s.x + Math.sin(t * s.spd * 0.6 + s.p) * 8;
          y = s.y + Math.cos(t * s.spd * 0.8 + s.p) * 3.5;
          z = s.z + Math.sin(t * 0.14 + s.p) * 12;
          rz = Math.sin(t * 0.4 + s.p) * 0.04;
          if (s.role === 'coned') { conedPos.x = x; conedPos.y = y; conedPos.z = z; }
        }

        dummy.position.set(x, y, z);
        dummy.rotation.set(rx, ry, rz, 'YXZ');
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        mesh.setMatrixAt(i, dummy.matrix);

        // Faint Merlin exhaust glow spots on each nacelle.
        for (let k = 0; k < 4; k++) {
          const off = NACELLE_EXHAUST_OFFSETS[k];
          const gi = gn * 4;
          pArr[gi] = x + off[0];
          pArr[gi + 1] = y + off[1];
          pArr[gi + 2] = z + off[2];
          pArr[gi + 3] = isDoom && k === 2 ? 12.0 : isConed ? 3.2 : 2.6;
          if (isDoom && k === 2) {
            cArr[gi] = 3.8; cArr[gi + 1] = 1.2; cArr[gi + 2] = 0.18; cArr[gi + 3] = 1.35;
          } else {
            cArr[gi] = 0.65; cArr[gi + 1] = 0.82; cArr[gi + 2] = 1.35; cArr[gi + 3] = 0.38;
          }
          gn++;
        }

        // Trailing flame/smoke streak behind the doomed burning bomber.
        if (isDoom) {
          for (let j = 0; j < TRAIL_PTS; j++) {
            const tu = j / TRAIL_PTS;
            const gi = gn * 4;
            pArr[gi] = x - 8.7 + Math.sin(t * 3.0 + j) * (2.5 + tu * 6) - tu * 18;
            pArr[gi + 1] = y + tu * 48;
            pArr[gi + 2] = z + tu * 135;
            pArr[gi + 3] = 14 + tu * 34;
            cArr[gi] = 3.4 * (1 - tu * 0.65);
            cArr[gi + 1] = 1.1 * (1 - tu * 0.8);
            cArr[gi + 2] = 0.16 * (1 - tu);
            cArr[gi + 3] = (1 - tu) * 0.92;
            gn++;
          }
        }
      }

      mesh.instanceMatrix.needsUpdate = true;
      gGeo.instanceCount = gn;
      aP.needsUpdate = true;
      aC.needsUpdate = true;
    },
  };
}

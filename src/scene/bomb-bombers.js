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

const CHUTE_VS = /* glsl */ `
attribute vec4 aP;
varying vec2 vU;
varying float vA;
void main() {
  vU = uv; vA = aP.w;
  vec4 mv = modelViewMatrix * vec4(aP.xyz, 1.0);
  mv.xy += position.xy * 11.5;
  gl_Position = projectionMatrix * mv;
}`;

const CHUTE_FS = /* glsl */ `
varying vec2 vU;
varying float vA;
void main() {
  vec2 p = (vU - vec2(0.5, 0.64)) * vec2(2.4, 3.0);
  float r = length(p);
  float dome = smoothstep(1.0, 0.72, r) * smoothstep(-0.08, 0.08, p.y);
  float lines = smoothstep(0.06, 0.0, abs(vU.x - 0.5) - max(0.0, (vU.y - 0.18) * 0.55)) * step(0.18, vU.y) * step(vU.y, 0.64) * 0.25;
  float man = smoothstep(0.08, 0.02, length((vU - vec2(0.5, 0.16)) * vec2(2.0, 1.4))) * 0.65;
  float a = clamp(dome + lines + man, 0.0, 1.0) * vA;
  if (a < 0.02) discard;
  vec3 col = mix(vec3(0.45, 0.50, 0.58), vec3(1.85, 1.90, 2.05), dome);
  gl_FragColor = vec4(col, a);
}`;

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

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

  // 2. Faint exhaust glows + doomed/coned bomber flame trail (1 draw call).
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

  // 3. Two white parachutes (+1 draw call, hidden unless coned bomber crew bails out).
  const cGeo = new THREE.InstancedBufferGeometry();
  cGeo.setIndex([0, 1, 2, 0, 2, 3]);
  cGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]), 3));
  cGeo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2));
  const cPos = new THREE.InstancedBufferAttribute(new Float32Array(2 * 4), 4);
  cPos.setUsage(THREE.DynamicDrawUsage);
  cGeo.setAttribute('aP', cPos);
  cGeo.instanceCount = 0;
  const cMesh = new THREE.Mesh(cGeo, new THREE.ShaderMaterial({
    vertexShader: CHUTE_VS,
    fragmentShader: CHUTE_FS,
    transparent: true,
    depthWrite: false,
    depthTest: true,
    fog: false,
  }));
  cMesh.name = 'conedParachutes';
  cMesh.frustumCulled = false;
  cMesh.visible = false;
  root.add(cMesh);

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
  const colConed = new THREE.Color(0xdceaff);
  const colDoom = new THREE.Color(0x522614);
  const colBurn = new THREE.Color(0xff9b52);
  const colTmp = new THREE.Color();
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
  const chArr = cPos.array;
  const chutes = [
    { openAt: 13.2, x: 0, y: 0, z: 0, spawned: false },
    { openAt: 14.8, x: 0, y: 0, z: 0, spawned: false },
  ];

  ctx.benchTargets.bombers = root;

  let doomAge = 0;
  const DOOM_LOOP = 26;
  let lastScripted = null;

  return {
    update(dt, t) {
      const scripted = !!ctx.raid?.scripted;
      const cone = ctx.raid?._cone;
      if (scripted !== lastScripted) {
        lastScripted = scripted;
        mesh.setColorAt(0, scripted ? colDark : colConed);
        if (count > 1) mesh.setColorAt(1, scripted ? colDark : colDoom);
        if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
      }

      if (cone && !cone.active && !cone.done) {
        chutes[0].spawned = false;
        chutes[1].spawned = false;
      }

      doomAge = (doomAge + dt) % DOOM_LOOP;
      const du = doomAge / DOOM_LOOP;

      let gn = 0;
      for (let i = 0; i < count; i++) {
        const s = ships[i];
        let x, y, z, rx = 0, ry = 0, rz = 0, sc = 1;
        const isConed = !scripted && s.role === 'coned';
        const isDoom = !scripted && s.role === 'doomed';
        const isScriptCone = scripted && s.role === 'coned';
        let burnTrail = isDoom;

        if (isScriptCone) {
          // Ahead and ~22 deg left, cleanly above the horizon glow (matches run-script.js beat 5).
          const bx = -62, by = 44, bz = -195; // -62: clear of the canopy strut (visual pass 14 Dec)
          if (cone?.done) {
            x = bx; y = -1200; z = bz; sc = 0;
          } else if (cone?.active) {
            const ct = cone.t;
            const lit = sstep(0.6, 2.4, ct) * (1 - sstep(21.0, 24.5, ct));
            const hitU = clamp((ct - 12.0) / 11.5, 0, 1);
            const evade = sstep(2.5, 4.5, ct) * (1 - sstep(11.5, 13.0, ct));
            x = bx + Math.sin(ct * 1.25) * 15 * evade - hitU * 24;
            y = by + Math.sin(ct * 1.65) * 8 * evade - hitU * hitU * 210;
            z = bz + Math.cos(ct * 0.9) * 8 * evade + hitU * 55;
            rx = -0.04 * evade - hitU * 0.62;
            ry = Math.sin(ct * 1.1) * 0.14 * evade + hitU * 0.32;
            rz = Math.sin(ct * 1.85) * 0.48 * evade - hitU * 1.15;
            conedPos.x = x; conedPos.y = y; conedPos.z = z;
            burnTrail = ct >= 12.0;

            if (ct < 12.0) colTmp.copy(colDark).lerp(colConed, lit);
            else colTmp.copy(colConed).lerp(colBurn, clamp((ct - 12.0) / 2.2, 0, 1) * 0.72);
            mesh.setColorAt(0, colTmp);
            if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
          } else {
            x = bx + Math.sin(t * 0.22) * 10;
            y = by + Math.sin(t * 0.34) * 4;
            z = bz + Math.cos(t * 0.16) * 8;
            rz = Math.sin(t * 0.28) * 0.05;
            conedPos.x = x; conedPos.y = y; conedPos.z = z;
          }
        } else if (isConed) {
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
        }

        dummy.position.set(x, y, z);
        dummy.rotation.set(rx, ry, rz, 'YXZ');
        dummy.scale.set(sc, sc, sc);
        dummy.updateMatrix();
        mesh.setMatrixAt(i, dummy.matrix);

        if (sc === 0) continue;

        // Faint Merlin exhaust glow spots on each nacelle.
        for (let k = 0; k < 4; k++) {
          const off = NACELLE_EXHAUST_OFFSETS[k];
          const gi = gn * 4;
          pArr[gi] = x + off[0];
          pArr[gi + 1] = y + off[1];
          pArr[gi + 2] = z + off[2];
          pArr[gi + 3] = burnTrail && k === 2 ? 14.0 : (isConed || (isScriptCone && cone?.active)) ? 3.4 : 4.2;   // 14 Dec: stream exhausts read from the turret
          if (burnTrail && k === 2) {
            cArr[gi] = 4.2; cArr[gi + 1] = 1.3; cArr[gi + 2] = 0.20; cArr[gi + 3] = 1.5;
          } else {
            cArr[gi] = 1.5; cArr[gi + 1] = 0.9; cArr[gi + 2] = 0.75; cArr[gi + 3] = 0.75;   // warm Merlin flame, brighter
          }
          gn++;
        }

        // Trailing flame/smoke streak behind the burning bomber.
        if (burnTrail) {
          for (let j = 0; j < TRAIL_PTS; j++) {
            const tu = j / TRAIL_PTS;
            const gi = gn * 4;
            pArr[gi] = x - 8.7 + Math.sin(t * 3.0 + j) * (2.5 + tu * 6) - tu * 18;
            pArr[gi + 1] = y + tu * 48;
            pArr[gi + 2] = z + tu * 135;
            pArr[gi + 3] = 14 + tu * 34;
            cArr[gi] = 3.6 * (1 - tu * 0.65);
            cArr[gi + 1] = 1.15 * (1 - tu * 0.8);
            cArr[gi + 2] = 0.18 * (1 - tu);
            cArr[gi + 3] = (1 - tu) * 0.95;
            gn++;
          }
        }
      }

      // Update the two white parachutes during scripted coning (+1 draw only while active).
      let cn = 0;
      if (scripted && cone?.active) {
        const ct = cone.t;
        for (let i = 0; i < chutes.length; i++) {
          const ch = chutes[i];
          if (ct < ch.openAt) continue;
          if (!ch.spawned) {
            ch.spawned = true;
            ch.x = conedPos.x + (i === 0 ? 26 : -4);
            ch.y = conedPos.y + (i === 0 ? 26 : 16);
            ch.z = conedPos.z + 6;
          }
          const age = ct - ch.openAt;
          const a = sstep(0, 0.5, age) * (1 - sstep(9.5, 12.5, age));
          if (a <= 0.01) continue;
          const ci = cn * 4;
          chArr[ci] = ch.x + Math.sin(age * 1.4 + i * 2.1) * 2.5;
          chArr[ci + 1] = ch.y - age * 4.2;
          chArr[ci + 2] = ch.z + age * 6.0;
          chArr[ci + 3] = a;
          cn++;
        }
      }
      cGeo.instanceCount = cn;
      cMesh.visible = cn > 0;
      if (cn > 0) cPos.needsUpdate = true;

      mesh.instanceMatrix.needsUpdate = true;
      gGeo.instanceCount = gn;
      aP.needsUpdate = true;
      aC.needsUpdate = true;
    },
  };
}

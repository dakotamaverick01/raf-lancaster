// Lancaster greenhouse cockpit canopy: flat-panel windscreen, side windows with bulged blisters,
// roof panels, 18 box frame bars, and a 512x512 procedural edge-frost greyscale texture.
// Single see-through material (no refraction) shared by all glass panels at final phone cost.
import * as THREE from 'three';
import { attachFlashShader } from './flash.js';

function prep(geo) {
  const g = geo.index ? geo.toNonIndexed() : geo;
  if (!g.attributes.normal) g.computeVertexNormals();
  if (!g.attributes.uv) {
    const n = g.attributes.position.count;
    g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
  }
  return g;
}

// Deterministic hash noise for procedural rime frost at panel edges.
function hash2(x, y) {
  const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
  return s - Math.floor(s);
}

function vnoise(x, y) {
  const ix = Math.floor(x), iy = Math.floor(y);
  const fx = x - ix, fy = y - iy;
  const ux = fx * fx * (3 - 2 * fx), uy = fy * fy * (3 - 2 * fy);
  const a = hash2(ix, iy), b = hash2(ix + 1, iy);
  const c = hash2(ix, iy + 1), d = hash2(ix + 1, iy + 1);
  return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy;
}

function fbm(x, y) {
  return vnoise(x, y) * 0.55 + vnoise(x * 2.1, y * 2.1) * 0.30 + vnoise(x * 4.5, y * 4.5) * 0.15;
}

// 512x512 greyscale frost texture: crystal-clear center (~0.09), thick crystalline rime frost at edges/corners.
export function createFrostTexture() {
  const size = 512;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  const img = ctx.createImageData(size, size);
  const data = img.data;

  for (let py = 0; py < size; py++) {
    const v = py / (size - 1);
    const dv = Math.min(v, 1 - v);
    for (let px = 0; px < size; px++) {
      const u = px / (size - 1);
      const du = Math.min(u, 1 - u);
      const edgeDist = Math.min(du, dv);
      const cornerDist = Math.hypot(du, dv);

      const n1 = fbm(u * 13, v * 13);
      const n2 = fbm(u * 36 + 5.3, v * 36 + 1.7);
      const crystal = Math.pow(n2, 1.45);

      // Irregular frost crust encroaching 8-19% inward from pane edges and deeper at corners.
      const edgeBand = 1 - Math.min(1, Math.max(0, (edgeDist - 0.018) / (0.095 + n1 * 0.105)));
      const cornerBand = 1 - Math.min(1, Math.max(0, (cornerDist - 0.045) / (0.19 + n1 * 0.13)));
      const frostMask = Math.max(Math.pow(edgeBand, 1.5), Math.pow(cornerBand, 1.5) * 0.95);

      // Clear middle (~0.09 opacity) + thick icy rime crust along edges and corners (up to ~0.96).
      const val = Math.min(1, 0.09 + frostMask * (0.62 + 0.38 * crystal));
      const c = Math.round(val * 255);
      const idx = (py * size + px) * 4;
      data[idx] = c;
      data[idx + 1] = c;
      data[idx + 2] = c;
      data[idx + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  return tex;
}

export function createCanopyMaterial(ctx) {
  const frostTex = createFrostTexture();
  // No colour map (Claude, 13 Dec): frostTex as map darkened the half-frosted rim into a sooty halo.
  // Lightweight Lambert glass: clear center (~0.09 * 0.92 = 0.08), icy crusted rim (~0.96 * 0.92 = 0.88).
  const mat = new THREE.MeshStandardMaterial({   // Standard: frost glints in flak and moonlight
    roughness: 0.32,
    metalness: 0.0,
    color: 0xd0e6ff,
    alphaMap: frostTex,
    emissive: 0x4a6b8c,
    emissiveMap: frostTex,
    emissiveIntensity: 0.14,
    transparent: true,
    opacity: 0.55,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  return ctx ? attachFlashShader(mat, ctx, 'lanc_canopy_glass') : mat;
}

// Add a subdivided flat quad panel with full [0,1]x[0,1] UVs so frost rims every pane.
function addPane(list, p00, p10, p11, p01, segU = 6, segV = 6) {
  const positions = [];
  const uvs = [];
  const v = (u, w) => [
    (1 - u) * (1 - w) * p00[0] + u * (1 - w) * p10[0] + u * w * p11[0] + (1 - u) * w * p01[0],
    (1 - u) * (1 - w) * p00[1] + u * (1 - w) * p10[1] + u * w * p11[1] + (1 - u) * w * p01[1],
    (1 - u) * (1 - w) * p00[2] + u * (1 - w) * p10[2] + u * w * p11[2] + (1 - u) * w * p01[2],
  ];
  for (let j = 0; j < segV; j++) {
    const w0 = j / segV, w1 = (j + 1) / segV;
    for (let i = 0; i < segU; i++) {
      const u0 = i / segU, u1 = (i + 1) / segU;
      const a = v(u0, w0), b = v(u1, w0), c = v(u1, w1), d = v(u0, w1);
      positions.push(...a, ...b, ...c, ...a, ...c, ...d);
      uvs.push(u0, w0, u1, w0, u1, w1, u0, w0, u1, w1, u0, w1);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.computeVertexNormals();
  list.push(geo);
}

// Add a simple box frame bar oriented from point a to point b.
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _dir = new THREE.Vector3();
const _mid = new THREE.Vector3(), _up = new THREE.Vector3(0, 1, 0), _q = new THREE.Quaternion();
const _m = new THREE.Matrix4();

function addBar(list, a, b, w = 0.044, d = 0.048, segL = 4) {
  _a.set(a[0], a[1], a[2]);
  _b.set(b[0], b[1], b[2]);
  _dir.subVectors(_b, _a);
  const len = _dir.length();
  if (len < 1e-4) return;
  _mid.addVectors(_a, _b).multiplyScalar(0.5);
  _dir.divideScalar(len);
  _q.setFromUnitVectors(_up, _dir);
  _m.compose(_mid, _q, new THREE.Vector3(1, 1, 1));
  const geo = new THREE.BoxGeometry(w, len + 0.03, d, 2, segL, 2);
  geo.applyMatrix4(_m);
  list.push(prep(geo));
}

// Build Lancaster greenhouse canopy (~2.4 m long, ~0.9 m tall above sills):
// pushes 19 simple box frame bars into structGeos and all glazed panels + side blisters into glassGeos.
export function buildCockpitCanopy(structGeos, glassGeos) {
  // Key canopy vertices (-Z forward, +X starboard, +Y up).
  // Sill line sits at y = 1.04 (pilot shoulder height), crown rises to y = 1.94 (~0.90 m above sills).
  // Windscreen base sits just ahead of the glare shield (z = -3.64); aft frame meets aftRoof (z = -1.25).
  const WB_L = [-0.46, 1.24, -3.64];
  const WB_R = [ 0.46, 1.24, -3.64];
  const WS_L = [-0.96, 1.04, -3.28];
  const WS_R = [ 0.96, 1.04, -3.28];

  const WH_L = [-0.40, 1.80, -3.14];
  const WH_R = [ 0.40, 1.80, -3.14];
  const WC_L = [-0.74, 1.70, -2.96];
  const WC_R = [ 0.74, 1.70, -2.96];

  // Mid-canopy arch (z = -2.18) and aft canopy frame (z = -1.25).
  const MS_L = [-0.96, 1.04, -2.18];
  const MS_R = [ 0.96, 1.04, -2.18];
  const MC_L = [-0.74, 1.72, -2.18];
  const MC_R = [ 0.74, 1.72, -2.18];
  const MT_L = [-0.38, 1.94, -2.18];
  const MT_R = [ 0.38, 1.94, -2.18];

  const AS_L = [-0.96, 1.04, -1.25];
  const AS_R = [ 0.96, 1.04, -1.25];
  const AC_L = [-0.74, 1.72, -1.25];
  const AC_R = [ 0.74, 1.72, -1.25];
  const AT_L = [-0.38, 1.94, -1.25];
  const AT_R = [ 0.38, 1.94, -1.25];

  // --- 19 simple box frame bars ---
  // Windscreen bottom sill (3)
  addBar(structGeos, WS_L, WB_L, 0.050, 0.058);
  addBar(structGeos, WB_L, WB_R, 0.050, 0.058);
  addBar(structGeos, WB_R, WS_R, 0.050, 0.058);

  // Windscreen A-pillars (4)
  addBar(structGeos, WS_L, WC_L, 0.048, 0.054);
  addBar(structGeos, WB_L, WH_L, 0.044, 0.052);
  addBar(structGeos, WB_R, WH_R, 0.044, 0.052);
  addBar(structGeos, WS_R, WC_R, 0.048, 0.054);

  // Windscreen header (3)
  addBar(structGeos, WC_L, WH_L, 0.046, 0.054);
  addBar(structGeos, WH_L, WH_R, 0.046, 0.054);
  addBar(structGeos, WH_R, WC_R, 0.046, 0.054);

  // Longitudinal cant rails & crown rails (4)
  addBar(structGeos, WC_L, AC_L, 0.046, 0.054, 8);
  addBar(structGeos, WH_L, AT_L, 0.044, 0.050, 8);
  addBar(structGeos, WH_R, AT_R, 0.044, 0.050, 8);
  addBar(structGeos, WC_R, AC_R, 0.046, 0.054, 8);

  // Mid-canopy framing hoop (5)
  addBar(structGeos, MS_L, MC_L, 0.042, 0.048);
  addBar(structGeos, MC_L, MT_L, 0.042, 0.048);
  addBar(structGeos, MT_L, MT_R, 0.044, 0.050);
  addBar(structGeos, MT_R, MC_R, 0.042, 0.048);
  addBar(structGeos, MC_R, MS_R, 0.042, 0.048);

  // --- Flat-panel glazing (watertight quads, full [0,1] UVs per pane for edge frost) ---
  // Windscreen: center + angled port & starboard panels
  addPane(glassGeos, WB_L, WB_R, WH_R, WH_L, 8, 6);
  addPane(glassGeos, WS_L, WB_L, WH_L, WC_L, 6, 6);
  addPane(glassGeos, WB_R, WS_R, WC_R, WH_R, 6, 6);

  // Forward roof bay (windscreen header to mid arch): port slope, center crown, starboard slope
  addPane(glassGeos, WC_L, WH_L, MT_L, MC_L, 6, 8);
  addPane(glassGeos, WH_L, WH_R, MT_R, MT_L, 8, 8);
  addPane(glassGeos, WH_R, WC_R, MC_R, MT_R, 6, 8);

  // Aft roof bay (mid arch to aft bulkhead): port slope, center crown, starboard slope
  addPane(glassGeos, MC_L, MT_L, AT_L, AC_L, 6, 8);
  addPane(glassGeos, MT_L, MT_R, AT_R, AT_L, 8, 8);
  addPane(glassGeos, MT_R, MC_R, AC_R, AT_R, 6, 8);

  // Side windows: front bay & aft bay on both port and starboard
  addPane(glassGeos, MS_L, WS_L, WC_L, MC_L, 8, 6);
  addPane(glassGeos, AS_L, MS_L, MC_L, AC_L, 8, 6);
  addPane(glassGeos, WS_R, MS_R, MC_R, WC_R, 8, 6);
  addPane(glassGeos, MS_R, AS_R, AC_R, MC_R, 8, 6);

  // Small bulged observation blisters on both forward side windows (iconic Lancaster feature).
  for (const side of [-1, 1]) {
    const blister = new THREE.SphereGeometry(0.18, 20, 14, 0, Math.PI * 2, 0, Math.PI * 0.5);
    blister.scale(1.05, 0.65, 1.45);
    blister.rotateZ(side > 0 ? -Math.PI / 2 + 0.30 : Math.PI / 2 - 0.30);
    // Remap blister UVs so apex is clear (0.5, 0.5) and mounting rim catches edge frost.
    const pos = blister.attributes.position;
    const uv = blister.attributes.uv;
    for (let i = 0; i < pos.count; i++) {
      uv.setXY(i, 0.5 + pos.getZ(i) / 0.54, 0.5 + pos.getY(i) / 0.38);
    }
    blister.translate(side * 0.86, 1.36, -2.68);
    glassGeos.push(prep(blister));
  }
}

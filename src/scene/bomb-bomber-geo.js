// Procedural Avro Lancaster stand-in geometry (~2.6k-3.0k triangles, single merged BufferGeometry).
// Nose points toward -Z, wingspan ~31 m, iconic four Merlin engine nacelles and twin tail fins.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

function prep(geo) {
  const g = geo.index ? geo.toNonIndexed() : geo;
  if (!g.attributes.normal) g.computeVertexNormals();
  if (!g.attributes.uv) {
    g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
  }
  return g;
}

function addPart(list, geo, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, sx = 1, sy = 1, sz = 1) {
  if (sx !== 1 || sy !== 1 || sz !== 1) geo.scale(sx, sy, sz);
  if (rx) geo.rotateX(rx);
  if (ry) geo.rotateY(ry);
  if (rz) geo.rotateZ(rz);
  if (x || y || z) geo.translate(x, y, z);
  list.push(prep(geo));
}

export function buildLancasterStandinGeo() {
  const parts = [];

  // Fuselage main barrel (slender slab-sided Lancaster profile, length ~21 m).
  addPart(parts, new THREE.CylinderGeometry(1.02, 1.08, 13.5, 22, 8), 0, 0, -0.5, Math.PI / 2, 0, 0, 0.86, 1.0, 1.15);
  // Tapered nose cone & glazed blister dome
  addPart(parts, new THREE.CylinderGeometry(0.62, 1.02, 4.0, 18, 4), 0, -0.05, -9.2, Math.PI / 2, 0, 0, 0.86, 1.0, 1.05);
  addPart(parts, new THREE.SphereGeometry(0.64, 14, 10), 0, -0.08, -11.0, 0, 0, 0, 0.86, 0.92, 1.1);
  // Tapered rear fuselage toward tail turret
  addPart(parts, new THREE.CylinderGeometry(0.46, 1.06, 6.2, 18, 5), 0, 0.16, 9.2, Math.PI / 2, 0, 0, 0.80, 1.0, 1.12);
  addPart(parts, new THREE.SphereGeometry(0.48, 12, 8), 0, 0.18, 12.2, 0, 0, 0, 0.82, 0.92, 1.1);
  // Cockpit greenhouse canopy + mid-upper turret blister
  addPart(parts, new THREE.BoxGeometry(1.22, 0.72, 3.0, 4, 3, 6), 0, 1.05, -5.8);
  addPart(parts, new THREE.SphereGeometry(0.54, 12, 8), 0, 1.12, 2.2);

  // Main wing (31 m span, slight dihedral, chord tapers from center to tips).
  for (const s of [-1, 1]) {
    addPart(parts, new THREE.BoxGeometry(8.0, 0.56, 4.6, 8, 2, 4), s * 4.4, 0.25, -1.8, 0, s * -0.04, s * 0.05);
    addPart(parts, new THREE.BoxGeometry(7.6, 0.38, 3.0, 8, 2, 3), s * 11.8, 0.78, -1.1, 0, s * -0.09, s * 0.07);
    // Wingtip rounded cap
    addPart(parts, new THREE.SphereGeometry(0.42, 10, 6), s * 15.6, 1.05, -0.75, 0, 0, 0, 1.4, 0.42, 2.2);
  }

  // Four iconic Merlin engine nacelles + spinners + prop discs.
  const nacelles = [
    [-4.1, 0.05, -2.9, 1.0],
    [4.1, 0.05, -2.9, 1.0],
    [-8.7, 0.42, -2.4, 0.92],
    [8.7, 0.42, -2.4, 0.92],
  ];
  for (const [nx, ny, nz, sc] of nacelles) {
    addPart(parts, new THREE.CylinderGeometry(0.52 * sc, 0.62 * sc, 4.4 * sc, 16, 4), nx, ny, nz, Math.PI / 2, 0, 0, 0.92, 1.0, 1.12);
    addPart(parts, new THREE.ConeGeometry(0.32 * sc, 0.95 * sc, 12), nx, ny, nz - 2.6 * sc, -Math.PI / 2);
    // Faint prop blur ring
    addPart(parts, new THREE.CylinderGeometry(1.75 * sc, 1.75 * sc, 0.06, 18, 1), nx, ny, nz - 2.35 * sc, Math.PI / 2);
  }

  // Horizontal tailplane + iconic twin vertical tail fins at tips.
  addPart(parts, new THREE.BoxGeometry(10.2, 0.28, 2.2, 10, 2, 3), 0, 0.56, 10.6);
  for (const s of [-1, 1]) {
    addPart(parts, new THREE.BoxGeometry(0.24, 3.25, 2.25, 2, 6, 4), s * 5.05, 1.15, 10.7);
    addPart(parts, new THREE.SphereGeometry(0.45, 10, 6), s * 5.05, 2.75, 10.7, 0, 0, 0, 0.3, 0.65, 2.0);
  }

  const merged = mergeGeometries(parts, false);
  for (const g of parts) g.dispose();
  return merged;
}

export const NACELLE_EXHAUST_OFFSETS = [
  [-4.1, 0.05, -0.8],
  [4.1, 0.05, -0.8],
  [-8.7, 0.42, -0.4],
  [8.7, 0.42, -0.4],
];

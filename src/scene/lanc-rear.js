// Stand-in rear fuselage, twin tail and FN20 rear turret (<= 15k tris).
// Shown only when ?view=rear; merges geometry per material for minimal draw calls.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

function prep(geo) {
  const g = geo.index ? geo.toNonIndexed() : geo;
  if (!g.attributes.normal) g.computeVertexNormals();
  if (!g.attributes.uv) {
    const n = g.attributes.position.count;
    g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
  }
  return g;
}

function addBox(list, w, h, d, x, y, z, rx = 0, ry = 0, rz = 0, sx = 1, sy = 1, sz = 1) {
  const g = new THREE.BoxGeometry(w, h, d, sx, sy, sz);
  if (rx || ry || rz) g.rotateX(rx), g.rotateY(ry), g.rotateZ(rz);
  g.translate(x, y, z);
  list.push(prep(g));
}

function addCyl(list, rt, rb, h, rs, hs, open, x, y, z, rx = 0, ry = 0, rz = 0, ts = 0, tl = Math.PI * 2) {
  const g = new THREE.CylinderGeometry(rt, rb, h, rs, hs, open, ts, tl);
  if (rx) g.rotateX(rx);
  if (ry) g.rotateY(ry);
  if (rz) g.rotateZ(rz);
  g.translate(x, y, z);
  list.push(prep(g));
}

export function buildRearSection(mats) {
  const group = new THREE.Group();
  group.name = 'lancRear';

  const fuseGeos = [];
  const structGeos = [];
  const floorGeos = [];
  const glassGeos = [];

  // Rear fuselage tube tapering from z = +4.8 to z = +10.1 (facing +Z aft).
  const tube = new THREE.CylinderGeometry(0.68, 0.92, 5.3, 32, 24, true);
  tube.scale(1, 1, 1);
  tube.rotateX(Math.PI / 2);
  tube.translate(0, 0.92, 7.45);
  fuseGeos.push(prep(tube));

  // Horizontal tailplane + twin vertical Lancaster fins visible at the edges of rear view.
  addBox(fuseGeos, 5.6, 0.14, 1.35, 0, 1.05, 9.45, 0, 0, 0, 10, 2, 4);
  addBox(fuseGeos, 0.12, 2.35, 1.55, -2.75, 1.25, 9.55, 0, 0, 0, 2, 8, 5);
  addBox(fuseGeos, 0.12, 2.35, 1.55, 2.75, 1.25, 9.55, 0, 0, 0, 2, 8, 5);

  // Rear bulkhead + turret floor platform around z = 10.45.
  addBox(floorGeos, 1.15, 0.08, 1.05, 0, 0.42, 10.42, 0, 0, 0, 6, 1, 6);
  addBox(structGeos, 1.35, 1.45, 0.08, 0, 1.05, 9.88, 0, 0, 0, 4, 4, 1);

  // FN20 turret ring & framing hoops (tiny turret, tight around the gunner).
  const ring = new THREE.TorusGeometry(0.56, 0.032, 10, 40);
  ring.rotateX(Math.PI / 2);
  ring.translate(0, 0.48, 10.48);
  structGeos.push(prep(ring));

  const topRing = new THREE.TorusGeometry(0.50, 0.025, 10, 36);
  topRing.rotateX(Math.PI / 2);
  topRing.translate(0, 1.56, 10.48);
  structGeos.push(prep(topRing));

  // Vertical curved framing ribs on either side of the removed centre perspex panel.
  for (const side of [-1, 1]) {
    for (const ang of [0.22, 0.72, 1.25]) {
      const a = side * ang;
      const strut = new THREE.CylinderGeometry(0.018, 0.018, 1.12, 8, 6);
      strut.translate(Math.sin(a) * 0.56, 1.02, 10.48 + Math.cos(a) * 0.56);
      structGeos.push(prep(strut));
    }
    // Ammo feed chutes & breech blocks beside the gunner's head.
    addBox(structGeos, 0.12, 0.34, 0.36, side * 0.30, 1.06, 10.68, 0, 0, 0, 2, 3, 3);
  }

  // Four slim .303 Browning barrels (two on each side, pointing aft +Z through turret slots).
  const gunOffsets = [
    [-0.31, 1.13], [-0.31, 1.00],
    [0.31, 1.13], [0.31, 1.00],
  ];
  for (const [gx, gy] of gunOffsets) {
    // Barrel jacket + slim muzzle extending past z = 11.7.
    addCyl(structGeos, 0.022, 0.024, 0.52, 14, 6, false, gx, gy, 11.02, Math.PI / 2);
    addCyl(structGeos, 0.012, 0.015, 0.78, 14, 6, false, gx, gy, 11.55, Math.PI / 2);
  }

  // Gunner's reflector sight & control handles.
  addBox(structGeos, 0.16, 0.14, 0.12, 0, 0.92, 10.82, 0, 0, 0, 2, 2, 2);
  addCyl(structGeos, 0.014, 0.014, 0.22, 8, 2, false, -0.09, 0.88, 10.72, 0.3, 0, 0.15);
  addCyl(structGeos, 0.014, 0.014, 0.22, 8, 2, false, 0.09, 0.88, 10.72, 0.3, 0, -0.15);

  // Perspex turret dome: left and right curved panels (centre panel removed for clear view).
  for (const side of [-1, 1]) {
    const phiStart = side > 0 ? 0.22 : -Math.PI * 0.72;
    const phiLen = Math.PI * 0.50;
    const dome = new THREE.SphereGeometry(0.57, 28, 20, phiStart, phiLen, 0.22, Math.PI * 0.62);
    dome.translate(0, 1.02, 10.48);
    glassGeos.push(prep(dome));
  }
  // Top dome cap.
  const cap = new THREE.SphereGeometry(0.56, 28, 12, 0, Math.PI * 2, 0, 0.32);
  cap.translate(0, 1.06, 10.48);
  glassGeos.push(prep(cap));

  const addMerged = (geos, mat, name, cast) => {
    if (!geos.length) return;
    const merged = mergeGeometries(geos, false);
    for (const g of geos) g.dispose();
    const mesh = new THREE.Mesh(merged, mat);
    mesh.name = name;
    mesh.castShadow = cast;
    mesh.receiveShadow = !mat.transparent;
    group.add(mesh);
  };

  addMerged(fuseGeos, mats.fuselage, 'rearFuselage', false);
  addMerged(structGeos, mats.structure, 'rearStructure', true);
  addMerged(floorGeos, mats.floor, 'rearFloor', false);
  addMerged(glassGeos, mats.canopy, 'rearPerspex', false);

  return group;
}

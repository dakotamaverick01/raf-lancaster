// Fuselage "kit" around the cockpit (Claude, 13 Dec; owner: "a panel up front and blank space to the sides
// and behind"). Formers with lightening holes, pipe runs, sagging cable looms, yellow rails and wall clutter,
// all made in code and merged into ONE vertex-coloured mesh (1 draw). It's dark in there, so detail comes
// from shapes, not texture: colours are flat, the worn-metal shader adds grain, ctx.flash adds flak light.
// A fake red glow from the navigator's lamp is painted into the vertex colours (no extra live light).
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { attachFlashShader } from './flash.js';
import { attachWear } from './lanc-wear.js';
import { nightFill } from './night.js';

const COL = {
  green: 0x56634a, black: 0x151617, metal: 0x3c3f41, red: 0x8a1812,
  yellow: 0xc29a1c, cable: 0x221f1a, canvas: 0x5a5440, brass: 0x7a6334,
};
const NAV_LAMP = new THREE.Vector3(-0.55, 1.15, -0.75);   // lamp on the Meshy nav table

// Inner skin half-width at height y: cockpit tub (z < -1.25, built in cockpit.glb) or aft round hull.
function wallX(y, z) {
  if (z < -1.25) { const c = (1.04 - y) / 1.04; return 0.98 * Math.sqrt(Math.max(0, 1 - c * c)); }
  const dy = y - 1.02; return Math.sqrt(Math.max(0, 0.9604 - dy * dy));
}

const parts = [];
function add(geo, hex) {
  const g = geo.index ? geo.toNonIndexed() : geo;
  if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
  const c = new THREE.Color(hex), n = g.attributes.position.count, arr = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { arr[i * 3] = c.r; arr[i * 3 + 1] = c.g; arr[i * 3 + 2] = c.b; }
  g.setAttribute('color', new THREE.BufferAttribute(arr, 3));
  parts.push(g);
}

// One side of a former: a flat web following the skin, 0.11 deep, with round lightening holes.
function former(side, z, pointAt, centre, a0, a1, depth = 0.11) {
  const N = 18, outer = [], inner = [];
  for (let i = 0; i <= N; i++) {
    const a = a0 + (a1 - a0) * i / N, p = pointAt(a);
    const d = new THREE.Vector2(p.x - centre.x, p.y - centre.y);
    const len = d.length();
    outer.push(p);
    inner.push(new THREE.Vector2(centre.x + d.x * (1 - depth / len), centre.y + d.y * (1 - depth / len)));
  }
  const shape = new THREE.Shape([...outer, ...inner.reverse()]);
  inner.reverse();
  let run = 0.09;
  for (let i = 1; i < N; i++) {
    run += outer[i].distanceTo(outer[i - 1]);
    if (run < 0.15 || i > N - 2) continue;
    run = 0;
    const h = outer[i].clone().lerp(inner[i], 0.5);
    shape.holes.push(new THREE.Path().absarc(h.x, h.y, depth * 0.29, 0, Math.PI * 2, true));
  }
  const g = new THREE.ExtrudeGeometry(shape, { depth: 0.008, bevelEnabled: false, curveSegments: 6 });
  if (side < 0) { g.scale(-1, 1, 1); }
  g.translate(0, 0, z);
  add(g, COL.green);
  // Flange along the inner edge (catches the light, reads as a real rib from a distance).
  const fl = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(inner.map((p) => new THREE.Vector3(p.x * side, p.y, z + 0.004))), 24, 0.01, 4, false);
  add(fl, COL.green);
}

function tube(points, r, hex, seg = 32, radial = 6) {
  add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points), seg, r, radial, false), hex);
}

// A run along the wall at height y, `inset` in from the skin, from z0 to z1; sag > 0 hangs between clips.
function wallRun(side, y, inset, z0, z1, sag = 0) {
  const pts = [], clip = 0.42;
  for (let z = z0; z <= z1 + 1e-6; z += clip / 2) {
    const mid = Math.round((z - z0) / (clip / 2)) % 2 === 1;
    const yy = y - (mid ? sag : 0);
    pts.push(new THREE.Vector3(side * (wallX(yy, z) - inset), yy, z));
  }
  return pts;
}

function box(w, h, d, x, y, z, hex, ry = 0) {
  const g = new THREE.BoxGeometry(w, h, d);
  if (ry) g.rotateY(ry);
  g.translate(x, y, z);
  add(g, hex);
}

function cyl(r, h, x, y, z, hex, rx = 0, rz = 0, seg = 10) {
  const g = new THREE.CylinderGeometry(r, r, h, seg);
  if (rx) g.rotateX(rx);
  if (rz) g.rotateZ(rz);
  g.translate(x, y, z);
  add(g, hex);
}

function build() {
  parts.length = 0;
  const tub = (a) => new THREE.Vector2(0.98 * Math.sin(a), 1.04 - 1.04 * Math.cos(a));
  const hull = (a) => new THREE.Vector2(0.98 * Math.sin(a), 1.02 - 0.98 * Math.cos(a));
  for (const s of [-1, 1]) {
    // Cockpit formers (floor to sill), on the ribs already in cockpit.glb.
    for (const z of [-2.82, -2.42, -1.98, -1.58]) former(s, z, tub, new THREE.Vector2(0, 1.04), 0.42, Math.PI / 2 - 0.02);
    // Aft fuselage formers (floor to roof), on lanc-inside's ring ribs.
    for (const z of [-0.92, -0.30, 0.32, 0.94, 1.56, 2.18]) former(s, z, hull, new THREE.Vector2(0, 1.02), 0.30, Math.PI - 0.12);

    // Pipe runs through the formers: hydraulics, oxygen, fuel (z -3.3 .. 2.3).
    tube(wallRun(s, 0.30, 0.05, -3.25, 2.3), 0.014, COL.black);
    tube(wallRun(s, 0.36, 0.05, -3.25, 2.3), 0.009, COL.metal);
    tube(wallRun(s, 0.86, 0.045, -2.95, 2.3), 0.011, s < 0 ? COL.black : COL.metal);
    tube(wallRun(s, 1.55, 0.06, -1.1, 2.3), 0.016, COL.metal);                     // roof pipe, aft only
    // Cable looms: three or four cables sagging between clips.
    for (let k = 0; k < 4; k++) {
      tube(wallRun(s, 0.62 + k * 0.014, 0.035 + (k % 2) * 0.012, -3.15, 2.3, 0.018 + k * 0.004), 0.0055, COL.cable, 40, 4);
    }
    for (let k = 0; k < 3; k++) {
      tube(wallRun(s, 1.32 + k * 0.016, 0.05, -1.15, 2.3, 0.025 + k * 0.006), 0.006, COL.cable, 30, 4);
    }
    // Yellow rails along the aft floor (ammunition feed / handrails), like the owner's photos.
    tube(wallRun(s, 0.52, 0.12, -1.05, 2.3), 0.013, COL.yellow, 40, 6);

    // Junction boxes and conduits on the cockpit walls below the sill.
    for (const [y, z, w, h] of [[0.74, -2.20, 0.14, 0.10], [0.42, -1.78, 0.08, 0.12]]) {
      const x = s * (wallX(y, z) - 0.07);
      box(0.05, h, w, x, y, z, COL.black, s * 0.25);
    }
  }

  // Roof hoop at the back of the cockpit (rebuilt: the curtain frames that shared it are cut away).
  const hoop = [];
  for (let i = 0; i <= 24; i++) {
    const u = -1 + 2 * i / 24, au = Math.abs(u), sg = Math.sign(u) || 1;
    if (au <= 0.6) { const k = au / 0.6; hoop.push(new THREE.Vector3(sg * 0.76 * Math.sin(k * Math.PI / 2), 1.66 + 0.28 * Math.cos(k * Math.PI / 2) ** 0.85, -1.25)); }
    else { const k = (au - 0.6) / 0.4; hoop.push(new THREE.Vector3(sg * (0.76 + 0.2 * k), 1.66 - 0.62 * k, -1.25)); }
  }
  tube(hoop, 0.022, COL.black, 48, 6);
  // Lower former where the curtain frames stood.
  for (const s of [-1, 1]) former(s, -1.27, (a) => new THREE.Vector2(0.98 * Math.sin(a), 1.04 - 1.04 * Math.cos(a)), new THREE.Vector2(0, 1.04), 0.42, Math.PI / 2 - 0.02);

  // Starboard grab rail beside the passage down to the nose.
  tube([[0.46, 0.0, -3.30], [0.46, 0.60, -3.30], [0.47, 0.72, -3.18], [0.47, 0.72, -2.98], [0.46, 0.60, -2.92], [0.46, 0.05, -2.92]]
    .map((p) => new THREE.Vector3(...p)), 0.012, COL.yellow, 40, 6);

  // (Pilot's oxygen regulator + intercom box: Meshy crew panel now, lanc-cockpit-props.js.)

  // Starboard behind the engineer: fire extinguisher in its clips, parachute stowage.
  cyl(0.042, 0.30, 0.84, 0.46, -1.80, COL.red, 0, 0, 12);
  cyl(0.016, 0.06, 0.84, 0.64, -1.80, COL.brass);
  box(0.04, 0.025, 0.10, 0.87, 0.40, -1.80, COL.black);
  box(0.04, 0.025, 0.10, 0.87, 0.54, -1.80, COL.black);
  box(0.30, 0.22, 0.38, 0.62, 0.11, -0.45, COL.canvas, 0.1);            // parachute pack stowage
  box(0.30, 0.22, 0.38, 0.62, 0.11, 0.05, COL.canvas, -0.06);

  // Aft: navigator's lamp, nav table edge lip, radio cabling (oxygen bottles + Gee are Meshy props now).

  // Starboard aft wall (owner: "this wall is totally empty"): Very cartridge rack, ammunition boxes beyond the
  // spar, a kit bag on a hook, a first-aid box, an axe on clips.
  {
    const x0 = wallX(1.0, -0.35) - 0.04;
    box(0.03, 0.30, 0.52, x0 + 0.01, 1.0, -0.35, COL.black);
    for (let r = 0; r < 3; r++) for (let c = 0; c < 8; c++) {
      cyl(0.018, 0.06, x0 - 0.035, 0.9 + r * 0.09, -0.56 + c * 0.06, r === 1 ? COL.red : COL.brass, 0, Math.PI / 2, 8);
    }
    for (const [x, y, z, ry] of [[0.52, 0.31, 1.62, 0.05], [0.52, 0.31, 1.95, -0.04], [0.5, 0.51, 1.78, 0.12]]) {
      box(0.30, 0.18, 0.28, x, y, z, ry ? COL.green : COL.black, ry);
      box(0.10, 0.02, 0.03, x, y + 0.10, z, COL.metal, ry);
    }
    box(0.14, 0.34, 0.26, wallX(1.15, 2.1) - 0.1, 1.05, 2.1, COL.canvas, 0.15);   // kit bag
    box(0.05, 0.16, 0.22, wallX(0.8, 1.25) - 0.04, 0.8, 1.25, COL.green);         // first-aid box
    cyl(0.012, 0.40, wallX(0.95, 0.15) - 0.04, 0.95, 0.15, COL.metal, 0, 0, 6);   // axe handle
    box(0.02, 0.07, 0.12, wallX(1.12, 0.15) - 0.04, 1.12, 0.19, COL.red);         // axe head
  }

  const merged = mergeGeometries(parts, false);
  parts.forEach((g) => g.dispose());
  parts.length = 0;

  // Fake lamp light: the navigator's red lamp tints what's near it.
  const pos = merged.attributes.position, col = merged.attributes.color, v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    const k = Math.max(0, 1 - v.distanceTo(NAV_LAMP) / 1.1) ** 2 * 2.2;
    col.setXYZ(i, col.getX(i) + k * 0.5, col.getY(i) + k * 0.05, col.getZ(i) + k * 0.03);
  }
  return merged;
}

export function create(ctx) {
  const geo = build();
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.62, metalness: 0.3, side: THREE.DoubleSide });
  const fm = ctx.inside?.mats?.fuselage;
  attachWear(mat, fm?.map, fm?.normalMap, { chip: 0.3, bump: 0.5, fill: 0.35 * (ctx.night?.fill ?? 1) });
  nightFill(ctx, mat, null, 0.35);
  const mesh = new THREE.Mesh(geo, attachFlashShader(mat, ctx, 'lanc_kit'));
  mesh.name = 'lancKit';
  mesh.receiveShadow = true;
  (ctx.inside?.forwardGroup || ctx.plane).add(mesh);
  if (!ctx.inside?.forwardGroup) mesh.visible = ctx.view !== 'rear';
  return { update() {} };
}

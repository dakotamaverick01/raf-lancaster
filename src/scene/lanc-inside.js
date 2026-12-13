// Stand-in Lancaster forward fuselage, nose blister, canopy, fittings, and 3-light rig.
// Sized to final cost: ~80k triangles in the forward inside, 3 physical 2K materials + canopy glass,
// <= 3 live lights in the entire scene, 1 shadow map (1024x1024).
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { attachFlashShader } from './flash.js';
import { buildRearSection } from './lanc-rear.js';
import { createCanopyMaterial } from './lanc-glass.js';
import { create as createCockpit } from './lanc-cockpit.js';

export const VIEWS = {
  cockpit: { x: 0.22, y: 1.36, z: -1.62, yaw: 0.14, pitch: 0.06, area: 'forward' },
  nose:    { x: 0.34, y: 0.36, z: -4.82, yaw: 0.12, pitch: -0.34, area: 'forward' },
  aft:     { x: 0.26, y: 1.40, z: 0.96,  yaw: 0.06, pitch: -0.06, area: 'forward' },
  rear:    { x: 0.0,  y: 1.14, z: 10.64, yaw: Math.PI, pitch: -0.14, area: 'rear' },
};

function loadPbrSet(loader, folder, repeatX, repeatY, tint, roughness, metalness, ctx) {
  const load = (file, srgb) => {
    const tex = loader.load(`assets/textures/${folder}/${file}`);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(repeatX, repeatY);
    tex.anisotropy = 4;
    if (srgb) tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  };
  const mat = new THREE.MeshPhysicalMaterial({
    color: tint,
    map: load('Color.jpg', true),
    normalMap: load('NormalGL.jpg', false),
    roughnessMap: load('Roughness.jpg', false),
    roughness,
    metalness,
    clearcoat: 0.06,
    clearcoatRoughness: 0.65,
    side: THREE.DoubleSide,
  });
  return attachFlashShader(mat, ctx, `lanc_${folder}`);
}

function prep(geo) {
  const g = geo.index ? geo.toNonIndexed() : geo;
  if (!g.attributes.normal) g.computeVertexNormals();
  if (!g.attributes.uv) {
    const n = g.attributes.position.count;
    g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
  }
  return g;
}

function addBox(list, w, h, d, x, y, z, rx = 0, ry = 0, rz = 0, sx = 2, sy = 2, sz = 2) {
  const g = new THREE.BoxGeometry(w, h, d, sx, sy, sz);
  if (rx) g.rotateX(rx);
  if (ry) g.rotateY(ry);
  if (rz) g.rotateZ(rz);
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

function buildForwardSection(mats) {
  const group = new THREE.Group();
  group.name = 'lancForward';

  const fuseGeos = [];
  const structGeos = [];
  const floorGeos = [];
  const glassGeos = [];
  const dialGeos = [];

  // 1. Aft fuselage shell & roof (z = -1.25 to +2.4) + nose tunnel (z = -5.1 to -3.5).
  // Cockpit section (z = -3.6 to -1.25) is now provided by assets/models/cockpit.glb (lanc-cockpit.js).
  const aftHull = new THREE.CylinderGeometry(0.98, 0.98, 3.65, 84, 68, true, -Math.PI * 0.50, Math.PI * 1.00);
  aftHull.scale(1.0, 1.0, 1.08);
  aftHull.rotateX(Math.PI / 2);
  aftHull.translate(0, 1.02, 0.575);
  fuseGeos.push(prep(aftHull));

  const aftRoof = new THREE.CylinderGeometry(0.98, 0.98, 3.65, 84, 68, true, Math.PI * 0.50, Math.PI * 1.00);
  aftRoof.scale(1.0, 1.0, 1.08);
  aftRoof.rotateX(Math.PI / 2);
  aftRoof.translate(0, 1.02, 0.575);
  fuseGeos.push(prep(aftRoof));

  // Forward nose tunnel shell tapering toward the perspex blister (z = -5.1 to -3.5).
  const noseHull = new THREE.CylinderGeometry(0.84, 0.96, 1.6, 68, 42, true, Math.PI * 0.25, Math.PI * 1.50);
  noseHull.rotateX(Math.PI / 2);
  noseHull.translate(0, 0.62, -4.3);
  fuseGeos.push(prep(noseHull));

  // Aft bulkhead at z = +2.38.
  addBox(fuseGeos, 1.92, 2.05, 0.08, 0, 1.02, 2.38, 0, 0, 0, 16, 16, 1);

  // 2. Aft structural ribs (z > -1.30), nose blister ribs, Mk XIV bombsight, nav & radio racks.
  for (let i = 0; i < 10; i++) {
    const z = -3.4 + i * 0.62;
    if (z <= -1.30) continue; // cockpit ribs live in cockpit.glb
    const rib = new THREE.TorusGeometry(0.95, 0.032, 12, 68, Math.PI * 1.9);
    rib.rotateZ(-Math.PI * 0.95);
    rib.translate(0, 1.02, z);
    structGeos.push(prep(rib));
  }

  // Nose blister metal ribs & Mk XIV bombsight stand-in (unchanged).
  for (const ang of [-0.7, 0, 0.7]) {
    const rib = new THREE.TorusGeometry(0.84, 0.02, 10, 36, Math.PI * 0.78);
    rib.rotateY(Math.PI / 2 + ang);
    rib.translate(0, 0.48, -5.05);
    structGeos.push(prep(rib));
  }
  addBox(structGeos, 0.24, 0.22, 0.26, -0.14, 0.02, -5.32, 0.2, 0, 0, 4, 4, 4);
  addCyl(structGeos, 0.03, 0.04, 0.28, 12, 4, false, -0.14, 0.18, -5.28, -0.35);

  // Navigator & wireless operator radio equipment racks (unchanged).
  addBox(structGeos, 0.36, 0.42, 0.65, -0.78, 0.98, 0.65, 0, 0, 0, 4, 5, 6);
  addBox(structGeos, 0.28, 0.30, 0.42, -0.76, 0.92, -0.60, 0, 0, 0, 4, 4, 4);

  // 3. Aft floor (z = -1.25 to +2.45), nose step-down floor, main spar step, nav/radio desks, cushion.
  addBox(floorGeos, 1.72, 0.08, 3.70, 0, -0.04, 0.60, 0, 0, 0, 14, 2, 24);
  addBox(floorGeos, 1.38, 0.08, 2.2, 0, -0.34, -4.55, 0, 0, 0, 12, 2, 18);
  addBox(floorGeos, 1.66, 0.42, 0.28, 0, 0.18, 1.28, 0, 0, 0, 12, 5, 4);   // iconic Lancaster main spar step
  addBox(floorGeos, 0.62, 0.06, 1.15, -0.62, 0.72, -0.58, 0, 0, 0, 8, 2, 12); // nav table
  addBox(floorGeos, 0.56, 0.06, 0.95, -0.64, 0.72, 0.65, 0, 0, 0, 6, 2, 10);  // wireless desk
  addBox(floorGeos, 0.68, 0.10, 1.25, -0.14, -0.24, -4.55, 0, 0, 0, 8, 2, 12); // bomb aimer's prone cushion

  // 4. Nose blister dome (unchanged; canopy glazing now lives in cockpit.glb with shared material).
  const blisterDome = new THREE.SphereGeometry(0.84, 48, 32, 0, Math.PI * 2, 0, Math.PI * 0.52);
  blisterDome.rotateX(-Math.PI / 2);
  const bPos = blisterDome.attributes.position, bUv = blisterDome.attributes.uv;
  for (let i = 0; i < bPos.count; i++) {
    bUv.setXY(i, 0.5 + bPos.getX(i) / 1.72, 0.5 + bPos.getY(i) / 1.72);
  }
  blisterDome.translate(0, 0.46, -5.08);
  glassGeos.push(prep(blisterDome));

  // 5. Aft wireless operator radio dial (cockpit dials now live in cockpit.glb).
  addBox(dialGeos, 0.02, 0.10, 0.18, -0.59, 0.95, 0.65, 0, 0, 0, 1, 1, 1);

  const addMerged = (geos, mat, name, cast) => {
    const merged = mergeGeometries(geos, false);
    for (const g of geos) g.dispose();
    const mesh = new THREE.Mesh(merged, mat);
    mesh.name = name;
    mesh.castShadow = cast;
    mesh.receiveShadow = !mat.transparent && mat !== mats.dial;
    group.add(mesh);
  };

  addMerged(fuseGeos, mats.fuselage, 'forwardFuselage', false);
  addMerged(structGeos, mats.structure, 'forwardStructure', false);
  addMerged(floorGeos, mats.floor, 'forwardFloor', false);
  addMerged(glassGeos, mats.canopy, 'forwardCanopy', false);
  addMerged(dialGeos, mats.dial, 'instrumentDials', false);

  return group;
}

export function create(ctx) {
  const loader = new THREE.TextureLoader();

  // Physical materials for nose/aft/rear + shared lightweight edge-frosted canopy glass + radio dial.
  const mats = {
    fuselage: loadPbrSet(loader, 'PaintedMetal014', 4, 4, 0x3b443b, 0.88, 0.18, ctx),
    structure: loadPbrSet(loader, 'Metal016', 3, 3, 0x363b40, 0.68, 0.55, ctx),
    floor: loadPbrSet(loader, 'DiamondPlate003', 4, 6, 0x2f3133, 0.78, 0.35, ctx),
    canopy: createCanopyMaterial(ctx),
    dial: new THREE.MeshBasicMaterial({ color: 0x52e870 }),
  };

  const forwardGroup = buildForwardSection(mats);
  const rearGroup = buildRearSection(mats);
  ctx.plane.add(forwardGroup, rearGroup);

  const isRear = ctx.view === 'rear';
  forwardGroup.visible = !isRear;
  rearGroup.visible = isRear;

  // Load real baked Blender cockpit (cockpit.glb) sharing mats.canopy.
  const cockpitMod = createCockpit(ctx, mats.canopy);

  // Hard limit: EXACTLY 3 live lights in the whole scene, 1 shadow map (1024x1024).
  // 1. Moonlight (DirectionalLight, casts the single 1024^2 shadow map).
  const moon = new THREE.DirectionalLight(0x8fb0e0, 1.45);
  moon.name = 'moonLight';
  moon.castShadow = true;
  moon.shadow.mapSize.set(1024, 1024);
  moon.shadow.radius = 2.0;
  moon.shadow.bias = -0.0004;
  moon.shadow.normalBias = 0.006;
  moon.shadow.camera.layers.enable(1);   // shadow layer for crew farMesh
  Object.assign(moon.shadow.camera, { left: -4.2, right: 4.2, top: 3.2, bottom: -3.2, near: 0.5, far: 16 });
  if (isRear) {
    moon.position.set(4.5, 5.5, 13.5);
    moon.target.position.set(0, 0.9, 10.2);
  } else {
    moon.position.set(4.8, 5.6, -4.2);
    moon.target.position.set(0, 0.7, -2.4);
  }

  // 2. Instrument glow (PointLight, subtle green UV in cockpit, warm amber in rear, no shadow).
  const instGlow = new THREE.PointLight(isRear ? 0xe8a038 : 0x38d860, isRear ? 0.9 : 0.4, 1.6, 2.0);   // cockpit: tighter, so dials pool light instead of flooding
  instGlow.name = 'instrumentGlow';
  instGlow.position.set(isRear ? 0.0 : -0.14, isRear ? 0.85 : 0.96, isRear ? 10.05 : -3.02);

  // 3. Dim red/amber cockpit lamp (PointLight, no shadow).
  const cockpitLamp = new THREE.PointLight(0xe04824, isRear ? 1.4 : 1.5, 5.5, 1.7);
  cockpitLamp.name = 'cockpitLamp';
  cockpitLamp.position.set(isRear ? 0.0 : 0.05, isRear ? 1.52 : 1.72, isRear ? 9.95 : -1.45);

  ctx.plane.add(moon, moon.target, instGlow, cockpitLamp);
  ctx.scene.fog = new THREE.FogExp2(0x04070e, 0.025);
  ctx.scene.background = new THREE.Color(0x03050a);

  ctx.inside = { forwardGroup, rearGroup, mats, lights: [moon, instGlow, cockpitLamp], moon, cockpitMod };

  return {
    update(dt, t) {
      // Subtle electrical tremor on the dim cockpit lamp.
      cockpitLamp.intensity = 2.3 + Math.sin(t * 7.3) * 0.08 + Math.sin(t * 17.1) * 0.05;
    },
  };
}

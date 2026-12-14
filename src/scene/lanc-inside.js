// Stand-in Lancaster forward fuselage, nose blister, canopy, fittings, and 3-light rig.
// Sized to final cost: ~80k triangles in the forward inside, 3 physical 2K materials + canopy glass,
// <= 3 live lights in the entire scene, 1 shadow map (1024x1024).
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { attachFlashShader } from './flash.js';
import { nightFill, refill } from './night.js';
import { buildRearSection } from './lanc-rear.js';
import { createCanopyMaterial } from './lanc-glass.js';
import { create as createCockpit } from './lanc-cockpit.js';

export const VIEWS = {
  cockpit: { x: 0.22, y: 1.36, z: -1.62, yaw: 0.14, pitch: 0.06, area: 'forward' },
  nose:    { x: 0.10, y: 0.30, z: -4.28, yaw: 0.07, pitch: -0.20, area: 'forward' },
  aft:     { x: 0.26, y: 1.40, z: 0.96,  yaw: 0.06, pitch: -0.06, area: 'forward' },
  rear:    { x: 0.0,  y: 1.17, z: 10.64, yaw: Math.PI, pitch: -0.16, area: 'rear' },
};

// Night lighting per view (lighting pass, 14 Dec). fill scales every "night fill" self-glow (the baked
// walls lit themselves evenly for inspecting details); flash scales how hard flak, fires and searchlights
// light the inside; the 3 live lights stay 3 but move per view so each pool falls where the eye is.
// ?lit = the old even inspection light. Costs nothing: same lights, same draws, only numbers.
const LIT = { fill: 1, flash: 1, moon: 1.45, wrap: 0.22 };
export const NIGHT = {
  cockpit: { fill: 0.7, flash: 1.45, moon: 1.2 },
  nose:    { fill: 0.25, flash: 1.8, wrap: 0.06, moon: 0.7,
    glow: [0xe8a038, 0.5, 1.2, [0.10, 0.20, -4.55]],     // sight lamp pooling on the bombsight head
    lamp: [0xe04824, 0.9, 2.2, [-0.25, 0.55, -3.95]] },  // dim red lamp behind the aimer's shoulder
  aft:     { fill: 0.1, flash: 2.0, wrap: 0.06, moon: 0.4,
    glow: [0xe8a038, 0.7, 1.3, [-0.72, 1.32, 0.62]],     // warm dial glow on the wireless set
    lamp: [0xe0602a, 0.9, 1.25, [-0.50, 1.25, -0.62]] },  // the navigator's angle lamp over his table
  rear:    { fill: 0.55, flash: 1.6, moon: 1.1 },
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
    // Night fill (Claude, 13 Dec): the skin read as black void between the ribs on the phone.
    emissive: tint,
    emissiveIntensity: 0.45 * (ctx.night?.fill ?? 1),
  });
  mat.emissiveMap = mat.map;
  nightFill(ctx, mat, 0.45);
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
  const aftHull = new THREE.CylinderGeometry(0.98, 0.98, 3.65, 48, 6, true, -Math.PI * 0.50, Math.PI * 1.00);
  aftHull.scale(1.0, 1.0, 1.08);
  aftHull.rotateX(Math.PI / 2);
  aftHull.translate(0, 1.02, 0.575);
  fuseGeos.push(prep(aftHull));

  const aftRoof = new THREE.CylinderGeometry(0.98, 0.98, 3.65, 48, 6, true, Math.PI * 0.50, Math.PI * 1.00);
  aftRoof.scale(1.0, 1.0, 1.08);
  aftRoof.rotateX(Math.PI / 2);
  aftRoof.translate(0, 1.02, 0.575);
  fuseGeos.push(prep(aftRoof));

  // Nose section lives in nose.glb (lanc-nose.js, NEON-009).

  // Aft bulkhead at z = +2.38.
  addBox(fuseGeos, 1.92, 2.05, 0.08, 0, 1.02, 2.38, 0, 0, 0, 16, 16, 1);

  // 2. Aft structural ribs (z > -1.30), nose blister ribs, Mk XIV bombsight, nav & radio racks.
  for (let i = 0; i < 10; i++) {
    const z = -3.4 + i * 0.62;
    if (z <= -1.30) continue; // cockpit ribs live in cockpit.glb
    const rib = new THREE.TorusGeometry(0.95, 0.032, 6, 40, Math.PI * 1.9)   // review 14 Dec: was 12 x 68, mostly hidden by aft-fuselage.glb;
    rib.rotateZ(-Math.PI * 0.95);
    rib.translate(0, 1.02, z);
    structGeos.push(prep(rib));
  }

  // Navigator's table and the radio stack are Meshy props now (lanc-cockpit-props.js).

  // 3. Aft floor (z = -1.25 to +2.45), nose step-down floor, main spar step, nav/radio desks, cushion.
  addBox(floorGeos, 1.72, 0.08, 3.70, 0, -0.04, 0.60, 0, 0, 0, 14, 2, 24);
  // Main spar step: now in aft-fuselage.glb (lanc-aft.js, NEON-010).
  addBox(floorGeos, 0.56, 0.06, 0.95, -0.64, 0.72, 0.65, 0, 0, 0, 6, 2, 10);  // wireless desk

  // 5. (radio dial now on the Meshy radio stack)
  addBox(dialGeos, 0.001, 0.001, 0.001, 0, -5, 0, 0, 0, 0, 1, 1, 1);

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
  if (glassGeos.length) addMerged(glassGeos, mats.canopy, 'forwardCanopy', false);
  addMerged(dialGeos, mats.dial, 'instrumentDials', false);

  return group;
}

// Seat lighting: night fill, flash gain, where the 3 live lights sit, which half of the aircraft is drawn.
// Called once at load and again by the director at every cut (S4). Numbers only: no new lights or draws.
export function applyView(ctx, view) {
  const ins = ctx.inside;
  ctx.view = view;
  ctx.night = ins.isLit ? { ...LIT } : { ...LIT, ...(NIGHT[view] || {}) };
  if (Number.isFinite(ins.qFill)) ctx.night.fill = ins.qFill;
  if (ctx.flashUniforms) { ctx.flashUniforms.uFlashGain.value = ctx.night.flash; ctx.flashUniforms.uFlashWrap.value = ctx.night.wrap; }
  refill(ctx);
  const isRear = view === 'rear';
  ins.forwardGroup.visible = !isRear;
  ins.rearGroup.visible = isRear;
  for (const g of [ctx.cockpit?.group, ctx.nose?.group]) if (g) g.visible = !isRear;
  const { moon, instGlow, cockpitLamp } = ins;
  moon.intensity = ctx.night.moon;
  if (isRear) { moon.position.set(4.5, 5.5, 13.5); moon.target.position.set(0, 0.9, 10.2); }
  else { moon.position.set(4.8, 5.6, -4.2); moon.target.position.set(0, 0.7, -2.4); }
  // 2. Instrument glow (subtle green UV in cockpit, warm amber in rear). 3. Dim red/amber cockpit lamp.
  instGlow.color.setHex(isRear ? 0xe8a038 : 0x38d860); instGlow.intensity = isRear ? 0.9 : 0.4;
  instGlow.distance = 1.6; instGlow.decay = 2.0;
  instGlow.position.set(isRear ? 0.0 : -0.14, isRear ? 0.85 : 0.96, isRear ? 10.05 : -3.02);
  cockpitLamp.color.setHex(0xe04824); cockpitLamp.intensity = isRear ? 1.4 : 1.5;
  cockpitLamp.distance = 5.5; cockpitLamp.decay = 1.7;
  cockpitLamp.position.set(isRear ? 0.0 : 0.05, isRear ? 1.52 : 1.72, isRear ? 9.95 : -1.45);
  // Dark views move the two small lights to where the eye is (still 3 lights in all).
  for (const [light, spec] of [[instGlow, ctx.night.glow], [cockpitLamp, ctx.night.lamp]]) {
    if (!spec) continue;
    light.color.setHex(spec[0]); light.intensity = spec[1]; light.distance = spec[2]; light.decay = 2.0;
    light.position.set(...spec[3]);
  }
  ins.lampBase = ctx.night.lamp ? ctx.night.lamp[1] : 2.3;
}

export function create(ctx) {
  const q = new URLSearchParams(location.search);
  const isLit = q.has('lit');
  const qFill = parseFloat(q.get('fill'));   // review: ?fill=0.3 tries a lighter/darker cabin
  ctx.night = isLit ? { ...LIT } : { ...LIT, ...(NIGHT[ctx.view] || {}) };
  if (Number.isFinite(qFill)) ctx.night.fill = qFill;
  const loader = new THREE.TextureLoader();

  // Physical materials for nose/aft/rear + shared lightweight edge-frosted canopy glass + radio dial.
  const mats = {
    fuselage: loadPbrSet(loader, 'PaintedMetal014', 4, 4, 0x46553f, 0.88, 0.18, ctx),
    structure: loadPbrSet(loader, 'Metal016', 3, 3, 0x414c3c, 0.68, 0.55, ctx),
    floor: loadPbrSet(loader, 'DiamondPlate003', 4, 6, 0x2f3133, 0.78, 0.35, ctx),
    canopy: createCanopyMaterial(ctx),
    dial: new THREE.MeshBasicMaterial({ color: 0x52e870 }),
  };

  const forwardGroup = buildForwardSection(mats);
  const rearGroup = buildRearSection(mats, ctx);
  ctx.plane.add(forwardGroup, rearGroup);

  // Load real baked Blender cockpit (cockpit.glb) sharing mats.canopy.
  const cockpitMod = createCockpit(ctx, mats.canopy);

  // Hard limit: EXACTLY 3 live lights in the whole scene, 1 shadow map (1024x1024).
  // 1. Moonlight (DirectionalLight, casts the single 1024^2 shadow map).
  const moon = new THREE.DirectionalLight(0x8fb0e0, 1);
  moon.name = 'moonLight';
  moon.castShadow = true;
  moon.shadow.mapSize.set(1024, 1024);
  moon.shadow.radius = 2.0;
  moon.shadow.bias = -0.0004;
  moon.shadow.normalBias = 0.006;
  moon.shadow.camera.layers.enable(1);   // shadow layer for crew farMesh
  Object.assign(moon.shadow.camera, { left: -4.2, right: 4.2, top: 3.2, bottom: -3.2, near: 0.5, far: 16 });
  const instGlow = new THREE.PointLight(0x38d860, 0.4, 1.6, 2.0);
  instGlow.name = 'instrumentGlow';
  const cockpitLamp = new THREE.PointLight(0xe04824, 1.5, 5.5, 1.7);
  cockpitLamp.name = 'cockpitLamp';
  ctx.plane.add(moon, moon.target, instGlow, cockpitLamp);
  ctx.scene.fog = new THREE.FogExp2(0x04070e, 0.025);
  ctx.scene.background = new THREE.Color(0x03050a);

  ctx.inside = { forwardGroup, rearGroup, mats, lights: [moon, instGlow, cockpitLamp], moon, instGlow, cockpitLamp,
    cockpitMod, isLit, qFill, lampBase: 2.3 };
  applyView(ctx, ctx.view);

  return {
    update(dt, t) {
      // Subtle electrical tremor on the dim cockpit lamp.
      cockpitLamp.intensity = ctx.inside.lampBase + Math.sin(t * 7.3) * 0.08 + Math.sin(t * 17.1) * 0.05;
    },
  };
}

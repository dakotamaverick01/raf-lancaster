"""
Headless Blender 4.0 script for NEON-006 / NEON-006b: Frazer-Nash FN20 rear turret,
four slim .303 Browning Mk II machine guns (lower-left & lower-right pairs with
receivers, cocking handles, brass ammunition belts), gunner's seat, GM2 reflector
sight, twin control handles, frosted perspex cupola with open 30x40 cm clear-vision
cut-out (ice-crusted rim), and dark matt-camo Lancaster tail section (aft fuselage,
horizontal tailplane, tall elliptical twin fins & rudders).

All geometry is built in Three.js scene coordinates (+X starboard, +Y up,
+Z aft) and converted to Blender Z-up via T(x, y, z) = (x, -z, y) so glTF
export (export_yup=True) lands directly on VIEWS.rear in src/scene/lanc-inside.js:
    VIEWS.rear = { x: 0.0, y: 1.14, z: 10.64, yaw: PI, pitch: -0.14 }

Mock-up renders (NEON-006b):
  - 50 deg vertical FOV, 2.16:1 aspect (1688x780, sideways iPhone, ~91 deg horizontal)
  - True night sky (near-black navy + stars, zero dusk/sunset horizon band)
  - Lighting strictly from below & behind (burning city fire glow, far searchlights,
    one distant flak flash); dark matt turret & camo tailplane/fin (never white)
  - Outputs: review/NEON-006/mock-rear-2.jpg & review/NEON-006/mock-rear-side-2.jpg

Run from repo root:
    blender --background --python tools/blender/rear_turret.py
"""

import math
import os

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# Paths & settings
# ---------------------------------------------------------------------------
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_MODELS_DIR = os.path.join(REPO_ROOT, "assets", "models")
OUT_REVIEW_DIR = os.path.join(REPO_ROOT, "review", "NEON-006")
OUT_GLB = os.path.join(OUT_MODELS_DIR, "rear-turret.glb")
OUT_ATLAS = os.path.join(OUT_MODELS_DIR, "rear-turret-atlas.jpg")
OUT_FROST = os.path.join(OUT_MODELS_DIR, "rear-turret-frost.png")
OUT_MOCK_REAR = os.path.join(OUT_REVIEW_DIR, "mock-rear-2.jpg")
OUT_MOCK_SIDE = os.path.join(OUT_REVIEW_DIR, "mock-rear-side-2.jpg")

ATLAS_RES = int(os.environ.get("TURRET_ATLAS_RES", "2048"))
BAKE_SAMPLES = int(os.environ.get("TURRET_BAKE_SAMPLES", "12"))
RENDER_SAMPLES = int(os.environ.get("TURRET_RENDER_SAMPLES", "64"))
RENDER_W = int(os.environ.get("TURRET_RENDER_W", "1688"))
RENDER_H = int(os.environ.get("TURRET_RENDER_H", "780"))

# Turret center in Three.js coordinates (+X starboard, +Y up, +Z aft)
TX, TY, TZ = 0.0, 1.02, 10.65
EYE = (0.0, 1.14, 10.64)


# ---------------------------------------------------------------------------
# Coordinate conversion: Three.js (x, y, z) -> Blender (x, -z, y)
# ---------------------------------------------------------------------------
def T(x, y, z):
    return Vector((x, -z, y))


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------------------
# Procedural bmesh helpers (all inputs in Three.js coordinates)
# ---------------------------------------------------------------------------
_P_3JS_TO_BL = Matrix((
    (1, 0, 0, 0),
    (0, 0, -1, 0),
    (0, 1, 0, 0),
    (0, 0, 0, 1),
))
_P_INV = _P_3JS_TO_BL.inverted()


def add_box(bm, cx, cy, cz, sx, sy, sz, rx=0.0, ry=0.0, rz=0.0, mat_idx=0):
    m_scale = Matrix.Diagonal((sx, sz, sy, 1.0))
    r3 = Euler((rx, ry, rz), "XYZ").to_matrix().to_4x4()
    rb = _P_3JS_TO_BL @ r3 @ _P_INV
    mat = Matrix.Translation(T(cx, cy, cz)) @ rb @ m_scale
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx
            f.smooth = False
    return res["verts"]


def add_cylinder(bm, p0, p1, r0, r1=None, segs=14, cap=True, mat_idx=0, smooth=True):
    if r1 is None:
        r1 = r0
    v0 = T(*p0)
    v1 = T(*p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-6:
        return []
    mid = (v0 + v1) * 0.5
    quat = Vector((0, 0, 1)).rotation_difference(dv.normalized())
    mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap,
        cap_tris=False,
        segments=segs,
        radius1=r0,
        radius2=r1,
        depth=length,
        matrix=mat,
    )
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx
            f.smooth = smooth
    return res["verts"]


def add_tube_path(bm, pts_3js, radius, segs=10, closed=False, mat_idx=0, smooth=True):
    bpts = [T(*p) for p in pts_3js]
    n = len(bpts)
    if n < 2:
        return
    rings = []
    for i in range(n):
        if i == 0:
            tang = (bpts[1] - bpts[0]).normalized()
        elif i == n - 1:
            tang = (bpts[-1] - bpts[-2]).normalized()
        else:
            tang = ((bpts[i + 1] - bpts[i]).normalized() + (bpts[i] - bpts[i - 1]).normalized()).normalized()
        if tang.length < 1e-6:
            tang = Vector((0, 0, 1))
        ref = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
        u = tang.cross(ref).normalized()
        v = tang.cross(u).normalized()
        ring = [
            bm.verts.new(bpts[i] + (u * math.cos(2.0 * math.pi * s / segs) + v * math.sin(2.0 * math.pi * s / segs)) * radius)
            for s in range(segs)
        ]
        rings.append(ring)

    count = n if closed else n - 1
    for i in range(count):
        rA, rB = rings[i], rings[(i + 1) % n]
        for s in range(segs):
            sn = (s + 1) % segs
            try:
                f = bm.faces.new((rA[s], rA[sn], rB[sn], rB[s]))
                f.material_index = mat_idx
                f.smooth = smooth
            except ValueError:
                pass


def add_rect_tube_path(bm, pts_3js, w, h, closed=False, mat_idx=0):
    bpts = [T(*p) for p in pts_3js]
    n = len(bpts)
    if n < 2:
        return
    rings = []
    hw, hh = w * 0.5, h * 0.5
    corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    for i in range(n):
        if i == 0:
            tang = (bpts[1] - bpts[0]).normalized()
        elif i == n - 1:
            tang = (bpts[-1] - bpts[-2]).normalized()
        else:
            tang = ((bpts[i + 1] - bpts[i]).normalized() + (bpts[i] - bpts[i - 1]).normalized()).normalized()
        ref = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
        u = tang.cross(ref).normalized()
        v = tang.cross(u).normalized()
        rings.append([bm.verts.new(bpts[i] + u * cx + v * cy) for (cx, cy) in corners])

    count = n if closed else n - 1
    for i in range(count):
        rA, rB = rings[i], rings[(i + 1) % n]
        for s in range(4):
            sn = (s + 1) % 4
            try:
                f = bm.faces.new((rA[s], rA[sn], rB[sn], rB[s]))
                f.material_index = mat_idx
                f.smooth = False
            except ValueError:
                pass


def cupola_pt(theta, y, r_offset=0.0):
    """Point on the cramped FN20 cupola surface in Three.js coordinates.
    theta=0 is straight aft (+Z); theta>0 is starboard (+X, left when facing aft).
    """
    if y <= 1.32:
        t = max(0.0, min(1.0, (y - 0.62) / (1.32 - 0.62)))
        r = 0.505 - 0.025 * t
    else:
        u = max(0.0, min(1.0, (y - 1.32) / (1.60 - 1.32)))
        r = 0.480 * math.sqrt(max(0.0, 1.0 - u * u))
    r = max(0.004, r + r_offset)
    return (TX + math.sin(theta) * r, y, TZ + math.cos(theta) * r)


# ---------------------------------------------------------------------------
# Material palette for baking into the single 2K colour atlas
# Matt black / dark grey interior & dark matt exterior camo (never shiny/white!)
# ---------------------------------------------------------------------------
MAT_DEFS = [
    # 0: Matt Dark Charcoal / Night-Blackened Interior Frame (FN20 internal ribs)
    ("InteriorMatt", (0.042, 0.048, 0.044, 1.0), 0.88, 0.12),
    # 1: Dark Parkerized Gunmetal (.303 Browning receivers & barrels)
    ("Gunmetal", (0.036, 0.039, 0.044, 1.0), 0.52, 0.68),
    # 2: Matt Black Hardware (sight body, control column, switches, slot rails)
    ("MattBlack", (0.020, 0.022, 0.025, 1.0), 0.82, 0.20),
    # 3: Worn Steel / Aluminium Chutes (feed tracks, cocking handles, bolts)
    ("WornSteel", (0.135, 0.140, 0.148, 1.0), 0.54, 0.62),
    # 4: Brass (.303 cartridge cases in ammo belts, triggers)
    ("Brass", (0.48, 0.35, 0.12, 1.0), 0.42, 0.80),
    # 5: Dark Seat Leather / Canvas
    ("Leather", (0.075, 0.048, 0.032, 1.0), 0.88, 0.02),
    # 6: Exterior Matt Night Black (underside fuselage, lower tailplane/fins)
    ("NightBlack", (0.016, 0.017, 0.020, 1.0), 0.95, 0.02),
    # 7: Exterior Dark Matt Green/Earth Camo (upper fuselage, tailplane & oval fins)
    ("CamoUpper", (0.036, 0.042, 0.028, 1.0), 0.94, 0.02),
    # 8: Muted Wartime RAF Fin Flash Red (very dark matt)
    ("FinRed", (0.14, 0.030, 0.025, 1.0), 0.92, 0.02),
    # 9: Muted Wartime RAF Fin Flash Blue (very dark matt)
    ("FinBlue", (0.025, 0.040, 0.095, 1.0), 0.92, 0.02),
    # 10: Black Rubber (draught strips, grips, oxygen hose)
    ("Rubber", (0.015, 0.015, 0.017, 1.0), 0.94, 0.0),
]


def create_bake_materials():
    mats = []
    for name, col, rough, metal in MAT_DEFS:
        m = bpy.data.materials.new(name=name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal

        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 24.0
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (col[0] * 0.78, col[1] * 0.78, col[2] * 0.78, 1.0)
        ramp.color_ramp.elements[1].position = 0.78
        ramp.color_ramp.elements[1].color = (min(1.0, col[0] * 1.22), min(1.0, col[1] * 1.22), min(1.0, col[2] * 1.22), 1.0)

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.25
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 0.65

        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
        nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        mats.append(m)
    return mats


# ---------------------------------------------------------------------------
# Build Opaque FN20 Turret + Tail Section Geometry
# ---------------------------------------------------------------------------
def build_browning_303(bm, gx, gy, gz_breech, side_sign, pitch_rad=-0.06, is_outer=False):
    """Build one slim .303 Browning Mk II machine gun with receiver, cocking handle,
    visible brass ammunition belt, perforated cooling jacket, slim barrel & muzzle."""
    cp = math.cos(pitch_rad)
    sp = math.sin(pitch_rad)

    def G(lx, ly, lz):
        return (
            gx + lx,
            gy + ly * cp + lz * sp,
            gz_breech - ly * sp + lz * cp,
        )

    # 1. Slim rectangular receiver body: 4.8 cm wide x 6.0 cm tall x 27 cm long
    rc = G(0.0, 0.0, 0.135)
    add_box(bm, rc[0], rc[1], rc[2], 0.048, 0.060, 0.27, rx=-pitch_rad, mat_idx=1)
    # Raised top cover plate + hinged latch detail
    tc = G(0.0, 0.033, 0.135)
    add_box(bm, tc[0], tc[1], tc[2], 0.040, 0.008, 0.245, rx=-pitch_rad, mat_idx=1)
    latch = G(0.0, 0.039, 0.035)
    add_box(bm, latch[0], latch[1], latch[2], 0.022, 0.008, 0.030, rx=-pitch_rad, mat_idx=3)
    # Rear backplate + buffer cap + twin spade-style grip/buffer ears
    bp = G(0.0, 0.0, -0.007)
    add_box(bm, bp[0], bp[1], bp[2], 0.044, 0.056, 0.015, rx=-pitch_rad, mat_idx=2)
    add_cylinder(bm, G(0.0, -0.005, -0.012), G(0.0, -0.005, -0.040), 0.010, 0.008, segs=10, mat_idx=3)

    # Cocking handle sticking out cleanly on inboard/top side so it reads clearly in silhouette!
    ch_side = -side_sign if not is_outer else side_sign
    add_cylinder(bm, G(ch_side * 0.024, 0.012, 0.085), G(ch_side * 0.052, 0.016, 0.080), 0.0045, 0.0045, segs=8, mat_idx=3)
    add_cylinder(bm, G(ch_side * 0.050, 0.006, 0.080), G(ch_side * 0.050, 0.026, 0.080), 0.0075, 0.0075, segs=8, mat_idx=3)

    # Feedway throat block + visible curved belt of brass .303 cartridges entering receiver!
    fw = G(side_sign * 0.028, 0.005, 0.165)
    add_box(bm, fw[0], fw[1], fw[2], 0.018, 0.032, 0.068, rx=-pitch_rad, mat_idx=3)
    # 6 individual brass .303 cartridges draping out/down into the ammo feed chute
    for k in range(6):
        dx = side_sign * (0.034 + k * 0.009)
        dy = 0.006 - (k * k) * 0.0042
        dz = 0.165 - k * 0.003
        # Cartridge case (brass) + pointed bullet tip (copper/brass)
        add_cylinder(bm, G(dx, dy, dz - 0.026), G(dx, dy, dz + 0.026), 0.0042, 0.0036, segs=8, mat_idx=4)
        # Disintegrating steel link clip
        lk = G(dx, dy, dz - 0.004)
        add_box(bm, lk[0], lk[1], lk[2], 0.006, 0.009, 0.016, rx=-pitch_rad, mat_idx=2)

    # 2. Barrel trunnion collar
    add_cylinder(bm, G(0.0, 0.004, 0.268), G(0.0, 0.004, 0.335), 0.019, 0.0165, segs=12, mat_idx=1)

    # 3. Slim perforated barrel cooling jacket (2.9 cm diameter, 39 cm long)
    add_cylinder(bm, G(0.0, 0.004, 0.330), G(0.0, 0.004, 0.720), 0.0145, 0.0140, segs=14, mat_idx=1)
    # Stiffening/vent bands along jacket
    for z_ring in (0.38, 0.44, 0.50, 0.56, 0.62, 0.68):
        add_cylinder(bm, G(0.0, 0.004, z_ring - 0.009), G(0.0, 0.004, z_ring + 0.009), 0.0154, 0.0154, segs=12, mat_idx=2)

    # 4. Slim exposed .303 barrel protruding past jacket (1.6 cm diameter!)
    add_cylinder(bm, G(0.0, 0.004, 0.718), G(0.0, 0.004, 1.020), 0.0080, 0.0075, segs=12, mat_idx=1)

    # 5. Conical flash eliminator at muzzle tip
    add_cylinder(bm, G(0.0, 0.004, 1.005), G(0.0, 0.004, 1.078), 0.0088, 0.0128, segs=12, mat_idx=1)


def build_tail_fin(bm, side):
    """Tall oval Lancaster vertical fin & rudder at x = side * 4.25, z = 9.48."""
    fx = side * 4.25
    n_u = 36
    zc, yc = 9.48, 1.24
    az, ay = 1.02, 1.38  # tall oval Lancaster fin silhouette

    ring_in = []
    ring_out = []
    center_in = bm.verts.new(T(fx - side * 0.068, yc, zc - 0.14))
    center_out = bm.verts.new(T(fx + side * 0.068, yc, zc - 0.14))

    for i in range(n_u):
        ang = 2.0 * math.pi * i / n_u
        ca, sa = math.cos(ang), math.sin(ang)
        z = zc + az * ca
        y = yc + ay * (math.copysign(abs(sa) ** 0.88, sa))
        edge_t = 0.014 if ca < 0 else 0.007
        ring_in.append(bm.verts.new(T(fx - side * edge_t, y, z)))
        ring_out.append(bm.verts.new(T(fx + side * edge_t, y, z)))

    for i in range(n_u):
        inext = (i + 1) % n_u
        ang_mid = 2.0 * math.pi * (i + 0.5) / n_u
        y_mid = yc + ay * math.sin(ang_mid)
        z_mid = zc + az * math.cos(ang_mid)
        if 0.88 < y_mid < 1.54 and 8.68 < z_mid < 9.06:
            m_idx = 8  # dark muted red fin flash
        elif 0.88 < y_mid < 1.54 and 9.06 <= z_mid < 9.42:
            m_idx = 9  # dark muted blue fin flash
        elif y_mid < 0.72:
            m_idx = 6  # matt night black lower
        else:
            m_idx = 7  # dark matt camo upper

        try:
            f1 = bm.faces.new((center_in, ring_in[i], ring_in[inext]))
            f1.material_index = m_idx
            f1.smooth = True
            f2 = bm.faces.new((center_out, ring_out[inext], ring_out[i]))
            f2.material_index = m_idx
            f2.smooth = True
            f3 = bm.faces.new((ring_in[i], ring_out[i], ring_out[inext], ring_in[inext]))
            f3.material_index = m_idx
            f3.smooth = True
        except ValueError:
            pass

    # Rudder hinge line & trim tab on inboard face
    add_cylinder(bm, (fx - side * 0.052, 0.10, 9.84), (fx - side * 0.052, 2.38, 9.84), 0.012, 0.012, segs=8, mat_idx=6)
    add_box(bm, fx - side * 0.045, 1.04, 10.30, 0.022, 0.44, 0.12, mat_idx=6)


def build_opaque_turret():
    bm = bmesh.new()

    # =========================================================================
    # 1. FN20 TURRET BASE RING, FLOOR & LOWER DRUM (y = 0.42 .. 0.64)
    # =========================================================================
    add_cylinder(bm, (TX, 0.41, TZ), (TX, 0.45, TZ), 0.52, 0.52, segs=36, cap=True, mat_idx=0, smooth=False)
    ring_pts = [cupola_pt(2.0 * math.pi * i / 36, 0.47, 0.005) for i in range(36)]
    add_tube_path(bm, ring_pts, 0.025, segs=10, closed=True, mat_idx=2)

    skirt_segs = 32
    s_bot, s_top = [], []
    for i in range(skirt_segs + 1):
        th = -math.radians(118) + math.radians(236) * i / skirt_segs
        s_bot.append(bm.verts.new(T(*cupola_pt(th, 0.45, 0.008))))
        s_top.append(bm.verts.new(T(*cupola_pt(th, 0.63, 0.008))))
    for i in range(skirt_segs):
        f = bm.faces.new((s_bot[i], s_bot[i + 1], s_top[i + 1], s_top[i]))
        f.material_index = 0
        f.smooth = True

    # =========================================================================
    # 2. SLIM METAL PERSPEX FRAME STRIPS (2-2.2 cm, nothing chunky near the eye!)
    # =========================================================================
    # Horizontal sill hoop at y = 0.63
    sill_pts = [cupola_pt(math.radians(a), 0.63, -0.003) for a in range(-112, 114, 6)]
    add_rect_tube_path(bm, sill_pts, 0.022, 0.024, mat_idx=0)

    # Upper crown ring at y = 1.32 (top of the 30x40 cm cut-out opening!)
    crown_pts = [cupola_pt(math.radians(a), 1.32, -0.003) for a in range(-112, 114, 6)]
    add_rect_tube_path(bm, crown_pts, 0.018, 0.020, mat_idx=0)

    # Cut-out lower sill bar (y = 0.90, theta = -17.5..+17.5 deg -> 30x42 cm opening!)
    cut_bot = [cupola_pt(math.radians(a), 0.90, -0.003) for a in range(-18, 19, 3)]
    add_rect_tube_path(bm, cut_bot, 0.018, 0.020, mat_idx=0)

    # Side horizontal mid-rails (y = 0.96, theta = 56..112 deg)
    for side in (-1, 1):
        side_rail = [cupola_pt(side * math.radians(a), 0.96, -0.003) for a in range(56, 113, 6)]
        add_rect_tube_path(bm, side_rail, 0.016, 0.018, mat_idx=0)

    # Slim vertical curved frame strips:
    # +-17.5 deg (cut-out vertical edges, ~30 cm wide), +-56 deg (gun-bay outer),
    # +-84 deg (mid-side), +-110 deg (rear fairing)
    for side in (-1, 1):
        for deg, thick in ((17.5, 0.019), (56.0, 0.019), (84.0, 0.018), (110.0, 0.022)):
            th = side * math.radians(deg)
            rib_pts = [cupola_pt(th, 0.62 + (1.59 - 0.62) * (k / 14.0), -0.004) for k in range(15)]
            add_rect_tube_path(bm, rib_pts, thick, thick * 1.1, mat_idx=0)

    # Central roof hub cap (y = 1.59)
    add_cylinder(bm, (TX, 1.58, TZ), (TX, 1.605, TZ), 0.062, 0.052, segs=16, mat_idx=0, smooth=False)

    # Slim gun-slot border channels (theta = +-24..+-45 deg, y = 0.78..1.14)
    for side in (-1, 1):
        for deg in (24.0, 46.0):
            th = side * math.radians(deg)
            slot_pts = [cupola_pt(th, 0.78 + 0.36 * k / 6.0, -0.002) for k in range(7)]
            add_rect_tube_path(bm, slot_pts, 0.008, 0.011, mat_idx=10)
        for yy in (0.78, 1.14):
            cap_pts = [cupola_pt(side * math.radians(a), yy, -0.002) for a in (24.0, 35.0, 46.0)]
            add_rect_tube_path(bm, cap_pts, 0.009, 0.011, mat_idx=2)

    # =========================================================================
    # 3. FOUR SLIM .303 BROWNINGS AT LOWER-LEFT & LOWER-RIGHT + LOW CRADLES
    # =========================================================================
    gun_pitch = -0.06  # angled gently down toward burning city
    for side in (-1, 1):
        # Two slim .303 Brownings side-by-side per side (slight 2.5 cm vertical step so both barrels read clearly)
        gun_specs = [
            (side * 0.235, 0.975, False),  # inboard gun
            (side * 0.320, 0.945, True),   # outboard gun
        ]
        for gx, gy, is_out in gun_specs:
            build_browning_303(bm, gx, gy, 10.74, side, pitch_rad=gun_pitch, is_outer=is_out)

        # Low under-slung cradle bar & hydraulic actuator (tucked BELOW y=0.92, never blocking eye!)
        add_box(bm, side * 0.278, 0.905, 10.94, 0.145, 0.018, 0.065, rx=-gun_pitch, mat_idx=1)
        add_cylinder(bm, (side * 0.28, 0.62, 10.84), (side * 0.28, 0.90, 10.94), 0.015, 0.011, segs=10, mat_idx=2)
        add_cylinder(bm, (side * 0.35, 0.905, 10.94), (side * 0.47, 0.905, 10.88), 0.012, 0.012, segs=8, mat_idx=2)

        # Low curved steel ammunition feed chutes sweeping from floor up to outboard gun sides
        for idx, (gx, gy) in enumerate(((side * 0.235, 0.975), (side * 0.320, 0.945))):
            chute_pts = [
                (side * (0.41 + idx * 0.03), 0.54, 10.30),
                (side * (0.44 + idx * 0.02), 0.68, 10.52),
                (side * (0.43 + idx * 0.01), 0.80, 10.74),
                (gx + side * 0.065, gy - 0.045, 10.89),
            ]
            add_rect_tube_path(bm, chute_pts, 0.038, 0.014, mat_idx=3)

    # Low cross-bar linking left and right gun cradles
    add_cylinder(bm, (-0.27, 0.885, 10.96), (0.27, 0.885, 10.96), 0.011, 0.011, segs=10, mat_idx=2)

    # =========================================================================
    # 4. COMPACT LOW GM2 REFLECTOR SIGHT & TWIN SPADE-GRIP CONTROL HANDLES
    # =========================================================================
    # Sight tucked neatly at bottom of cut-out (y=0.92..0.98) so the 30x40 cm cut-out is hero!
    add_cylinder(bm, (0.0, 0.885, 10.96), (0.0, 0.930, 11.00), 0.008, 0.008, segs=8, mat_idx=2)
    add_box(bm, 0.0, 0.935, 11.01, 0.044, 0.040, 0.056, mat_idx=2)
    for side in (-1, 1):
        add_cylinder(bm, (side * 0.022, 0.955, 10.995), (side * 0.022, 0.992, 11.030), 0.003, 0.003, segs=6, mat_idx=2)
    add_cylinder(bm, (-0.022, 0.992, 11.030), (0.022, 0.992, 11.030), 0.003, 0.003, segs=6, mat_idx=2)

    # Frazer-Nash twin spade-grip control column (y=0.78..0.86)
    add_cylinder(bm, (0.0, 0.45, 10.92), (0.0, 0.78, 10.93), 0.018, 0.016, segs=10, mat_idx=2)
    add_box(bm, 0.0, 0.80, 10.94, 0.095, 0.075, 0.065, mat_idx=2)
    for side in (-1, 1):
        add_cylinder(bm, (side * 0.048, 0.81, 10.94), (side * 0.105, 0.82, 10.90), 0.010, 0.010, segs=8, mat_idx=2)
        add_cylinder(bm, (side * 0.105, 0.77, 10.89), (side * 0.105, 0.87, 10.91), 0.012, 0.012, segs=10, mat_idx=10)
        add_box(bm, side * 0.092, 0.82, 10.925, 0.010, 0.028, 0.012, mat_idx=4)

    # Footrest stirrups
    for side in (-1, 1):
        add_box(bm, side * 0.15, 0.47, 10.85, 0.09, 0.016, 0.13, rx=-0.25, mat_idx=2)

    # =========================================================================
    # 5. GUNNER'S SEAT, WALL FITTINGS & REAR BULKHEAD
    # =========================================================================
    add_box(bm, 0.0, 0.50, 10.48, 0.34, 0.055, 0.32, mat_idx=5)
    add_box(bm, 0.0, 0.72, 10.31, 0.32, 0.38, 0.050, rx=0.14, mat_idx=5)
    add_box(bm, 0.0, 0.72, 10.27, 0.36, 0.42, 0.018, rx=0.14, mat_idx=0)
    for side in (-1, 1):
        add_box(bm, side * 0.17, 0.56, 10.44, 0.022, 0.14, 0.28, mat_idx=0)

    # Low wall fittings (tucked below y=0.80)
    add_box(bm, -0.43, 0.74, 10.62, 0.045, 0.09, 0.08, ry=0.25, mat_idx=2)
    add_box(bm, 0.43, 0.74, 10.62, 0.045, 0.09, 0.09, ry=-0.25, mat_idx=2)
    add_tube_path(bm, [(-0.41, 0.69, 10.60), (-0.39, 0.58, 10.66), (-0.29, 0.52, 10.62)], 0.011, segs=8, mat_idx=10)

    # Rear bulkhead & sliding doors (z = 10.03)
    add_box(bm, 0.0, 1.00, 10.03, 1.12, 1.18, 0.06, mat_idx=0)
    add_box(bm, 0.0, 1.00, 10.065, 0.016, 1.08, 0.016, mat_idx=2)
    for side in (-1, 1):
        add_box(bm, side * 0.08, 0.96, 10.07, 0.020, 0.11, 0.020, mat_idx=3)

    # =========================================================================
    # 6. AFT FUSELAGE, HORIZONTAL TAILPLANE & TALL OVAL LANCASTER FINS
    # =========================================================================
    f_rings = []
    z_stations = [5.4, 6.6, 7.8, 8.9, 9.72, 10.10]
    rx_stations = [0.78, 0.72, 0.65, 0.58, 0.53, 0.51]
    ry_stations = [0.96, 0.88, 0.78, 0.68, 0.60, 0.55]
    n_f = 24
    for zst, rx, ry in zip(z_stations, rx_stations, ry_stations):
        ring = []
        for s in range(n_f):
            a = 2.0 * math.pi * s / n_f
            ca, sa = math.cos(a), math.sin(a)
            px = math.copysign(abs(ca) ** 0.85, ca) * rx
            py = 1.00 + math.copysign(abs(sa) ** 0.90, sa) * ry
            ring.append(bm.verts.new(T(px, py, zst)))
        f_rings.append(ring)

    for i in range(len(f_rings) - 1):
        rA, rB = f_rings[i], f_rings[i + 1]
        for s in range(n_f):
            sn = (s + 1) % n_f
            ang = 2.0 * math.pi * (s + 0.5) / n_f
            f = bm.faces.new((rA[s], rA[sn], rB[sn], rB[s]))
            f.material_index = 7 if math.sin(ang) > 0.15 else 6
            f.smooth = True

    # Horizontal tailplane (dark matt camo upper, night black lower)
    airfoil_profile = [
        (0.00, 0.000), (0.08, 0.048), (0.25, 0.072), (0.50, 0.062),
        (0.78, 0.032), (1.00, 0.006), (0.78, -0.032), (0.50, -0.062),
        (0.25, -0.072), (0.08, -0.048),
    ]
    tp_x = [-4.25, -2.40, -0.56, 0.56, 2.40, 4.25]
    tp_rings = []
    for xst in tp_x:
        chord = 1.48 if abs(xst) > 3.2 else 1.72
        z_le = 8.62 + (1.72 - chord) * 0.45
        tp_rings.append([bm.verts.new(T(xst, 1.04 + v * (chord / 1.65), z_le + u * chord)) for (u, v) in airfoil_profile])

    n_af = len(airfoil_profile)
    for i in range(len(tp_rings) - 1):
        rA, rB = tp_rings[i], tp_rings[i + 1]
        for s in range(n_af):
            sn = (s + 1) % n_af
            f = bm.faces.new((rA[s], rB[s], rB[sn], rA[sn]))
            f.material_index = 7 if s < n_af // 2 else 6
            f.smooth = True

    build_tail_fin(bm, -1)
    build_tail_fin(bm, 1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("RearTurret_Opaque")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("RearTurret_Opaque", mesh)
    bpy.context.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Build Perspex Cupola (with Open 30x40 cm Cut-Out + Ice-Crusted Rim + Gun Slots)
# ---------------------------------------------------------------------------
def add_cupola_pane(bm, uv_layer, th0, th1, y0, y1, seg_t=6, seg_y=6, r_off=0.0):
    grid = []
    for j in range(seg_y + 1):
        v = j / seg_y
        yy = y0 + (y1 - y0) * v
        row = [bm.verts.new(T(*cupola_pt(th0 + (th1 - th0) * (i / seg_t), yy, r_off))) for i in range(seg_t + 1)]
        grid.append(row)

    for j in range(seg_y):
        v0, v1 = j / seg_y, (j + 1) / seg_y
        for i in range(seg_t):
            u0, u1 = i / seg_t, (i + 1) / seg_t
            verts = (grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])
            try:
                f = bm.faces.new(verts)
                f.smooth = True
                for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    loop[uv_layer].uv = uv
            except ValueError:
                pass


def add_cutout_ice_rim(bm, uv_layer):
    """Add irregular jagged frost/ice crust clinging to the inner edge of the
    30x40 cm open cut-out (theta = -17.5..+17.5 deg, y = 0.90..1.32).
    Mapped to the high-frost border of rear-turret-frost.png so it glows with
    crystalline rime ice around the open hole without closing the centre."""
    th_min, th_max = math.radians(-17.3), math.radians(17.3)
    y_min, y_max = 0.904, 1.316

    def build_edge_strip(pts_outer, pts_inner):
        n = len(pts_outer)
        vo = [bm.verts.new(T(*p)) for p in pts_outer]
        vi = [bm.verts.new(T(*p)) for p in pts_inner]
        for i in range(n - 1):
            try:
                f = bm.faces.new((vo[i], vo[i + 1], vi[i + 1], vi[i]))
                f.smooth = True
                # Outer edge at UV v=0.0 (solid thick ice), inner ragged tip at UV v=0.14 (feathery fade)
                u0 = i / (n - 1)
                u1 = (i + 1) / (n - 1)
                for loop, uv in zip(f.loops, ((u0, 0.005), (u1, 0.005), (u1, 0.13), (u0, 0.13))):
                    loop[uv_layer].uv = uv
            except ValueError:
                pass

    # Top edge crust hanging slightly down into top of cut-out
    n_h = 18
    po, pi = [], []
    for k in range(n_h):
        t = k / (n_h - 1)
        th = th_min + (th_max - th_min) * t
        jag = 0.012 + 0.016 * abs(math.sin(t * 23.0 + 0.7)) + (0.018 if t < 0.15 or t > 0.85 else 0.0)
        po.append(cupola_pt(th, y_max, -0.001))
        pi.append(cupola_pt(th, y_max - jag, -0.001))
    build_edge_strip(po, pi)

    # Bottom edge crust
    po, pi = [], []
    for k in range(n_h):
        t = k / (n_h - 1)
        th = th_min + (th_max - th_min) * t
        jag = 0.010 + 0.014 * abs(math.sin(t * 19.0 + 2.1)) + (0.016 if t < 0.15 or t > 0.85 else 0.0)
        po.append(cupola_pt(th, y_min, -0.001))
        pi.append(cupola_pt(th, y_min + jag, -0.001))
    build_edge_strip(pi, po)

    # Left & right vertical edges crust
    n_v = 20
    for side, th_edge in ((-1, th_min), (1, th_max)):
        po, pi = [], []
        for k in range(n_v):
            t = k / (n_v - 1)
            yy = y_min + (y_max - y_min) * t
            jag_rad = math.radians(1.1 + 1.5 * abs(math.sin(t * 27.0 + side * 1.3)) + (1.6 if t < 0.12 or t > 0.88 else 0.0))
            po.append(cupola_pt(th_edge, yy, -0.001))
            pi.append(cupola_pt(th_edge - side * jag_rad, yy, -0.001))
        build_edge_strip(po, pi if side > 0 else pi)


def build_perspex_cupola():
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Lower centre pane BELOW the open 30x40 cm cut-out (y = 0.635..0.895, theta = -17.5..+17.5)
    add_cupola_pane(bm, uv_layer, math.radians(-17.0), math.radians(17.0), 0.635, 0.895, 6, 4)

    # Note: y = 0.90..1.32, theta = -17.5..+17.5 is COMPLETELY OPEN (clear-vision cut-out!)
    # Add jagged frost/ice crust along its inner rim!
    add_cutout_ice_rim(bm, uv_layer)

    # 2. Gun-slot bays (theta = +-17.5..+-56 deg), split cleanly around gun slots (+-24..+-46, y = 0.78..1.14)
    for side in (-1, 1):
        a0, a1 = sorted((side * math.radians(18.0), side * math.radians(24.0)))
        b0, b1 = sorted((side * math.radians(46.0), side * math.radians(55.5)))
        c0, c1 = sorted((side * math.radians(18.0), side * math.radians(55.5)))
        add_cupola_pane(bm, uv_layer, a0, a1, 0.78, 1.14, 3, 5)
        add_cupola_pane(bm, uv_layer, b0, b1, 0.78, 1.14, 4, 5)
        add_cupola_pane(bm, uv_layer, c0, c1, 0.635, 0.78, 6, 3)
        add_cupola_pane(bm, uv_layer, c0, c1, 1.14, 1.315, 6, 4)

        # 3. Side panels (theta = +-56..+-84 and +-84..+-110), lower & upper panes
        for d0, d1 in ((56.5, 83.5), (84.5, 109.5)):
            t0, t1 = sorted((side * math.radians(d0), side * math.radians(d1)))
            add_cupola_pane(bm, uv_layer, t0, t1, 0.635, 0.955, 6, 5)
            add_cupola_pane(bm, uv_layer, t0, t1, 0.965, 1.315, 6, 6)

    # 4. Domed roof crown panes (y = 1.325..1.585)
    roof_sectors = [(-109, -84), (-84, -56), (-56, -17.5), (-17.5, 17.5), (17.5, 56), (56, 84), (84, 109)]
    for d0, d1 in roof_sectors:
        add_cupola_pane(bm, uv_layer, math.radians(d0 + 0.5), math.radians(d1 - 0.5), 1.325, 1.582, 6, 5)

    # 5. Small angled GM2 reflector sight combiner glass (crystal clear center, UV 0.5, 0.5)
    c00 = bm.verts.new(T(-0.020, 0.955, 10.997))
    c10 = bm.verts.new(T(0.020, 0.955, 10.997))
    c11 = bm.verts.new(T(0.020, 0.990, 11.030))
    c01 = bm.verts.new(T(-0.020, 0.990, 11.030))
    f = bm.faces.new((c00, c10, c11, c01))
    for loop, uv in zip(f.loops, ((0.46, 0.46), (0.54, 0.46), (0.54, 0.54), (0.46, 0.54))):
        loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("RearTurret_Perspex")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("RearTurret_Perspex", mesh)
    bpy.context.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Procedural 512x512 Crystalline Edge-Frost Texture (STRICTLY 0.0 in center!)
# ---------------------------------------------------------------------------
def _hash2(x, y):
    s = math.sin(x * 127.1 + y * 311.7) * 43758.5453
    return s - math.floor(s)


def _vnoise(x, y):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy)
    b = _hash2(ix + 1, iy)
    c = _hash2(ix, iy + 1)
    d = _hash2(ix + 1, iy + 1)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def _fbm(x, y):
    return (
        _vnoise(x, y) * 0.50
        + _vnoise(x * 2.3, y * 2.3) * 0.28
        + _vnoise(x * 5.1, y * 5.1) * 0.14
        + _vnoise(x * 11.2, y * 11.2) * 0.08
    )


def _ridge(x, y):
    return 1.0 - abs(2.0 * _vnoise(x, y) - 1.0)


def generate_frost_texture(filepath, size=512):
    """Crisp crystalline edge-only frost PNG: strictly 0.0 across pane centers
    (zero speckle!) and feathery dendritic ice crystals building up from edges & corners."""
    img = bpy.data.images.new("RearTurretFrost", width=size, height=size, alpha=False)
    pixels = [0.0] * (size * size * 4)
    inv = 1.0 / (size - 1)
    for py in range(size):
        v = py * inv
        dv = min(v, 1.0 - v)
        row_off = py * size * 4
        for px in range(size):
            u = px * inv
            du = min(u, 1.0 - u)
            edge_dist = min(du, dv)
            corner_dist = math.hypot(du, dv)

            # Organic frost boundary + dendritic crystalline veins
            n_macro = _fbm(u * 10.0, v * 10.0)
            n_vein = _ridge(u * 26.0 + n_macro * 1.4, v * 26.0 + n_macro * 1.4)
            n_fine = _ridge(u * 58.0 + 3.1, v * 58.0 + 7.4)
            crystal = (n_vein * 0.65 + n_fine * 0.35) ** 1.35

            # Frost encroaches 4-15% inward from edges and up to 24% at corners; STRICTLY 0 in center!
            edge_reach = 0.055 + n_macro * 0.095
            corner_reach = 0.11 + n_macro * 0.13
            edge_band = max(0.0, 1.0 - max(0.0, edge_dist - 0.008) / edge_reach)
            corner_band = max(0.0, 1.0 - max(0.0, corner_dist - 0.018) / corner_reach)
            mask = max(edge_band ** 1.55, (corner_band ** 1.55) * 0.96)

            if mask < 0.02:
                val = 0.0
            else:
                # Hard rime crust right against the metal frame + crystalline fronds inward
                crust = max(0.0, 1.0 - edge_dist / 0.028)
                val = min(1.0, max(crust * 0.95, mask * (0.38 + 0.62 * crystal)))

            idx = row_off + px * 4
            pixels[idx] = val
            pixels[idx + 1] = val
            pixels[idx + 2] = val
            pixels[idx + 3] = 1.0

    img.pixels.foreach_set(pixels)
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    return img


# ---------------------------------------------------------------------------
# Cycles Setup & 2K Colour Atlas Baking
# ---------------------------------------------------------------------------
def setup_cycles_cpu(samples, is_final_render=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.cycles.use_adaptive_sampling = is_final_render
    if is_final_render:
        sc.cycles.adaptive_threshold = 0.015
        sc.cycles.sample_clamp_direct = 8.0
        sc.cycles.sample_clamp_indirect = 2.0
        sc.cycles.blur_glossy = 1.0
        sc.cycles.max_bounces = 3
        sc.cycles.diffuse_bounces = 1
        sc.cycles.glossy_bounces = 1
        sc.cycles.transparent_max_bounces = 6
    else:
        sc.cycles.max_bounces = 3
        sc.cycles.diffuse_bounces = 1
        sc.cycles.glossy_bounces = 1


def bake_colour_atlas(opaque_obj):
    bpy.ops.object.select_all(action="DESELECT")
    opaque_obj.select_set(True)
    bpy.context.view_layer.objects.active = opaque_obj

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.008)
    bpy.ops.object.mode_set(mode="OBJECT")

    atlas_img = bpy.data.images.new("RearTurretAtlas", width=ATLAS_RES, height=ATLAS_RES, alpha=False)
    atlas_img.colorspace_settings.name = "sRGB"

    for mat in opaque_obj.data.materials:
        nt = mat.node_tree
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.image = atlas_img
        tex_node.select = True
        nt.nodes.active = tex_node

    world = bpy.data.worlds.new("BakeWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.88, 0.90, 0.94, 1.0)
    bg.inputs["Strength"].default_value = 0.95
    bpy.context.scene.world = world

    light_data = bpy.data.lights.new("BakeFill", type="SUN")
    light_data.energy = 1.4
    light_obj = bpy.data.objects.new("BakeFill", light_data)
    light_obj.rotation_euler = Euler((math.radians(42), math.radians(20), math.radians(35)), "XYZ")
    bpy.context.collection.objects.link(light_obj)

    setup_cycles_cpu(BAKE_SAMPLES, is_final_render=False)
    bpy.context.scene.render.bake.margin = 6
    bpy.context.scene.render.bake.use_pass_direct = True
    bpy.context.scene.render.bake.use_pass_indirect = True
    bpy.context.scene.render.bake.use_pass_color = True
    bpy.ops.object.bake(type="DIFFUSE")

    bpy.context.scene.render.image_settings.file_format = "JPEG"
    bpy.context.scene.render.image_settings.quality = 90
    atlas_img.filepath_raw = OUT_ATLAS
    atlas_img.save_render(OUT_ATLAS)

    bpy.data.objects.remove(light_obj, do_unlink=True)
    bpy.data.lights.remove(light_data, do_unlink=True)

    baked = bpy.data.images.load(OUT_ATLAS)
    baked.colorspace_settings.name = "sRGB"
    return baked


def assign_final_materials(opaque_obj, perspex_obj, baked_atlas, frost_img):
    # 1. Single baked PBR material for ALL opaque geometry (matt dark finish!)
    mat_opaque = bpy.data.materials.new("FN20_Opaque_Baked")
    mat_opaque.use_nodes = True
    nt = mat_opaque.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Metallic"].default_value = 0.22

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = baked_atlas
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    opaque_obj.data.materials.clear()
    opaque_obj.data.materials.append(mat_opaque)
    for poly in opaque_obj.data.polygons:
        poly.material_index = 0

    # 2. Single frosted perspex material for GLB export (clean Principled with alphaMap)
    mat_glass = bpy.data.materials.new("FN20_Perspex_Frosted")
    mat_glass.use_nodes = True
    mat_glass.blend_method = "BLEND"
    nt = mat_glass.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.88, 0.94, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.0

    tex_f = nt.nodes.new("ShaderNodeTexImage")
    tex_f.image = frost_img
    tex_f.image.colorspace_settings.name = "Non-Color"
    nt.links.new(tex_f.outputs["Color"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    perspex_obj.data.materials.clear()
    perspex_obj.data.materials.append(mat_glass)


def upgrade_perspex_for_cycles_render(perspex_obj, frost_img):
    """For the Cycles mock-up stills, mix pure Transparent BSDF (zero ray noise in clear
    pane centers!) with crystalline icy rime BSDF strictly where frost > 0."""
    mat = perspex_obj.data.materials[0]
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.97, 0.98, 1.0, 1.0)

    frost_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    frost_bsdf.inputs["Base Color"].default_value = (0.86, 0.92, 1.0, 1.0)
    frost_bsdf.inputs["Roughness"].default_value = 0.85
    frost_bsdf.inputs["Metallic"].default_value = 0.0

    tex_f = nt.nodes.new("ShaderNodeTexImage")
    tex_f.image = frost_img
    tex_f.image.colorspace_settings.name = "Non-Color"

    # Scale frost opacity to 0.0 in center .. 0.86 on thick edge rime
    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"
    mult.inputs[1].default_value = 0.86

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex_f.outputs["Color"], mult.inputs[0])
    nt.links.new(mult.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(frost_bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Export GLB
# ---------------------------------------------------------------------------
def export_glb(opaque_obj, perspex_obj):
    os.makedirs(OUT_MODELS_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    opaque_obj.select_set(True)
    perspex_obj.select_set(True)

    try:
        bpy.ops.export_scene.gltf(
            filepath=OUT_GLB,
            export_format="GLB",
            use_selection=True,
            export_yup=True,
            export_apply=True,
            export_image_format="JPEG",
            export_jpeg_quality=88,
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6,
        )
    except Exception:
        bpy.ops.export_scene.gltf(
            filepath=OUT_GLB,
            export_format="GLB",
            use_selection=True,
            export_yup=True,
            export_apply=True,
            export_image_format="JPEG",
            export_jpeg_quality=88,
            export_draco_mesh_compression_enable=False,
        )

    size_kb = os.path.getsize(OUT_GLB) / 1024.0
    print(f"[NEON-006] Exported {OUT_GLB} ({size_kb:.1f} KB)")


# ---------------------------------------------------------------------------
# True Night Backdrop: Near-Black Navy Sky + Stars + Burning City Below +
# Far Searchlights + One Flak Flash (ZERO dusk/sunset band!)
# ---------------------------------------------------------------------------
def add_searchlight_beam(name, base_3js, top_3js, w_bot=0.9, w_top=4.8, strength=1.8):
    """Soft, transparent diagonal pale-blue searchlight beam in the far night sky."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    p0 = T(*base_3js)
    p1 = T(*top_3js)
    axis = (p1 - p0).normalized()
    # Face toward EYE
    to_cam = (T(*EYE) - (p0 + p1) * 0.5).normalized()
    side = axis.cross(to_cam).normalized()
    v00 = bm.verts.new(p0 - side * w_bot)
    v10 = bm.verts.new(p0 + side * w_bot)
    v11 = bm.verts.new(p1 + side * w_top)
    v01 = bm.verts.new(p1 - side * w_top)
    f = bm.faces.new((v00, v10, v11, v01))
    for loop, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = c
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    mat = bpy.data.materials.new(name + "_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.58, 0.72, 0.96, 1.0)
    em.inputs["Strength"].default_value = strength
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    # Soft Gaussian-like horizontal profile: 1 - |2u - 1| squared, fading upward along v
    sub = nt.nodes.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = 0.5
    ab = nt.nodes.new("ShaderNodeMath")
    ab.operation = "ABSOLUTE"
    mr_u = nt.nodes.new("ShaderNodeMapRange")
    mr_u.clamp = True
    mr_u.inputs["From Min"].default_value = 0.0
    mr_u.inputs["From Max"].default_value = 0.5
    mr_u.inputs["To Min"].default_value = 1.0
    mr_u.inputs["To Max"].default_value = 0.0
    pow_u = nt.nodes.new("ShaderNodeMath")
    pow_u.operation = "POWER"
    pow_u.inputs[1].default_value = 2.4

    mr_v = nt.nodes.new("ShaderNodeMapRange")
    mr_v.clamp = True
    mr_v.inputs["From Min"].default_value = 0.0
    mr_v.inputs["From Max"].default_value = 1.0
    mr_v.inputs["To Min"].default_value = 0.22
    mr_v.inputs["To Max"].default_value = 0.0

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"

    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], sub.inputs[0])
    nt.links.new(sub.outputs["Value"], ab.inputs[0])
    nt.links.new(ab.outputs["Value"], mr_u.inputs["Value"])
    nt.links.new(mr_u.outputs["Result"], pow_u.inputs[0])
    nt.links.new(sep.outputs["Y"], mr_v.inputs["Value"])
    nt.links.new(pow_u.outputs["Value"], mult.inputs[0])
    nt.links.new(mr_v.outputs["Result"], mult.inputs[1])
    nt.links.new(mult.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    obj.data.materials.append(mat)


def add_flak_flash(pos_3js, radius=1.8):
    """One distant hot orange-white flak burst in the night sky."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    p = T(*pos_3js)
    to_cam = (T(*EYE) - p).normalized()
    right = to_cam.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(to_cam).normalized()
    v00 = bm.verts.new(p - right * radius - up * radius)
    v10 = bm.verts.new(p + right * radius - up * radius)
    v11 = bm.verts.new(p + right * radius + up * radius)
    v01 = bm.verts.new(p - right * radius + up * radius)
    f = bm.faces.new((v00, v10, v11, v01))
    for loop, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = c
    mesh = bpy.data.meshes.new("FlakFlash")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("FlakFlash", mesh)
    bpy.context.collection.objects.link(obj)

    mat = bpy.data.materials.new("FlakFlash_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 9.0
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    mp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.5
    noise.inputs["Detail"].default_value = 4.0
    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.05
    ramp.color_ramp.elements[0].color = (0.35, 0.08, 0.01, 1.0)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (1.0, 0.72, 0.28, 1.0)
    eh = ramp.color_ramp.elements.new(0.85)
    eh.color = (1.0, 0.96, 0.84, 1.0)

    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(tc.outputs["UV"], noise.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], mult.inputs[0])
    nt.links.new(noise.outputs["Fac"], mult.inputs[1])
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(mult.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    obj.data.materials.append(mat)


def build_night_backdrop():
    """True night sky (near-black navy + crisp stars, ZERO sunset band),
    burning blacked-out city below & behind, far searchlights, one flak flash,
    and lighting strictly from below & behind."""
    # 1. Near-black midnight navy sky with sparse crisp stars above horizon
    world = bpy.data.worlds.new("NightWorld")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.15
    mr.inputs["From Max"].default_value = 0.35
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0

    # Deep night navy gradient: NO orange sunset band!
    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    sky_ramp.color_ramp.elements[0].position = 0.0
    sky_ramp.color_ramp.elements[0].color = (0.0020, 0.0022, 0.0038, 1.0)
    sky_ramp.color_ramp.elements[1].position = 0.45
    sky_ramp.color_ramp.elements[1].color = (0.0028, 0.0042, 0.0095, 1.0)
    e2 = sky_ramp.color_ramp.elements.new(1.0)
    e2.color = (0.0006, 0.0014, 0.0048, 1.0)

    # Sparse crisp stars (Voronoi points masked to Z > 0.05)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 260.0
    star_ramp = nt.nodes.new("ShaderNodeValToRGB")
    star_ramp.color_ramp.elements[0].position = 0.0
    star_ramp.color_ramp.elements[0].color = (0.75, 0.84, 1.0, 1.0)
    star_ramp.color_ramp.elements[1].position = 0.045
    star_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    star_mask = nt.nodes.new("ShaderNodeMapRange")
    star_mask.clamp = True
    star_mask.inputs["From Min"].default_value = 0.04
    star_mask.inputs["From Max"].default_value = 0.14
    star_mask.inputs["To Min"].default_value = 0.0
    star_mask.inputs["To Max"].default_value = 0.55

    add_stars = nt.nodes.new("ShaderNodeMix")
    add_stars.data_type = "RGBA"
    add_stars.blend_type = "ADD"

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], sky_ramp.inputs["Fac"])
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], star_ramp.inputs["Fac"])
    nt.links.new(sep.outputs["Z"], star_mask.inputs["Value"])
    nt.links.new(star_mask.outputs["Result"], add_stars.inputs["Factor"])
    nt.links.new(sky_ramp.outputs["Color"], add_stars.inputs["A"])
    nt.links.new(star_ramp.outputs["Color"], add_stars.inputs["B"])
    nt.links.new(add_stars.outputs["Result"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bpy.context.scene.world = world

    # 2. Burning blacked-out city far below & behind (+Z aft, -Y down)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    p00 = bm.verts.new(T(-140.0, -30.0, 26.0))
    p10 = bm.verts.new(T(140.0, -30.0, 26.0))
    p11 = bm.verts.new(T(140.0, -24.0, 185.0))
    p01 = bm.verts.new(T(-140.0, -24.0, 185.0))
    f = bm.faces.new((p00, p10, p11, p01))
    for loop, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = c
    cmesh = bpy.data.meshes.new("CityBackdrop")
    bm.to_mesh(cmesh)
    bm.free()
    cobj = bpy.data.objects.new("CityBackdrop", cmesh)
    bpy.context.collection.objects.link(cobj)

    cmat = bpy.data.materials.new("CityGlowMat")
    cmat.use_nodes = True
    nt = cmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 6.5
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_big = nt.nodes.new("ShaderNodeTexNoise")
    n_big.inputs["Scale"].default_value = 8.5
    n_big.inputs["Detail"].default_value = 8.0
    n_big.inputs["Roughness"].default_value = 0.65

    n_hot = nt.nodes.new("ShaderNodeTexNoise")
    n_hot.inputs["Scale"].default_value = 42.0
    n_hot.inputs["Detail"].default_value = 6.0

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"

    # Centered behind the cut-out so the burning target sits right in the lower half of the hole!
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1.20, -0.95, 0.0)
    mp.inputs["Scale"].default_value = (2.4, 2.2, 1.0)

    mult2 = nt.nodes.new("ShaderNodeMath")
    mult2.operation = "MULTIPLY"

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.06
    ramp.color_ramp.elements[0].color = (0.001, 0.001, 0.002, 1.0)
    ramp.color_ramp.elements[1].position = 0.16
    ramp.color_ramp.elements[1].color = (0.42, 0.075, 0.006, 1.0)
    eh = ramp.color_ramp.elements.new(0.32)
    eh.color = (1.0, 0.34, 0.025, 1.0)
    ew = ramp.color_ramp.elements.new(0.48)
    ew.color = (1.0, 0.82, 0.28, 1.0)

    nt.links.new(tc.outputs["UV"], n_big.inputs["Vector"])
    nt.links.new(tc.outputs["UV"], n_hot.inputs["Vector"])
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(n_big.outputs["Fac"], mult.inputs[0])
    nt.links.new(n_hot.outputs["Fac"], mult.inputs[1])
    nt.links.new(mult.outputs["Value"], mult2.inputs[0])
    nt.links.new(grad.outputs["Fac"], mult2.inputs[1])
    nt.links.new(mult2.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(grad.outputs["Fac"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    cobj.data.materials.append(cmat)

    # 3. Far searchlight beams crisscrossing the night sky behind us
    add_searchlight_beam("Searchlight_1", (-8.0, -24.0, 95.0), (14.0, 32.0, 105.0), 0.7, 3.6, 1.6)
    add_searchlight_beam("Searchlight_2", (12.0, -25.0, 105.0), (-6.0, 34.0, 115.0), 0.7, 3.4, 1.4)
    add_searchlight_beam("Searchlight_3", (32.0, -24.0, 72.0), (18.0, 30.0, 78.0), 0.6, 3.2, 1.3)

    # 4. One distant flak flash visible through the open cut-out
    add_flak_flash((-4.2, 3.8, 62.0), radius=1.9)

    # 5. Lighting strictly from BELOW & BEHIND (NO bright overhead light -> tail never white!)
    # Warm orange fire glow from burning city below & behind (picks out undersides of guns, frost & tail!)
    fire_d = bpy.data.lights.new("CityFireGlow", type="AREA")
    fire_d.energy = 2400.0
    fire_d.color = (1.0, 0.34, 0.06)
    fire_d.size = 9.0
    fire = bpy.data.objects.new("CityFireGlow", fire_d)
    fire.location = T(0.8, -6.5, 17.5)
    direction = T(0.0, 1.05, 10.4) - fire.location
    fire.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(fire)

    # Secondary lower-side orange fire bounce under the starboard/port tail fin so oval fin reads in side view
    fin_glow_d = bpy.data.lights.new("TailFireBounce", type="AREA")
    fin_glow_d.energy = 1200.0
    fin_glow_d.color = (1.0, 0.32, 0.05)
    fin_glow_d.size = 6.0
    fin_glow = bpy.data.objects.new("TailFireBounce", fin_glow_d)
    fin_glow.location = T(5.8, -5.5, 11.5)
    fdir = T(4.25, 1.10, 9.50) - fin_glow.location
    fin_glow.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(fin_glow)

    # Very faint cool night rim from flak/searchlights behind (just enough to kiss metal edges, never white!)
    rim_d = bpy.data.lights.new("NightRim", type="AREA")
    rim_d.energy = 260.0
    rim_d.color = (0.52, 0.66, 0.92)
    rim_d.size = 4.0
    rim = bpy.data.objects.new("NightRim", rim_d)
    rim.location = T(-3.5, 4.2, 22.0)
    rdir = T(0.0, 1.05, 10.65) - rim.location
    rim.rotation_euler = rdir.to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(rim)


def render_still(filepath, look_target_3js, vfov_deg=50.0):
    sc = bpy.context.scene
    cam_data = bpy.data.cameras.new("RearCam")
    cam_data.lens_unit = "FOV"
    cam_data.sensor_fit = "VERTICAL"
    cam_data.angle = math.radians(vfov_deg)
    cam_data.clip_start = 0.04
    cam_data.clip_end = 500.0

    cam = bpy.data.objects.new("RearCam", cam_data)
    cam.location = T(*EYE)
    direction = T(*look_target_3js) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    sc.render.resolution_x = RENDER_W
    sc.render.resolution_y = RENDER_H
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 88
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    sc.view_settings.exposure = 0.35

    setup_cycles_cpu(RENDER_SAMPLES, is_final_render=True)
    sc.render.filepath = filepath
    bpy.ops.render.render(write_still=True)

    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)
    size_kb = os.path.getsize(filepath) / 1024.0
    print(f"[NEON-006] Rendered {filepath} ({size_kb:.1f} KB)")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    os.makedirs(OUT_MODELS_DIR, exist_ok=True)
    os.makedirs(OUT_REVIEW_DIR, exist_ok=True)

    clear_scene()
    bake_mats = create_bake_materials()

    opaque_obj = build_opaque_turret()
    for m in bake_mats:
        opaque_obj.data.materials.append(m)

    perspex_obj = build_perspex_cupola()

    opaque_tris = sum(len(p.vertices) - 2 for p in opaque_obj.data.polygons)
    perspex_tris = sum(len(p.vertices) - 2 for p in perspex_obj.data.polygons)
    print(f"[NEON-006] Geometry: opaque={opaque_tris} tris, perspex={perspex_tris} tris, total={opaque_tris + perspex_tris} tris")

    frost_img = generate_frost_texture(OUT_FROST, size=512)
    baked_atlas = bake_colour_atlas(opaque_obj)
    assign_final_materials(opaque_obj, perspex_obj, baked_atlas, frost_img)

    # Export GLB with clean Principled materials before switching perspex to Cycles Transparent mix
    export_glb(opaque_obj, perspex_obj)

    upgrade_perspex_for_cycles_render(perspex_obj, frost_img)
    build_night_backdrop()

    # Still 1: looking straight back (+Z, pitch -0.14 rad) at 50 deg vertical FOV, 2.16:1 (1688x780)
    dz = 10.0
    dy = dz * math.tan(-0.14)
    render_still(OUT_MOCK_REAR, (EYE[0], EYE[1] + dy, EYE[2] + dz), vfov_deg=50.0)

    # Still 2: looking left (+X starboard when facing aft) at the tall oval tail fin & left pair of .303s
    yaw_left = math.radians(66.0)
    render_still(
        OUT_MOCK_SIDE,
        (EYE[0] + math.sin(yaw_left) * 10.0, EYE[1] - 0.12, EYE[2] + math.cos(yaw_left) * 10.0),
        vfov_deg=50.0,
    )


if __name__ == "__main__":
    main()

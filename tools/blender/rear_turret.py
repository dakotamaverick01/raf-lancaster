"""
Headless Blender 4.0 script for NEON-006: Frazer-Nash FN20 rear turret,
four .303 Browning Mk II machine guns, gunner's seat, GM2 reflector sight,
frosted perspex cupola with open clear-vision cut-out, and Lancaster tail
section (aft fuselage, horizontal tailplane, twin elliptical fins & rudders).

All geometry is built in Three.js scene coordinates (+X starboard, +Y up,
+Z aft) and converted to Blender Z-up via T(x, y, z) = (x, -z, y) so glTF
export (export_yup=True) lands directly on VIEWS.rear in src/scene/lanc-inside.js:
    VIEWS.rear = { x: 0.0, y: 1.14, z: 10.64, yaw: PI, pitch: -0.14 }

Pipeline (pure bpy/bmesh/math, zero extra dependencies):
  1. Build detailed FN20 turret + tail section (~12k-16k tris total, 2 meshes).
  2. Auto-unwrap opaque mesh and bake Cycles AO + soft studio fill + material
     base colour into a single 2048x2048 colour atlas.
  3. Generate a 512x512 greyscale edge-frost texture for the perspex panels.
  4. Export assets/models/rear-turret.glb (<= 2 MB) plus
     assets/models/rear-turret-frost.png and assets/models/rear-turret-atlas.jpg.
  5. Render two night-time mock-up stills from VIEWS.rear (78 deg vertical FOV,
     16:9, orange city glow below) to review/NEON-006/mock-rear.jpg and
     review/NEON-006/mock-rear-side.jpg.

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
OUT_MOCK_REAR = os.path.join(OUT_REVIEW_DIR, "mock-rear.jpg")
OUT_MOCK_SIDE = os.path.join(OUT_REVIEW_DIR, "mock-rear-side.jpg")

ATLAS_RES = int(os.environ.get("TURRET_ATLAS_RES", "2048"))
BAKE_SAMPLES = int(os.environ.get("TURRET_BAKE_SAMPLES", "16"))
RENDER_SAMPLES = int(os.environ.get("TURRET_RENDER_SAMPLES", "36"))
RENDER_W = int(os.environ.get("TURRET_RENDER_W", "1280"))
RENDER_H = int(os.environ.get("TURRET_RENDER_H", "720"))

# Turret center in Three.js coordinates (+X starboard, +Y up, +Z aft).
# Centered tightly around VIEWS.rear = (0.0, 1.14, 10.64) so the gunner's head
# is inches from the domed perspex roof and flanked closely by all four .303s.
TX, TY, TZ = 0.0, 1.02, 10.66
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
    """Axis-aligned or Euler-rotated box in Three.js coords."""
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


def add_cylinder(bm, p0, p1, r0, r1=None, segs=16, cap=True, mat_idx=0, smooth=True):
    """Cylinder/frustum from Three.js point p0 to p1."""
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
    """Sweep a circular cross-section along a polyline of Three.js points."""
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
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            p = bpts[i] + (u * math.cos(a) + v * math.sin(a)) * radius
            ring.append(bm.verts.new(p))
        rings.append(ring)

    count = n if closed else n - 1
    for i in range(count):
        rA = rings[i]
        rB = rings[(i + 1) % n]
        for s in range(segs):
            sn = (s + 1) % segs
            try:
                f = bm.faces.new((rA[s], rA[sn], rB[sn], rB[s]))
                f.material_index = mat_idx
                f.smooth = smooth
            except ValueError:
                pass


def add_rect_tube_path(bm, pts_3js, w, h, closed=False, mat_idx=0):
    """Sweep a rectangular cross-section (w x h) along a polyline of Three.js points."""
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
        ring = [bm.verts.new(bpts[i] + u * cx + v * cy) for (cx, cy) in corners]
        rings.append(ring)

    count = n if closed else n - 1
    for i in range(count):
        rA = rings[i]
        rB = rings[(i + 1) % n]
        for s in range(4):
            sn = (s + 1) % 4
            try:
                f = bm.faces.new((rA[s], rA[sn], rB[sn], rB[s]))
                f.material_index = mat_idx
                f.smooth = False
            except ValueError:
                pass


def cupola_pt(theta, y, r_offset=0.0):
    """Point on the FN20 cupola surface in Three.js coordinates.
    theta=0 is straight aft (+Z); theta>0 is starboard (+X, left when looking aft).
    """
    # Tight FN20 cupola: R=0.51 m cylindrical lower wall curving into domed crown above y=1.32
    if y <= 1.32:
        t = max(0.0, min(1.0, (y - 0.62) / (1.32 - 0.62)))
        r = 0.515 - 0.030 * t
    else:
        u = max(0.0, min(1.0, (y - 1.32) / (1.62 - 1.32)))
        r = 0.485 * math.sqrt(max(0.0, 1.0 - u * u))
    r = max(0.004, r + r_offset)
    x = TX + math.sin(theta) * r
    z = TZ + math.cos(theta) * r
    return (x, y, z)


# ---------------------------------------------------------------------------
# Material palette for baking into the single 2K colour atlas
# ---------------------------------------------------------------------------
MAT_DEFS = [
    # 0: RAF Interior Grey-Green (FN20 internal framing, turret ring, bulkhead)
    ("InteriorGreen", (0.165, 0.220, 0.165, 1.0), 0.76, 0.18),
    # 1: Dark Gunmetal / Parkerized Steel (.303 Browning receivers, barrels, cradles)
    ("Gunmetal", (0.060, 0.064, 0.070, 1.0), 0.40, 0.78),
    # 2: Worn Black Painted Metal (reflector sight, control box, switches, slots)
    ("BlackMetal", (0.034, 0.036, 0.042, 1.0), 0.58, 0.35),
    # 3: Metallic Steel / Ammo Chutes (dull aluminium & steel feed tracks)
    ("SteelChute", (0.24, 0.25, 0.26, 1.0), 0.46, 0.72),
    # 4: Brass (cartridge links, firing triggers, fittings)
    ("Brass", (0.54, 0.40, 0.15, 1.0), 0.36, 0.84),
    # 5: Seat Leather / Canvas (padded gunner seat)
    ("Leather", (0.14, 0.085, 0.052, 1.0), 0.80, 0.02),
    # 6: Exterior Night Camo Black (underside fuselage, lower tailplane/fins)
    ("NightBlack", (0.032, 0.034, 0.040, 1.0), 0.84, 0.08),
    # 7: Exterior Dark Green / Earth Camo (upper tailplane & elliptical fins)
    ("CamoUpper", (0.085, 0.098, 0.068, 1.0), 0.80, 0.08),
    # 8: RAF Fin Flash Red (muted wartime dull red)
    ("FinRed", (0.28, 0.060, 0.048, 1.0), 0.78, 0.05),
    # 9: RAF Fin Flash Blue (muted wartime roundel blue)
    ("FinBlue", (0.050, 0.082, 0.20, 1.0), 0.78, 0.05),
    # 10: Rubber / Draught Strip (gun slot seals, oxygen hose, grips)
    ("Rubber", (0.024, 0.024, 0.028, 1.0), 0.90, 0.02),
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
        noise.inputs["Scale"].default_value = 22.0
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (col[0] * 0.78, col[1] * 0.78, col[2] * 0.78, 1.0)
        ramp.color_ramp.elements[1].position = 0.78
        ramp.color_ramp.elements[1].color = (min(1.0, col[0] * 1.20), min(1.0, col[1] * 1.20), min(1.0, col[2] * 1.20), 1.0)

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.26
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 0.68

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
def build_browning_303(bm, gx, gy, gz_breech, pitch_rad=-0.04):
    """Build one authentic slim .303 Browning Mk II machine gun pointing +Z."""
    cp = math.cos(pitch_rad)
    sp = math.sin(pitch_rad)

    def G(lx, ly, lz):
        return (
            gx + lx,
            gy + ly * cp + lz * sp,
            gz_breech - ly * sp + lz * cp,
        )

    side_sign = 1.0 if gx > 0 else -1.0

    # 1. Slim rectangular receiver body: 5.0 cm wide x 6.6 cm tall x 28 cm long
    rc = G(0.0, 0.0, 0.140)
    add_box(bm, rc[0], rc[1], rc[2], 0.050, 0.066, 0.28, rx=-pitch_rad, mat_idx=1)
    # Raised top cover + latch
    tc = G(0.0, 0.036, 0.140)
    add_box(bm, tc[0], tc[1], tc[2], 0.042, 0.010, 0.255, rx=-pitch_rad, mat_idx=1)
    # Rear backplate + buffer tube
    bp = G(0.0, 0.0, -0.008)
    add_box(bm, bp[0], bp[1], bp[2], 0.046, 0.060, 0.016, rx=-pitch_rad, mat_idx=2)
    add_cylinder(bm, G(0.0, -0.008, -0.014), G(0.0, -0.008, -0.042), 0.011, 0.009, segs=10, mat_idx=1)
    # Solenoid firing unit on inboard/rear side
    sol = G(-side_sign * 0.031, -0.010, 0.055)
    add_box(bm, sol[0], sol[1], sol[2], 0.018, 0.028, 0.060, rx=-pitch_rad, mat_idx=2)
    # Feedway throat block on outboard side
    fw = G(side_sign * 0.032, 0.006, 0.175)
    add_box(bm, fw[0], fw[1], fw[2], 0.024, 0.038, 0.072, rx=-pitch_rad, mat_idx=3)
    # Visible brass cartridge belt links entering outboard feedway
    for k in range(3):
        br = G(side_sign * (0.045 + k * 0.008), 0.004 - k * 0.004, 0.175)
        add_box(bm, br[0], br[1], br[2], 0.006, 0.011, 0.058, rx=-pitch_rad, mat_idx=4)

    # 2. Barrel trunnion collar (where barrel meets receiver)
    add_cylinder(bm, G(0.0, 0.004, 0.275), G(0.0, 0.004, 0.340), 0.020, 0.018, segs=12, mat_idx=1)

    # 3. Slim perforated barrel cooling jacket (3.0 cm diameter, 38 cm long)
    add_cylinder(bm, G(0.0, 0.004, 0.335), G(0.0, 0.004, 0.720), 0.0150, 0.0145, segs=14, mat_idx=1)
    # Cooling perforation dark bands along jacket for unmistakable Browning look
    for z_ring in (0.39, 0.45, 0.51, 0.57, 0.63, 0.69):
        add_cylinder(bm, G(0.0, 0.004, z_ring - 0.010), G(0.0, 0.004, z_ring + 0.010), 0.0158, 0.0158, segs=12, mat_idx=2)

    # 4. Slim exposed .303 barrel protruding past jacket (1.65 cm diameter!)
    add_cylinder(bm, G(0.0, 0.004, 0.718), G(0.0, 0.004, 1.010), 0.0084, 0.0078, segs=12, mat_idx=1)

    # 5. Conical flash eliminator at muzzle tip
    add_cylinder(bm, G(0.0, 0.004, 0.995), G(0.0, 0.004, 1.065), 0.0092, 0.0132, segs=12, mat_idx=1)


def build_tail_fin(bm, side):
    """Build one smooth iconic Lancaster elliptical vertical fin & rudder at x = side * 4.45."""
    fx = side * 4.45
    n_u = 36  # smooth elliptical silhouette
    zc, yc = 9.62, 1.24
    az, ay = 1.06, 1.34

    ring_in = []
    ring_out = []
    center_in = bm.verts.new(T(fx - side * 0.072, yc, zc - 0.14))
    center_out = bm.verts.new(T(fx + side * 0.072, yc, zc - 0.14))

    for i in range(n_u):
        ang = 2.0 * math.pi * i / n_u
        ca = math.cos(ang)
        sa = math.sin(ang)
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
        if 0.88 < y_mid < 1.56 and 8.78 < z_mid < 9.18:
            m_idx = 8  # RAF fin flash red
        elif 0.88 < y_mid < 1.56 and 9.18 <= z_mid < 9.54:
            m_idx = 9  # RAF fin flash blue
        elif y_mid < 0.72:
            m_idx = 6  # night black lower
        else:
            m_idx = 7  # dark camo upper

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

    # Rudder hinge vertical line & mass-balance horn detail on inboard face
    add_cylinder(bm, (fx - side * 0.056, 0.14, 9.96), (fx - side * 0.056, 2.34, 9.96), 0.013, 0.013, segs=8, mat_idx=6)
    add_box(bm, fx - side * 0.048, 1.04, 10.44, 0.025, 0.42, 0.12, mat_idx=6)


def build_opaque_turret():
    bm = bmesh.new()

    # =========================================================================
    # 1. FN20 TURRET BASE RING, FLOOR & LOWER DRUM (y = 0.42 .. 0.64)
    # =========================================================================
    add_cylinder(bm, (TX, 0.41, TZ), (TX, 0.45, TZ), 0.53, 0.53, segs=36, cap=True, mat_idx=0, smooth=False)
    ring_pts = [cupola_pt(2.0 * math.pi * i / 36, 0.47, 0.005) for i in range(36)]
    add_tube_path(bm, ring_pts, 0.028, segs=10, closed=True, mat_idx=2)

    skirt_segs = 32
    y_bot, y_top = 0.45, 0.63
    s_bot, s_top = [], []
    for i in range(skirt_segs + 1):
        th = -math.radians(118) + math.radians(236) * i / skirt_segs
        s_bot.append(bm.verts.new(T(*cupola_pt(th, y_bot, 0.008))))
        s_top.append(bm.verts.new(T(*cupola_pt(th, y_top, 0.008))))
    for i in range(skirt_segs):
        f = bm.faces.new((s_bot[i], s_bot[i + 1], s_top[i + 1], s_top[i]))
        f.material_index = 0
        f.smooth = True

    # =========================================================================
    # 2. FN20 CUPOLA STRUCTURAL FRAMING (Interior Green ribs & hoops)
    # =========================================================================
    # Horizontal sill hoop at y = 0.63
    sill_pts = [cupola_pt(math.radians(a), 0.63, -0.004) for a in range(-112, 114, 6)]
    add_rect_tube_path(bm, sill_pts, 0.026, 0.032, mat_idx=0)

    # Upper crown ring at y = 1.38
    crown_pts = [cupola_pt(math.radians(a), 1.38, -0.004) for a in range(-112, 114, 6)]
    add_rect_tube_path(bm, crown_pts, 0.022, 0.026, mat_idx=0)

    # Cut-out lower transom bar (y = 0.85, theta = -21..+21 deg)
    cut_bot = [cupola_pt(math.radians(a), 0.85, -0.004) for a in range(-22, 23, 3)]
    add_rect_tube_path(bm, cut_bot, 0.020, 0.022, mat_idx=0)

    # Side horizontal mid-rails (y = 0.96, theta = 54..112 deg)
    for side in (-1, 1):
        side_rail = [cupola_pt(side * math.radians(a), 0.96, -0.004) for a in range(54, 113, 6)]
        add_rect_tube_path(bm, side_rail, 0.018, 0.020, mat_idx=0)

    # Vertical curved structural ribs (cut-out +-21, gun-panel +-54, side +-84, rear +-110)
    for side in (-1, 1):
        for deg, thick in ((21.0, 0.022), (54.0, 0.022), (84.0, 0.020), (110.0, 0.026)):
            th = side * math.radians(deg)
            rib_pts = [cupola_pt(th, 0.62 + (1.61 - 0.62) * (k / 14.0), -0.005) for k in range(15)]
            add_rect_tube_path(bm, rib_pts, thick, thick * 1.15, mat_idx=0)

    # Central roof hub cap (y = 1.61)
    add_cylinder(bm, (TX, 1.595, TZ), (TX, 1.625, TZ), 0.072, 0.062, segs=16, mat_idx=0, smooth=False)

    # Gun-slot guide rails & black rubber draught strips (theta = +-31.5 and +-40.5 deg)
    for side in (-1, 1):
        for deg in (31.5, 40.5):
            th = side * math.radians(deg)
            slot_pts = [cupola_pt(th, 0.83 + 0.45 * k / 7.0, -0.003) for k in range(8)]
            add_rect_tube_path(bm, slot_pts, 0.010, 0.014, mat_idx=10)
        for yy in (0.83, 1.28):
            cap_pts = [cupola_pt(side * math.radians(a), yy, -0.003) for a in (31.5, 36.0, 40.5)]
            add_rect_tube_path(bm, cap_pts, 0.012, 0.014, mat_idx=2)

    # =========================================================================
    # 3. FOUR SLIM .303 BROWNING MK II MACHINE GUNS + OPEN CRADLE + AMMO CHUTES
    # =========================================================================
    gun_pitch = -0.04
    for side in (-1, 1):
        gx = side * 0.295
        for gy in (1.120, 0.990):
            build_browning_303(bm, gx, gy, 10.76, pitch_rad=gun_pitch)

        # Slim open-frame trunnion bracket (NO giant blinders blocking receivers!)
        # Vertical tie bars fore & aft on outboard side + slim clamp straps
        add_cylinder(bm, (gx + side * 0.036, 0.94, 10.96), (gx + side * 0.036, 1.16, 10.96), 0.011, 0.011, segs=8, mat_idx=1)
        add_cylinder(bm, (gx + side * 0.036, 0.94, 11.06), (gx + side * 0.036, 1.16, 11.06), 0.011, 0.011, segs=8, mat_idx=1)
        add_box(bm, gx, 1.055, 11.02, 0.068, 0.018, 0.055, rx=-gun_pitch, mat_idx=1)
        # Elevation pivot shaft to turret sidewall
        add_cylinder(bm, (gx + side * 0.035, 1.05, 10.98), (side * 0.47, 1.05, 10.92), 0.014, 0.014, segs=10, mat_idx=2)
        # Hydraulic elevation actuator cylinder below lower gun
        add_cylinder(bm, (gx, 0.64, 10.86), (gx, 0.94, 10.96), 0.018, 0.013, segs=10, mat_idx=2)

        # Curved flexible metallic ammunition feed chutes sweeping from fuselage into receivers
        for idx, gy in enumerate((1.120, 0.990)):
            chute_pts = [
                (side * (0.40 + idx * 0.03), 0.56, 10.28),
                (side * (0.44 + idx * 0.02), 0.72, 10.48),
                (side * (0.44 + idx * 0.01), 0.88 + idx * 0.02, 10.70),
                (side * 0.40, gy - 0.02, 10.86),
                (gx + side * 0.042, gy + 0.005, 10.93),
            ]
            add_rect_tube_path(bm, chute_pts, 0.046, 0.016, mat_idx=3)

        # Spent-case / link ejection chute under lower receiver
        eject_pts = [
            (gx, 0.95, 10.94),
            (gx + side * 0.04, 0.80, 10.98),
            (gx + side * 0.07, 0.64, 11.02),
        ]
        add_rect_tube_path(bm, eject_pts, 0.040, 0.024, mat_idx=2)

    # Cross-bar linking left and right gun cradles below sight
    add_cylinder(bm, (-0.295, 0.93, 10.98), (0.295, 0.93, 10.98), 0.012, 0.012, segs=10, mat_idx=2)

    # =========================================================================
    # 4. GM2 MK II REFLECTOR GUNSIGHT & FRAZER-NASH TWIN CONTROL HANDLES
    # =========================================================================
    # Sight mounting bracket rising from cross-bar
    add_cylinder(bm, (0.0, 0.93, 10.98), (0.0, 0.99, 11.02), 0.009, 0.009, segs=8, mat_idx=2)
    # Compact GM2 optical body (dark metal, doesn't obstruct burning city view)
    add_box(bm, 0.0, 0.995, 11.03, 0.052, 0.052, 0.068, mat_idx=2)
    add_cylinder(bm, (0.0, 0.980, 11.04), (0.0, 1.032, 11.04), 0.019, 0.017, segs=12, mat_idx=2)
    # Combiner glass metal side-forks (45-deg frame)
    for side in (-1, 1):
        add_cylinder(bm, (side * 0.028, 1.024, 11.015), (side * 0.028, 1.068, 11.055), 0.0035, 0.0035, segs=6, mat_idx=2)
    add_cylinder(bm, (-0.028, 1.068, 11.055), (0.028, 1.068, 11.055), 0.0035, 0.0035, segs=6, mat_idx=2)

    # Frazer-Nash twin spade-grip control column (clearly visible in lower frame!)
    add_cylinder(bm, (0.0, 0.45, 10.94), (0.0, 0.80, 10.95), 0.020, 0.018, segs=12, mat_idx=2)
    add_box(bm, 0.0, 0.82, 10.96, 0.11, 0.085, 0.075, mat_idx=2)
    for side in (-1, 1):
        add_cylinder(bm, (side * 0.055, 0.83, 10.96), (side * 0.118, 0.84, 10.92), 0.011, 0.011, segs=8, mat_idx=2)
        add_cylinder(bm, (side * 0.118, 0.78, 10.91), (side * 0.118, 0.89, 10.93), 0.013, 0.013, segs=10, mat_idx=10)
        add_box(bm, side * 0.102, 0.84, 10.945, 0.011, 0.032, 0.013, mat_idx=4)

    # Footrest stirrups on turret floor
    for side in (-1, 1):
        add_box(bm, side * 0.16, 0.475, 10.86, 0.10, 0.018, 0.14, rx=-0.25, mat_idx=2)

    # =========================================================================
    # 5. GUNNER'S SEAT, WALL FITTINGS & REAR ACCESS BULKHEAD
    # =========================================================================
    add_box(bm, 0.0, 0.50, 10.50, 0.36, 0.06, 0.34, mat_idx=5)
    add_box(bm, 0.0, 0.72, 10.33, 0.34, 0.40, 0.055, rx=0.14, mat_idx=5)
    add_box(bm, 0.0, 0.72, 10.29, 0.38, 0.44, 0.020, rx=0.14, mat_idx=0)
    for side in (-1, 1):
        add_box(bm, side * 0.18, 0.57, 10.46, 0.025, 0.16, 0.30, mat_idx=0)

    # Wall fittings: oxygen regulator (-X) & intercom box (+X)
    add_box(bm, -0.44, 0.80, 10.64, 0.05, 0.11, 0.09, ry=0.25, mat_idx=2)
    add_box(bm, 0.44, 0.80, 10.64, 0.05, 0.10, 0.11, ry=-0.25, mat_idx=2)
    hose_pts = [(-0.42, 0.74, 10.62), (-0.40, 0.62, 10.68), (-0.30, 0.54, 10.64)]
    add_tube_path(bm, hose_pts, 0.012, segs=8, mat_idx=10)

    # Rear bulkhead & twin sliding turret doors (z = 10.04)
    add_box(bm, 0.0, 1.00, 10.04, 1.14, 1.20, 0.06, mat_idx=0)
    add_box(bm, 0.0, 1.00, 10.075, 0.018, 1.10, 0.018, mat_idx=2)
    for side in (-1, 1):
        add_box(bm, side * 0.08, 0.96, 10.08, 0.022, 0.12, 0.022, mat_idx=3)

    # =========================================================================
    # 6. AFT FUSELAGE, HORIZONTAL TAILPLANE & TWIN ELLIPTICAL LANCASTER FINS
    # =========================================================================
    f_rings = []
    z_stations = [5.4, 6.6, 7.8, 8.9, 9.72, 10.10]
    rx_stations = [0.78, 0.72, 0.65, 0.58, 0.54, 0.52]
    ry_stations = [0.96, 0.88, 0.78, 0.68, 0.60, 0.56]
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
            m_idx = 7 if math.sin(ang) > 0.15 else 6
            f = bm.faces.new((rA[s], rA[sn], rB[sn], rB[s]))
            f.material_index = m_idx
            f.smooth = True

    # Horizontal tailplane (airfoil profile, span 8.9 m, z = 8.70..10.30, y = 1.04)
    airfoil_profile = [
        (0.00, 0.000), (0.08, 0.048), (0.25, 0.072), (0.50, 0.062),
        (0.78, 0.032), (1.00, 0.006), (0.78, -0.032), (0.50, -0.062),
        (0.25, -0.072), (0.08, -0.048),
    ]
    tp_x = [-4.45, -2.50, -0.58, 0.58, 2.50, 4.45]
    tp_rings = []
    for xst in tp_x:
        chord = 1.50 if abs(xst) > 3.5 else 1.74
        z_le = 8.72 + (1.74 - chord) * 0.45
        ring = [bm.verts.new(T(xst, 1.04 + v * (chord / 1.65), z_le + u * chord)) for (u, v) in airfoil_profile]
        tp_rings.append(ring)

    n_af = len(airfoil_profile)
    for i in range(len(tp_rings) - 1):
        rA, rB = tp_rings[i], tp_rings[i + 1]
        for s in range(n_af):
            sn = (s + 1) % n_af
            m_idx = 7 if s < n_af // 2 else 6
            f = bm.faces.new((rA[s], rB[s], rB[sn], rA[sn]))
            f.material_index = m_idx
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
# Build Perspex Cupola (with Open Centre Cut-Out & Gun Slots)
# ---------------------------------------------------------------------------
def add_cupola_pane(bm, uv_layer, th0, th1, y0, y1, seg_t=6, seg_y=6, r_off=0.0):
    grid = []
    for j in range(seg_y + 1):
        v = j / seg_y
        yy = y0 + (y1 - y0) * v
        row = []
        for i in range(seg_t + 1):
            u = i / seg_t
            th = th0 + (th1 - th0) * u
            row.append(bm.verts.new(T(*cupola_pt(th, yy, r_off))))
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


def build_perspex_cupola():
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Lower centre pane BELOW the open clear-vision cut-out (y = 0.635..0.845, theta = -21..+21)
    add_cupola_pane(bm, uv_layer, math.radians(-20.5), math.radians(20.5), 0.635, 0.845, 6, 4)

    # Note: y = 0.85..1.38, theta = -21..+21 is OPEN (clear-vision cut-out!)

    # 2. Gun-slot bays (theta = +-21..+-54 deg), split around gun slots (+-31.5..+-40.5, y = 0.83..1.28)
    for side in (-1, 1):
        a0, a1 = sorted((side * math.radians(21.5), side * math.radians(31.5)))
        b0, b1 = sorted((side * math.radians(40.5), side * math.radians(53.5)))
        c0, c1 = sorted((side * math.radians(21.5), side * math.radians(53.5)))
        add_cupola_pane(bm, uv_layer, a0, a1, 0.83, 1.28, 3, 6)
        add_cupola_pane(bm, uv_layer, b0, b1, 0.83, 1.28, 4, 6)
        add_cupola_pane(bm, uv_layer, c0, c1, 0.635, 0.83, 6, 4)
        add_cupola_pane(bm, uv_layer, c0, c1, 1.28, 1.375, 6, 3)

        # 3. Side panels (theta = +-54..+-84 and +-84..+-110), lower & upper panes
        for d0, d1 in ((54.5, 83.5), (84.5, 109.5)):
            t0, t1 = sorted((side * math.radians(d0), side * math.radians(d1)))
            add_cupola_pane(bm, uv_layer, t0, t1, 0.635, 0.955, 6, 5)
            add_cupola_pane(bm, uv_layer, t0, t1, 0.965, 1.375, 6, 6)

    # 4. Domed roof crown panes (y = 1.385..1.605)
    roof_sectors = [(-109, -84), (-84, -54), (-54, -21), (-21, 21), (21, 54), (54, 84), (84, 109)]
    for d0, d1 in roof_sectors:
        add_cupola_pane(bm, uv_layer, math.radians(d0 + 0.6), math.radians(d1 - 0.6), 1.385, 1.602, 6, 5)

    # 5. Small angled GM2 reflector sight combiner glass (crystal clear center)
    c00 = bm.verts.new(T(-0.026, 1.024, 11.017))
    c10 = bm.verts.new(T(0.026, 1.024, 11.017))
    c11 = bm.verts.new(T(0.026, 1.066, 11.055))
    c01 = bm.verts.new(T(-0.026, 1.066, 11.055))
    f = bm.faces.new((c00, c10, c11, c01))
    for loop, uv in zip(f.loops, ((0.44, 0.44), (0.56, 0.44), (0.56, 0.56), (0.44, 0.56))):
        loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("RearTurret_Perspex")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("RearTurret_Perspex", mesh)
    bpy.context.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Procedural 512x512 Greyscale Edge-Frost Texture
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
        + _vnoise(x * 2.2, y * 2.2) * 0.28
        + _vnoise(x * 4.8, y * 4.8) * 0.14
        + _vnoise(x * 10.5, y * 10.5) * 0.08
    )


def generate_frost_texture(filepath, size=512):
    """Edge-only crystalline rime frost greyscale PNG (clear center <= 0.03, frosty rim)."""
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

            n1 = _fbm(u * 12.0, v * 12.0)
            n2 = _fbm(u * 38.0 + 4.7, v * 38.0 + 2.3)
            crystal = n2 ** 1.4

            # Crisp feathery rime frost encroaching 6-18% inward from edges, deeper in corners
            edge_band = 1.0 - min(1.0, max(0.0, (edge_dist - 0.010) / (0.095 + n1 * 0.095)))
            corner_band = 1.0 - min(1.0, max(0.0, (corner_dist - 0.025) / (0.18 + n1 * 0.12)))
            mask = max(edge_band ** 1.7, (corner_band ** 1.7) * 0.94)

            val = min(1.0, 0.025 + mask * (0.62 + 0.36 * crystal))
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
# Cycles AO + Soft Fill Baking into Single 2048^2 Colour Atlas
# ---------------------------------------------------------------------------
def setup_cycles_cpu(samples, denoise=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = denoise
    if denoise:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 6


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
    bg.inputs["Color"].default_value = (0.86, 0.89, 0.94, 1.0)
    bg.inputs["Strength"].default_value = 0.92
    bpy.context.scene.world = world

    light_data = bpy.data.lights.new("BakeFill", type="SUN")
    light_data.energy = 1.65
    light_obj = bpy.data.objects.new("BakeFill", light_data)
    light_obj.rotation_euler = Euler((math.radians(42), math.radians(20), math.radians(35)), "XYZ")
    bpy.context.collection.objects.link(light_obj)

    setup_cycles_cpu(BAKE_SAMPLES, denoise=False)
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
    # 1. Single baked PBR material for ALL opaque geometry (1 draw call!)
    mat_opaque = bpy.data.materials.new("FN20_Opaque_Baked")
    mat_opaque.use_nodes = True
    nt = mat_opaque.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.64
    bsdf.inputs["Metallic"].default_value = 0.30

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = baked_atlas
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    opaque_obj.data.materials.clear()
    opaque_obj.data.materials.append(mat_opaque)
    for poly in opaque_obj.data.polygons:
        poly.material_index = 0

    # 2. Single frosted perspex material (see-through, icy edge-only frost, no refraction)
    mat_glass = bpy.data.materials.new("FN20_Perspex_Frosted")
    mat_glass.use_nodes = True
    mat_glass.blend_method = "BLEND"
    nt = mat_glass.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.88, 0.94, 1.0, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.0  # no refraction

    tex_f = nt.nodes.new("ShaderNodeTexImage")
    tex_f.image = frost_img
    tex_f.image.colorspace_settings.name = "Non-Color"

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["To Min"].default_value = 0.10
    rough_map.inputs["To Max"].default_value = 0.94

    alpha_map = nt.nodes.new("ShaderNodeMapRange")
    alpha_map.inputs["To Min"].default_value = 0.03
    alpha_map.inputs["To Max"].default_value = 0.86

    nt.links.new(tex_f.outputs["Color"], rough_map.inputs["Value"])
    nt.links.new(tex_f.outputs["Color"], alpha_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(alpha_map.outputs["Result"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    perspex_obj.data.materials.clear()
    perspex_obj.data.materials.append(mat_glass)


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
# Night-time Mock-Up Stills (78 deg vertical FOV, 16:9, night sky + orange glow below)
# ---------------------------------------------------------------------------
def build_night_backdrop():
    """Night sky dome (deep midnight navy above, warm smoky glow near horizon)
    + burning blacked-out city below and behind (+Z aft, -Y down)."""
    # 1. Night sky world: map Generated Z from [-0.20, 0.25] -> [0, 1]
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
    mr.inputs["From Min"].default_value = -0.22
    mr.inputs["From Max"].default_value = 0.22
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e0 = ramp.color_ramp.elements[0]
    e0.position = 0.0  # well below horizon: dark ground with smoky orange haze
    e0.color = (0.045, 0.012, 0.004, 1.0)
    e1 = ramp.color_ramp.elements[1]
    e1.position = 0.44  # horizon glow from distant burning city
    e1.color = (0.090, 0.026, 0.007, 1.0)
    e2 = ramp.color_ramp.elements.new(0.62)  # low night sky
    e2.color = (0.008, 0.014, 0.032, 1.0)
    e3 = ramp.color_ramp.elements.new(1.0)   # upper night sky
    e3.color = (0.002, 0.005, 0.016, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bpy.context.scene.world = world

    # 2. Burning blacked-out city ground plane far below & behind (+Z aft, -Y down)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    p00 = bm.verts.new(T(-160.0, -34.0, 28.0))
    p10 = bm.verts.new(T(160.0, -34.0, 28.0))
    p11 = bm.verts.new(T(160.0, -34.0, 220.0))
    p01 = bm.verts.new(T(-160.0, -34.0, 220.0))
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
    cmat.blend_method = "BLEND"
    nt = cmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 5.5
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_big = nt.nodes.new("ShaderNodeTexNoise")
    n_big.inputs["Scale"].default_value = 7.0
    n_big.inputs["Detail"].default_value = 8.0
    n_big.inputs["Roughness"].default_value = 0.65

    n_hot = nt.nodes.new("ShaderNodeTexNoise")
    n_hot.inputs["Scale"].default_value = 34.0
    n_hot.inputs["Detail"].default_value = 6.0

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"

    # Radial mask so fires cluster organically in the target zone with zero hard edges!
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-0.5, -0.42, 0.0)
    mp.inputs["Scale"].default_value = (2.1, 2.1, 1.0)

    mult2 = nt.nodes.new("ShaderNodeMath")
    mult2.operation = "MULTIPLY"

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.07
    ramp.color_ramp.elements[0].color = (0.002, 0.002, 0.004, 1.0)
    ramp.color_ramp.elements[1].position = 0.20
    ramp.color_ramp.elements[1].color = (0.48, 0.09, 0.008, 1.0)
    eh = ramp.color_ramp.elements.new(0.36)
    eh.color = (1.0, 0.36, 0.03, 1.0)
    ew = ramp.color_ramp.elements.new(0.54)
    ew.color = (1.0, 0.84, 0.32, 1.0)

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

    # 3. Night lighting rig (3 lights matching scene's budget feel!)
    # Moonlight from high starboard-aft (cool silver-blue rim on barrels, frost, tail fin)
    moon_d = bpy.data.lights.new("MoonLight", type="SUN")
    moon_d.energy = 1.45
    moon_d.color = (0.58, 0.74, 1.0)
    moon_d.angle = math.radians(3.5)
    moon = bpy.data.objects.new("MoonLight", moon_d)
    moon.rotation_euler = Euler((math.radians(48), math.radians(-22), math.radians(145)), "XYZ")
    bpy.context.collection.objects.link(moon)

    # Warm orange city fire underglow from below & aft (+Z, -Y)
    fire_d = bpy.data.lights.new("CityFireGlow", type="AREA")
    fire_d.energy = 1400.0
    fire_d.color = (1.0, 0.36, 0.08)
    fire_d.size = 7.0
    fire = bpy.data.objects.new("CityFireGlow", fire_d)
    fire.location = T(0.6, -4.5, 16.5)
    direction = T(0.0, 1.08, 10.66) - fire.location
    fire.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(fire)

    # Subtle warm red-amber turret interior lamp behind/above gunner
    lamp_d = bpy.data.lights.new("TurretLamp", type="POINT")
    lamp_d.energy = 5.5
    lamp_d.color = (1.0, 0.42, 0.16)
    lamp_d.shadow_soft_size = 0.10
    lamp = bpy.data.objects.new("TurretLamp", lamp_d)
    lamp.location = T(0.0, 1.42, 10.32)
    bpy.context.collection.objects.link(lamp)


def render_still(filepath, look_target_3js, vfov_deg=78.0):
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
    sc.view_settings.exposure = 0.45

    # Try OIDN denoising for clean night shadows; fall back silently if unavailable
    try:
        setup_cycles_cpu(RENDER_SAMPLES, denoise=True)
    except Exception:
        setup_cycles_cpu(RENDER_SAMPLES, denoise=False)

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

    export_glb(opaque_obj, perspex_obj)

    build_night_backdrop()

    # Still 1: looking straight back (+Z, pitch -0.14 rad) through open cut-out at burning city
    dz = 10.0
    dy = dz * math.tan(-0.14)
    render_still(OUT_MOCK_REAR, (EYE[0], EYE[1] + dy, EYE[2] + dz), vfov_deg=78.0)

    # Still 2: looking left (+X starboard when facing aft) at the twin tail fin and left pair of .303s
    yaw_left = math.radians(66.0)
    render_still(
        OUT_MOCK_SIDE,
        (EYE[0] + math.sin(yaw_left) * 10.0, EYE[1] - 0.30, EYE[2] + math.cos(yaw_left) * 10.0),
        vfov_deg=78.0,
    )


if __name__ == "__main__":
    main()

"""
Headless Blender 4.0 script for NEON-014 (split from NEON-006): Frazer-Nash FN20 rear turret
split into rotating turret parts (Turret_Opaque, Turret_Perspex) with origin at the turret
ring centre, and fixed tail section (Tail_Opaque: aft fuselage, closed bulkhead/fairing ring,
horizontal tailplane, twin oval fins & hinged rudders).

All geometry is built in Three.js scene coordinates (+X starboard, +Y up,
+Z aft) and converted to Blender Z-up via T(x, y, z) = (x, -z, y) so glTF
export (export_yup=True) lands directly on VIEWS.rear in src/scene/lanc-inside.js:
    VIEWS.rear = { x: 0.0, y: 1.17, z: 10.64, yaw: PI, pitch: -0.16 }

Run from repo root:
    blender --background --python tools/blender/rear_turret.py
    TURRET_SKIP_RENDER=1 blender --background --python tools/blender/rear_turret.py  # bake + GLB only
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
OUT_REVIEW_DIR = os.path.join(REPO_ROOT, "review", "NEON-014")
OUT_GLB = os.path.join(OUT_MODELS_DIR, "rear-turret.glb")
OUT_ATLAS = os.path.join(OUT_MODELS_DIR, "rear-turret-atlas.jpg")
OUT_FROST = os.path.join(OUT_MODELS_DIR, "rear-turret-frost.png")

ATLAS_RES = int(os.environ.get("TURRET_ATLAS_RES", "2048"))
BAKE_SAMPLES = int(os.environ.get("TURRET_BAKE_SAMPLES", "12"))
RENDER_SAMPLES = int(os.environ.get("TURRET_RENDER_SAMPLES", "32"))
RENDER_W = int(os.environ.get("TURRET_RENDER_W", "844"))
RENDER_H = int(os.environ.get("TURRET_RENDER_H", "390"))
SKIP_RENDER = os.environ.get("TURRET_SKIP_RENDER", "0") == "1"

# Turret centre / vertical turning axis in Three.js coordinates (+X starboard, +Y up, +Z aft)
TX, TY, TZ = 0.0, 1.02, 10.68
TURRET_ORIGIN = (TX, 0.45, TZ)  # centre of the turret base ring
EYE = (0.0, 1.17, 10.64)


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
        rings.append([
            bm.verts.new(bpts[i] + (u * math.cos(2.0 * math.pi * s / segs) + v * math.sin(2.0 * math.pi * s / segs)) * radius)
            for s in range(segs)
        ])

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
    """Continuously rounded FN20 perspex cupola profile (elliptical dome, no boxy corners!).
    theta=0 is straight aft (+Z); theta>0 is starboard (+X, left when facing aft).
    """
    # Smooth super-ellipsoidal dome from y=0.62 (r=0.51) curving continuously to apex y=1.58
    u = max(0.0, min(1.0, (y - 0.62) / (1.58 - 0.62)))
    # Smoothly rounded shoulder + domed top (no flat wall / sharp crease)
    r = 0.515 * ((max(0.0, 1.0 - (u ** 2.35))) ** 0.48)
    r = max(0.004, r + r_offset)
    return (TX + math.sin(theta) * r, y, TZ + math.cos(theta) * r)


# ---------------------------------------------------------------------------
# Material palette for baking into the single 2K colour atlas
# ---------------------------------------------------------------------------
MAT_DEFS = [
    # 0: Matt Dark Charcoal / RAF Interior Grey-Green darkened for night
    ("InteriorMatt", (0.068, 0.080, 0.072, 1.0), 0.86, 0.14),
    # 1: Dark Parkerized Gunmetal (.303 Browning receivers & barrels)
    ("Gunmetal", (0.062, 0.066, 0.074, 1.0), 0.46, 0.72),
    # 2: Matt Black Hardware (sight body, control column, switches, slot seals)
    ("MattBlack", (0.026, 0.028, 0.032, 1.0), 0.80, 0.22),
    # 3: Worn Steel / Aluminium (ammo feed chutes, cocking handles, bolts)
    ("WornSteel", (0.19, 0.20, 0.21, 1.0), 0.50, 0.65),
    # 4: Brass (.303 cartridge belts, triggers)
    ("Brass", (0.62, 0.45, 0.16, 1.0), 0.38, 0.82),
    # 5: Dark Seat Leather / Canvas
    ("Leather", (0.095, 0.060, 0.038, 1.0), 0.86, 0.02),
    # 6: Exterior Matt Night Black (underside fuselage, lower tailplane/fins)
    ("NightBlack", (0.020, 0.022, 0.026, 1.0), 0.95, 0.02),
    # 7: Exterior Dark Matt Green/Earth Camo (upper fuselage, tailplane & oval fins)
    ("CamoUpper", (0.048, 0.056, 0.038, 1.0), 0.94, 0.02),
    # 8: Muted Wartime RAF Fin Flash Red (dark matt)
    ("FinRed", (0.18, 0.038, 0.032, 1.0), 0.92, 0.02),
    # 9: Muted Wartime RAF Fin Flash Blue (dark matt)
    ("FinBlue", (0.034, 0.055, 0.13, 1.0), 0.92, 0.02),
    # 10: Black Rubber (draught strips, grips, oxygen hose)
    ("Rubber", (0.018, 0.018, 0.020, 1.0), 0.94, 0.0),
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
        ramp.color_ramp.elements[1].color = (min(1.0, col[0] * 1.24), min(1.0, col[1] * 1.24), min(1.0, col[2] * 1.24), 1.0)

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
    """Build one slim .303 Browning Mk II pushed cleanly forward of the eye (z_breech=10.88)
    so receivers, cocking handles, brass ammo belts, and slim barrels all read clearly."""
    cp = math.cos(pitch_rad)
    sp = math.sin(pitch_rad)

    def G(lx, ly, lz):
        return (
            gx + lx,
            gy + ly * cp + lz * sp,
            gz_breech - ly * sp + lz * cp,
        )

    # 1. Slim receiver body: 4.2 cm wide x 5.2 cm tall x 25 cm long (no bulky slab!)
    rc = G(0.0, 0.0, 0.125)
    add_box(bm, rc[0], rc[1], rc[2], 0.042, 0.052, 0.25, rx=-pitch_rad, mat_idx=1)
    # Raised top cover plate + hinged latch
    tc = G(0.0, 0.029, 0.125)
    add_box(bm, tc[0], tc[1], tc[2], 0.034, 0.007, 0.225, rx=-pitch_rad, mat_idx=1)
    latch = G(0.0, 0.035, 0.030)
    add_box(bm, latch[0], latch[1], latch[2], 0.020, 0.008, 0.026, rx=-pitch_rad, mat_idx=3)
    # Rear backplate + buffer tube
    bp = G(0.0, 0.0, -0.006)
    add_box(bm, bp[0], bp[1], bp[2], 0.038, 0.048, 0.013, rx=-pitch_rad, mat_idx=2)
    add_cylinder(bm, G(0.0, -0.004, -0.010), G(0.0, -0.004, -0.036), 0.009, 0.007, segs=10, mat_idx=3)

    # Prominent steel cocking handle (inboard on inner gun, top-outboard on outer gun)
    ch_side = -side_sign if not is_outer else side_sign
    add_cylinder(bm, G(ch_side * 0.020, 0.012, 0.075), G(ch_side * 0.048, 0.018, 0.070), 0.0042, 0.0042, segs=8, mat_idx=3)
    add_cylinder(bm, G(ch_side * 0.046, 0.006, 0.070), G(ch_side * 0.046, 0.030, 0.070), 0.0075, 0.0075, segs=8, mat_idx=3)

    # Feedway throat + visible draping brass .303 cartridge belt (7 gleaming cartridges!)
    fw = G(side_sign * 0.024, 0.004, 0.150)
    add_box(bm, fw[0], fw[1], fw[2], 0.016, 0.028, 0.062, rx=-pitch_rad, mat_idx=3)
    for k in range(7):
        dx = side_sign * (0.030 + k * 0.0085)
        dy = 0.006 - (k * k) * 0.0036
        dz = 0.150 - k * 0.0025
        add_cylinder(bm, G(dx, dy, dz - 0.026), G(dx, dy, dz + 0.026), 0.0042, 0.0035, segs=8, mat_idx=4)
        lk = G(dx, dy, dz - 0.003)
        add_box(bm, lk[0], lk[1], lk[2], 0.0055, 0.0085, 0.015, rx=-pitch_rad, mat_idx=2)

    # 2. Barrel trunnion collar
    add_cylinder(bm, G(0.0, 0.004, 0.248), G(0.0, 0.004, 0.310), 0.017, 0.015, segs=12, mat_idx=1)

    # 3. Slim perforated barrel cooling jacket (2.8 cm diameter, 38 cm long)
    add_cylinder(bm, G(0.0, 0.004, 0.306), G(0.0, 0.004, 0.685), 0.0140, 0.0135, segs=14, mat_idx=1)
    for z_ring in (0.36, 0.42, 0.48, 0.54, 0.60, 0.66):
        add_cylinder(bm, G(0.0, 0.004, z_ring - 0.008), G(0.0, 0.004, z_ring + 0.008), 0.0149, 0.0149, segs=12, mat_idx=2)

    # 4. Slim exposed .303 barrel (1.55 cm diameter) + conical flash eliminator
    add_cylinder(bm, G(0.0, 0.004, 0.683), G(0.0, 0.004, 0.960), 0.0078, 0.0072, segs=12, mat_idx=1)
    add_cylinder(bm, G(0.0, 0.004, 0.946), G(0.0, 0.004, 1.015), 0.0085, 0.0122, segs=12, mat_idx=1)


def build_tail_fin(bm, side):
    """Real 3D ~16 cm thick Lancaster oval vertical stabilizer + physically separate
    hinged rudder (hinge gap, mass balance, trim tab & actuator horn), dark matt camo."""
    fx = side * 4.20
    zc, yc = 9.48, 1.24
    az, ay = 1.06, 1.40
    z_hinge = 9.86  # rudder hinge line (~68% chord)

    def oval_z_bounds(y):
        dy = (y - yc) / ay
        if abs(dy) >= 0.999:
            return zc, zc
        dz = az * math.sqrt(max(0.0, 1.0 - (abs(dy) ** 2.15)))
        return zc - dz, zc + dz

    def airfoil_half_t(u):
        # Symmetric NACA-0014-like thickness (~16 cm max thickness at 30% chord)
        u = max(0.0, min(1.0, u))
        return 0.082 * (2.969 * math.sqrt(u) - 1.260 * u - 3.516 * u * u + 2.843 * u ** 3 - 1.015 * u ** 4) / 0.60

    def build_lofted_surface(y_vals, z_fn, mat_fn):
        """Loft a closed airfoil-sectioned surface along y_vals."""
        n_c = 10  # chordwise stations per side
        rings = []
        for y in y_vals:
            z0, z1 = z_fn(y)
            chord = max(0.04, z1 - z0)
            ring = []
            # Inboard side (LE -> TE), then outboard side (TE -> LE)
            for k in range(n_c + 1):
                u = k / n_c
                z = z0 + u * chord
                # Thickness scales gently near oval tips
                tip_scale = math.sqrt(max(0.08, 1.0 - ((y - yc) / (ay * 1.02)) ** 2))
                ht = max(0.006, airfoil_half_t(u) * tip_scale)
                ring.append(bm.verts.new(T(fx - side * ht, y, z)))
            for k in range(n_c - 1, 0, -1):
                u = k / n_c
                z = z0 + u * chord
                tip_scale = math.sqrt(max(0.08, 1.0 - ((y - yc) / (ay * 1.02)) ** 2))
                ht = max(0.006, airfoil_half_t(u) * tip_scale)
                ring.append(bm.verts.new(T(fx + side * ht, y, z)))
            rings.append((y, z0, z1, ring))

        n_r = len(rings[0][3])
        for i in range(len(rings) - 1):
            yA, z0A, z1A, rA = rings[i]
            yB, z0B, z1B, rB = rings[i + 1]
            ym = 0.5 * (yA + yB)
            for s in range(n_r):
                sn = (s + 1) % n_r
                # Approximate chord z of face center
                u_approx = (s if s <= n_c else (2 * n_c - s)) / n_c
                zm = z0A + u_approx * (z1A - z0A)
                try:
                    f = bm.faces.new((rA[s], rA[sn], rB[sn], rB[s]))
                    f.material_index = mat_fn(ym, zm)
                    f.smooth = True
                except ValueError:
                    pass
        # Cap top and bottom ends
        for end_ring in (rings[0][3], list(reversed(rings[-1][3]))):
            try:
                f = bm.faces.new(end_ring)
                f.material_index = 6
                f.smooth = False
            except ValueError:
                pass

    def fin_mat(y, z):
        if 0.88 < y < 1.54 and 8.70 < z < 9.08:
            return 8  # dark matt RAF red
        if 0.88 < y < 1.54 and 9.08 <= z < 9.44:
            return 9  # dark matt RAF blue
        return 6 if y < 0.72 else 7

    # 1. Fixed vertical stabilizer (forward of hinge line z = z_hinge - 0.025)
    n_y = 18
    y_fin = [yc - ay * 0.96 + (2.0 * ay * 0.96) * (i / (n_y - 1)) for i in range(n_y)]
    build_lofted_surface(
        y_fin,
        lambda y: (oval_z_bounds(y)[0], min(oval_z_bounds(y)[1], z_hinge - 0.022)),
        fin_mat,
    )

    # 2. Physically separate hinged rudder (aft of hinge gap z = z_hinge + 0.018)
    y_rud = [yc - ay * 0.86 + (2.0 * ay * 0.86) * (i / 14.0) for i in range(15)]
    build_lofted_surface(
        y_rud,
        lambda y: (max(oval_z_bounds(y)[0] + 0.05, z_hinge + 0.018), oval_z_bounds(y)[1]),
        lambda y, z: 6 if y < 0.72 else 7,
    )

    # 3. Hinge torque tube inside gap + protruding rudder trim tab & actuator horn
    add_cylinder(bm, (fx, yc - ay * 0.80, z_hinge), (fx, yc + ay * 0.80, z_hinge), 0.018, 0.018, segs=8, mat_idx=2)
    # Trim tab at rudder trailing edge (y = 0.74..1.34)
    add_box(bm, fx - side * 0.012, 1.04, 10.50, 0.024, 0.56, 0.14, ry=side * 0.06, mat_idx=6)
    # Trim tab actuator rod & fairing on inboard face
    add_cylinder(bm, (fx - side * 0.048, 1.04, 10.22), (fx - side * 0.026, 1.04, 10.46), 0.008, 0.006, segs=6, mat_idx=2)


def set_object_origin(bm, name, origin_3js=None):
    """Finalize bmesh into a Blender object; if origin_3js is set, shift mesh verts
    into local space around that origin and place obj.location there."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    origin_bl = T(*origin_3js) if origin_3js is not None else Vector((0.0, 0.0, 0.0))
    if origin_3js is not None:
        bmesh.ops.translate(bm, verts=bm.verts, vec=-origin_bl)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin_bl
    bpy.context.collection.objects.link(obj)
    return obj


def build_turret_opaque():
    """Everything opaque that turns with the FN20 rear turret.
    Origin = TURRET_ORIGIN (centre of the turret ring, vertical turning axis)."""
    bm = bmesh.new()

    # =========================================================================
    # 1. FN20 TURRET BASE RING, FLOOR & FULL 360-DEG LOWER DRUM (y = 0.41..0.63)
    # =========================================================================
    add_cylinder(bm, (TX, 0.41, TZ), (TX, 0.45, TZ), 0.53, 0.53, segs=28, cap=True, mat_idx=0, smooth=False)
    ring_pts = [cupola_pt(2.0 * math.pi * i / 28, 0.47, 0.005) for i in range(28)]
    add_tube_path(bm, ring_pts, 0.024, segs=8, closed=True, mat_idx=2)

    # Full 360-degree lower metal skirt drum so swinging ±90 deg never exposes an open gap
    skirt_segs = 28
    s_bot = [bm.verts.new(T(*cupola_pt(2.0 * math.pi * i / skirt_segs, 0.45, 0.008))) for i in range(skirt_segs)]
    s_top = [bm.verts.new(T(*cupola_pt(2.0 * math.pi * i / skirt_segs, 0.63, 0.008))) for i in range(skirt_segs)]
    for i in range(skirt_segs):
        inext = (i + 1) % skirt_segs
        f = bm.faces.new((s_bot[i], s_bot[inext], s_top[inext], s_top[i]))
        f.material_index = 0
        f.smooth = True

    # =========================================================================
    # 2. CURVED METAL REAR FAIRING / SLIDING ENTRY DOORS (theta = 110..250 deg)
    #    Closes the forward side of the rotating cupola behind the gunner's back
    #    so swinging ±70..±90 deg never opens a hole into the turret or fuselage.
    # =========================================================================
    n_back_t = 12
    n_back_y = 6
    back_grid = []
    for j in range(n_back_y + 1):
        v = j / n_back_y
        yy = 0.63 + (1.572 - 0.63) * v
        row = []
        for i in range(n_back_t + 1):
            u = i / n_back_t
            th = math.radians(110.0 + 140.0 * u)
            row.append(bm.verts.new(T(*cupola_pt(th, yy, 0.004))))
        back_grid.append(row)
    for j in range(n_back_y):
        for i in range(n_back_t):
            f = bm.faces.new((back_grid[j][i], back_grid[j][i + 1], back_grid[j + 1][i + 1], back_grid[j + 1][i]))
            f.material_index = 0
            f.smooth = True

    # Vertical sliding-door seam & twin steel door handles on the inside of the curved rear doors
    seam_pts = [cupola_pt(math.pi, 0.64 + (1.42 - 0.64) * (k / 6.0), -0.008) for k in range(7)]
    add_rect_tube_path(bm, seam_pts, 0.014, 0.014, mat_idx=2)
    for side in (-1, 1):
        hx, hy, hz = cupola_pt(math.pi + side * math.radians(9.0), 0.96, -0.022)
        add_box(bm, hx, hy, hz, 0.018, 0.11, 0.018, mat_idx=3)

    # =========================================================================
    # 3. ROUNDED CUPOLA SLIM METAL STRIPS (<= 1.8 cm wide, following cupola curve!)
    # =========================================================================
    sill_pts = [cupola_pt(math.radians(a), 0.63, -0.002) for a in range(-112, 114, 8)]
    add_rect_tube_path(bm, sill_pts, 0.018, 0.020, mat_idx=0)

    crown_pts = [cupola_pt(math.radians(a), 1.35, -0.002) for a in range(-112, 114, 8)]
    add_rect_tube_path(bm, crown_pts, 0.015, 0.017, mat_idx=0)

    cut_bot = [cupola_pt(math.radians(a), 0.95, -0.002) for a in range(-17, 18, 4)]
    add_rect_tube_path(bm, cut_bot, 0.012, 0.014, mat_idx=2)
    cut_top = [cupola_pt(math.radians(a), 1.35, -0.002) for a in range(-17, 18, 4)]
    add_rect_tube_path(bm, cut_top, 0.012, 0.014, mat_idx=2)

    for side in (-1, 1):
        side_rail = [cupola_pt(side * math.radians(a), 0.96, -0.002) for a in range(56, 113, 8)]
        add_rect_tube_path(bm, side_rail, 0.014, 0.016, mat_idx=0)

    for side in (-1, 1):
        for deg, thick in ((16.5, 0.014), (56.0, 0.016), (84.0, 0.015), (110.0, 0.018)):
            th = side * math.radians(deg)
            rib_pts = [cupola_pt(th, 0.62 + (1.575 - 0.62) * (k / 11.0), -0.003) for k in range(12)]
            add_rect_tube_path(bm, rib_pts, thick, thick * 1.1, mat_idx=0)

    # Central roof dome hub (y = 1.575)
    add_cylinder(bm, (TX, 1.565, TZ), (TX, 1.588, TZ), 0.055, 0.046, segs=16, mat_idx=0, smooth=False)

    # Slim curved rubber draught seals hugging ONLY the vertical gun-barrel slots
    for side in (-1, 1):
        for deg in (23.0, 41.5):
            th = side * math.radians(deg)
            slot_pts = [cupola_pt(th, 0.80 + 0.24 * k / 5.0, -0.001) for k in range(6)]
            add_tube_path(bm, slot_pts, 0.005, segs=6, mat_idx=10)

    # =========================================================================
    # 4. FOUR SLIM .303 BROWNINGS PUSHED CLEANLY FORWARD OF EYE (z_breech = 10.88)
    # =========================================================================
    gun_pitch = -0.06
    for side in (-1, 1):
        gun_specs = [
            (side * 0.215, 0.965, False),  # inboard gun
            (side * 0.295, 0.940, True),   # outboard gun
        ]
        for gx, gy, is_out in gun_specs:
            build_browning_303(bm, gx, gy, 10.88, side, pitch_rad=gun_pitch, is_outer=is_out)

        # Low under-slung cradle bar & hydraulic actuator tucked cleanly below y = 0.89
        add_box(bm, side * 0.255, 0.895, 11.04, 0.135, 0.016, 0.055, rx=-gun_pitch, mat_idx=1)
        add_cylinder(bm, (side * 0.26, 0.62, 10.94), (side * 0.26, 0.89, 11.04), 0.014, 0.010, segs=10, mat_idx=2)
        add_cylinder(bm, (side * 0.32, 0.895, 11.04), (side * 0.45, 0.895, 10.98), 0.011, 0.011, segs=8, mat_idx=2)

        # Low curved steel ammunition feed chutes sweeping from floor up into outboard gun sides
        for idx, (gx, gy) in enumerate(((side * 0.215, 0.965), (side * 0.295, 0.940))):
            chute_pts = [
                (side * (0.40 + idx * 0.03), 0.54, 10.38),
                (side * (0.43 + idx * 0.02), 0.68, 10.62),
                (side * (0.42 + idx * 0.01), 0.80, 10.84),
                (gx + side * 0.060, gy - 0.042, 11.02),
            ]
            add_rect_tube_path(bm, chute_pts, 0.034, 0.012, mat_idx=3)

    add_cylinder(bm, (-0.25, 0.880, 11.06), (0.25, 0.880, 11.06), 0.010, 0.010, segs=10, mat_idx=2)

    # =========================================================================
    # 5. COMPACT LOW GM2 REFLECTOR SIGHT & TWIN SPADE-GRIP CONTROL HANDLES
    # =========================================================================
    add_cylinder(bm, (0.0, 0.880, 11.06), (0.0, 0.920, 11.09), 0.007, 0.007, segs=8, mat_idx=2)
    add_box(bm, 0.0, 0.925, 11.10, 0.040, 0.036, 0.052, mat_idx=2)
    for side in (-1, 1):
        add_cylinder(bm, (side * 0.020, 0.944, 11.085), (side * 0.020, 0.978, 11.118), 0.0028, 0.0028, segs=6, mat_idx=2)
    add_cylinder(bm, (-0.020, 0.978, 11.118), (0.020, 0.978, 11.118), 0.0028, 0.0028, segs=6, mat_idx=2)

    add_cylinder(bm, (0.0, 0.45, 10.98), (0.0, 0.78, 10.99), 0.017, 0.015, segs=10, mat_idx=2)
    add_box(bm, 0.0, 0.80, 11.00, 0.090, 0.072, 0.062, mat_idx=2)
    for side in (-1, 1):
        add_cylinder(bm, (side * 0.045, 0.81, 11.00), (side * 0.100, 0.82, 10.96), 0.009, 0.009, segs=8, mat_idx=2)
        add_cylinder(bm, (side * 0.100, 0.77, 10.95), (side * 0.100, 0.87, 10.97), 0.011, 0.011, segs=10, mat_idx=10)
        add_box(bm, side * 0.088, 0.82, 10.985, 0.009, 0.026, 0.011, mat_idx=4)

    for side in (-1, 1):
        add_box(bm, side * 0.15, 0.47, 10.90, 0.09, 0.016, 0.13, rx=-0.25, mat_idx=2)

    # =========================================================================
    # 6. GUNNER'S SEAT & SIDE WALL FITTINGS
    # =========================================================================
    add_box(bm, 0.0, 0.50, 10.50, 0.34, 0.055, 0.32, mat_idx=5)
    add_box(bm, 0.0, 0.72, 10.33, 0.32, 0.38, 0.050, rx=0.14, mat_idx=5)
    add_box(bm, 0.0, 0.72, 10.29, 0.36, 0.42, 0.018, rx=0.14, mat_idx=0)
    for side in (-1, 1):
        add_box(bm, side * 0.17, 0.56, 10.46, 0.022, 0.14, 0.28, mat_idx=0)

    add_box(bm, -0.43, 0.74, 10.66, 0.045, 0.09, 0.08, ry=0.25, mat_idx=2)
    add_box(bm, 0.43, 0.74, 10.66, 0.045, 0.09, 0.09, ry=-0.25, mat_idx=2)
    add_tube_path(bm, [(-0.41, 0.69, 10.64), (-0.39, 0.58, 10.70), (-0.29, 0.52, 10.66)], 0.011, segs=8, mat_idx=10)

    return set_object_origin(bm, "Turret_Opaque", origin_3js=TURRET_ORIGIN)


def build_tail_opaque():
    """Everything fixed to the Lancaster tail: aft fuselage, closed rear bulkhead &
    turret-ring fairing collar, horizontal tailplane, twin oval fins & hinged rudders."""
    bm = bmesh.new()

    # =========================================================================
    # 1. AFT FUSELAGE (z = 5.4 .. 10.12)
    # =========================================================================
    f_rings = []
    z_stations = [5.4, 6.6, 7.8, 8.9, 9.72, 10.12]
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

    # Cap forward fuselage opening (z = 5.4) so no light leaks through the tube
    try:
        f_fwd = bm.faces.new(list(reversed(f_rings[0])))
        f_fwd.material_index = 2
        f_fwd.smooth = False
    except ValueError:
        pass

    # =========================================================================
    # 2. CLOSED FUSELAGE-END BULKHEAD & DARK TURRET-RING FAIRING COLLAR
    #    Completely seals the aft fuselage at z = 10.12 so swinging the turret
    #    ±90 deg never reveals a hole or empty space behind the turret.
    # =========================================================================
    # Outer dark bezel ring extending slightly aft (z = 10.145) + recessed bulkhead (z = 10.09)
    rim_ring = []
    inner_ring = []
    for s in range(n_f):
        a = 2.0 * math.pi * s / n_f
        ca, sa = math.cos(a), math.sin(a)
        px = math.copysign(abs(ca) ** 0.85, ca) * 0.515
        py = 1.00 + math.copysign(abs(sa) ** 0.90, sa) * 0.555
        rim_ring.append(bm.verts.new(T(px, py, 10.145)))
        inner_ring.append(bm.verts.new(T(px * 0.86, 1.00 + (py - 1.00) * 0.86, 10.09)))

    for s in range(n_f):
        sn = (s + 1) % n_f
        f1 = bm.faces.new((f_rings[-1][s], f_rings[-1][sn], rim_ring[sn], rim_ring[s]))
        f1.material_index = 6
        f1.smooth = False
        f2 = bm.faces.new((rim_ring[s], rim_ring[sn], inner_ring[sn], inner_ring[s]))
        f2.material_index = 2
        f2.smooth = False

    # Solid dark bulkhead disc closing the recessed opening
    center_v = bm.verts.new(T(0.0, 1.00, 10.085))
    for s in range(n_f):
        sn = (s + 1) % n_f
        fb = bm.faces.new((inner_ring[s], inner_ring[sn], center_v))
        fb.material_index = 2
        fb.smooth = False

    # Fixed lower turret-ring plinth under the rotating floor (y = 0.36..0.408, r = 0.545)
    # anchors the turret cleanly to the fuselage tail underside with zero gap.
    add_cylinder(bm, (TX, 0.36, TZ), (TX, 0.408, TZ), 0.50, 0.545, segs=32, cap=True, mat_idx=6, smooth=True)
    # Fixed fairing bridge tying the lower plinth smoothly forward into the fuselage belly
    add_box(bm, 0.0, 0.42, 10.22, 0.44, 0.08, 0.36, mat_idx=6)

    # =========================================================================
    # 3. HORIZONTAL TAILPLANE & 3D OVAL LANCASTER FINS + HINGED RUDDERS
    # =========================================================================
    airfoil_profile = [
        (0.00, 0.000), (0.08, 0.048), (0.25, 0.072), (0.50, 0.062),
        (0.78, 0.032), (1.00, 0.006), (0.78, -0.032), (0.50, -0.062),
        (0.25, -0.072), (0.08, -0.048),
    ]
    tp_x = [-4.20, -2.40, -0.56, 0.56, 2.40, 4.20]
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

    return set_object_origin(bm, "Tail_Opaque", origin_3js=None)


# ---------------------------------------------------------------------------
# Build Rounded Perspex Cupola (Open 30x40 cm Cut-Out + Ice-Crusted Rim)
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
    """Irregular crystalline frost & ice crusted tightly around the 30x40 cm open cut-out
    (theta = -16.5..+16.5 deg, y = 0.95..1.35) so the open hole reads unmistakably as
    perspex cut away, with zero perspex inside the opening."""
    th_min, th_max = math.radians(-16.3), math.radians(16.3)
    y_min, y_max = 0.953, 1.347

    def build_edge_strip(pts_outer, pts_inner):
        n = len(pts_outer)
        vo = [bm.verts.new(T(*p)) for p in pts_outer]
        vi = [bm.verts.new(T(*p)) for p in pts_inner]
        for i in range(n - 1):
            try:
                f = bm.faces.new((vo[i], vo[i + 1], vi[i + 1], vi[i]))
                f.smooth = True
                u0 = i / (n - 1)
                u1 = (i + 1) / (n - 1)
                # Map straight onto the dense white frost border of rear-turret-frost.png (v = 0.0..0.06)
                for loop, uv in zip(f.loops, ((u0, 0.002), (u1, 0.002), (u1, 0.065), (u0, 0.065))):
                    loop[uv_layer].uv = uv
            except ValueError:
                pass

    n_h = 20
    po, pi = [], []
    for k in range(n_h):
        t = k / (n_h - 1)
        th = th_min + (th_max - th_min) * t
        jag = 0.016 + 0.020 * abs(math.sin(t * 25.0 + 0.7)) + (0.024 if t < 0.16 or t > 0.84 else 0.0)
        po.append(cupola_pt(th, y_max, -0.001))
        pi.append(cupola_pt(th, y_max - jag, -0.001))
    build_edge_strip(po, pi)

    po, pi = [], []
    for k in range(n_h):
        t = k / (n_h - 1)
        th = th_min + (th_max - th_min) * t
        jag = 0.014 + 0.018 * abs(math.sin(t * 21.0 + 2.1)) + (0.022 if t < 0.16 or t > 0.84 else 0.0)
        po.append(cupola_pt(th, y_min, -0.001))
        pi.append(cupola_pt(th, y_min + jag, -0.001))
    build_edge_strip(pi, po)

    n_v = 22
    for side, th_edge in ((-1, th_min), (1, th_max)):
        po, pi = [], []
        for k in range(n_v):
            t = k / (n_v - 1)
            yy = y_min + (y_max - y_min) * t
            jag_rad = math.radians(1.4 + 1.8 * abs(math.sin(t * 29.0 + side * 1.3)) + (2.0 if t < 0.14 or t > 0.86 else 0.0))
            po.append(cupola_pt(th_edge, yy, -0.001))
            pi.append(cupola_pt(th_edge - side * jag_rad, yy, -0.001))
        build_edge_strip(po, pi)


def build_perspex_cupola():
    """Rounded perspex cupola + GM2 reflector sight combiner glass.
    Origin = TURRET_ORIGIN (same turning axis as Turret_Opaque)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Lower centre pane BELOW the open 30x40 cm cut-out (y = 0.635..0.945, theta = -16.5..+16.5)
    add_cupola_pane(bm, uv_layer, math.radians(-16.2), math.radians(16.2), 0.635, 0.945, 6, 4)

    # 2. Gun-slot bays (theta = +-16.5..+-56 deg), split cleanly around slim gun slots (+-23..+-41.5, y = 0.80..1.04)
    for side in (-1, 1):
        a0, a1 = sorted((side * math.radians(16.8), side * math.radians(23.0)))
        b0, b1 = sorted((side * math.radians(41.5), side * math.radians(55.5)))
        c0, c1 = sorted((side * math.radians(16.8), side * math.radians(55.5)))
        add_cupola_pane(bm, uv_layer, a0, a1, 0.80, 1.04, 3, 4)
        add_cupola_pane(bm, uv_layer, b0, b1, 0.80, 1.04, 4, 4)
        add_cupola_pane(bm, uv_layer, c0, c1, 0.635, 0.80, 6, 3)
        add_cupola_pane(bm, uv_layer, c0, c1, 1.04, 1.345, 6, 5)

        # 3. Side panels (theta = +-56..+-84 and +-84..+-110), lower & upper panes
        for d0, d1 in ((56.4, 83.6), (84.4, 109.6)):
            t0, t1 = sorted((side * math.radians(d0), side * math.radians(d1)))
            add_cupola_pane(bm, uv_layer, t0, t1, 0.635, 0.955, 6, 5)
            add_cupola_pane(bm, uv_layer, t0, t1, 0.965, 1.345, 6, 6)

    # 4. Rounded roof dome crown panes (y = 1.355..1.572)
    roof_sectors = [(-109, -84), (-84, -56), (-56, -16.5), (-16.5, 16.5), (16.5, 56), (56, 84), (84, 109)]
    for d0, d1 in roof_sectors:
        add_cupola_pane(bm, uv_layer, math.radians(d0 + 0.4), math.radians(d1 - 0.4), 1.355, 1.572, 6, 5)

    # 5. Small angled GM2 reflector sight combiner glass (clear center, UV 0.5, 0.5)
    c00 = bm.verts.new(T(-0.018, 0.944, 11.087))
    c10 = bm.verts.new(T(0.018, 0.944, 11.087))
    c11 = bm.verts.new(T(0.018, 0.976, 11.118))
    c01 = bm.verts.new(T(-0.018, 0.976, 11.118))
    f = bm.faces.new((c00, c10, c11, c01))
    for loop, uv in zip(f.loops, ((0.46, 0.46), (0.54, 0.46), (0.54, 0.54), (0.46, 0.54))):
        loop[uv_layer].uv = uv

    return set_object_origin(bm, "Turret_Perspex", origin_3js=TURRET_ORIGIN)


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

            n_macro = _fbm(u * 10.0, v * 10.0)
            n_vein = _ridge(u * 26.0 + n_macro * 1.4, v * 26.0 + n_macro * 1.4)
            n_fine = _ridge(u * 58.0 + 3.1, v * 58.0 + 7.4)
            crystal = (n_vein * 0.65 + n_fine * 0.35) ** 1.35

            edge_reach = 0.060 + n_macro * 0.095
            corner_reach = 0.12 + n_macro * 0.13
            edge_band = max(0.0, 1.0 - max(0.0, edge_dist - 0.008) / edge_reach)
            corner_band = max(0.0, 1.0 - max(0.0, corner_dist - 0.018) / corner_reach)
            mask = max(edge_band ** 1.50, (corner_band ** 1.50) * 0.96)

            if mask < 0.02:
                val = 0.0
            else:
                crust = max(0.0, 1.0 - edge_dist / 0.032)
                val = min(1.0, max(crust * 0.96, mask * (0.42 + 0.58 * crystal)))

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
# Cycles Setup & Shared 2K Colour Atlas Baking (Turret_Opaque + Tail_Opaque)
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


def bake_colour_atlas(turret_obj, tail_obj, perspex_obj):
    # Multi-object smart UV unwrap so Turret_Opaque and Tail_Opaque share one non-overlapping atlas
    bpy.ops.object.select_all(action="DESELECT")
    turret_obj.select_set(True)
    tail_obj.select_set(True)
    bpy.context.view_layer.objects.active = turret_obj

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.008)
    bpy.ops.object.mode_set(mode="OBJECT")

    atlas_img = bpy.data.images.new("RearTurretAtlas", width=ATLAS_RES, height=ATLAS_RES, alpha=False)
    atlas_img.colorspace_settings.name = "sRGB"

    seen_mats = set()
    for obj in (turret_obj, tail_obj):
        for mat in obj.data.materials:
            if mat in seen_mats:
                continue
            seen_mats.add(mat)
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

    # Bake each opaque object with the other hidden so the turret/tail seam doesn't cast
    # black AO stains onto surfaces that become exposed when the turret swings +-90 deg.
    perspex_obj.hide_render = True

    tail_obj.hide_render = True
    turret_obj.hide_render = False
    bpy.ops.object.select_all(action="DESELECT")
    turret_obj.select_set(True)
    bpy.context.view_layer.objects.active = turret_obj
    bpy.context.scene.render.bake.use_clear = True
    bpy.ops.object.bake(type="DIFFUSE")

    turret_obj.hide_render = True
    tail_obj.hide_render = False
    bpy.ops.object.select_all(action="DESELECT")
    tail_obj.select_set(True)
    bpy.context.view_layer.objects.active = tail_obj
    bpy.context.scene.render.bake.use_clear = False
    bpy.ops.object.bake(type="DIFFUSE")

    turret_obj.hide_render = False
    tail_obj.hide_render = False
    perspex_obj.hide_render = False

    bpy.context.scene.render.image_settings.file_format = "JPEG"
    bpy.context.scene.render.image_settings.quality = 90
    atlas_img.filepath_raw = OUT_ATLAS
    atlas_img.save_render(OUT_ATLAS)

    bpy.data.objects.remove(light_obj, do_unlink=True)
    bpy.data.lights.remove(light_data, do_unlink=True)

    baked = bpy.data.images.load(OUT_ATLAS)
    baked.colorspace_settings.name = "sRGB"
    return baked


def assign_final_materials(turret_obj, tail_obj, perspex_obj, baked_atlas, frost_img):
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

    for obj in (turret_obj, tail_obj):
        obj.data.materials.clear()
        obj.data.materials.append(mat_opaque)
        for poly in obj.data.polygons:
            poly.material_index = 0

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


def export_glb(turret_obj, tail_obj, perspex_obj):
    os.makedirs(OUT_MODELS_DIR, exist_ok=True)
    # Ensure neutral yaw=0 before exporting
    turret_obj.rotation_euler = (0.0, 0.0, 0.0)
    perspex_obj.rotation_euler = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action="DESELECT")
    turret_obj.select_set(True)
    perspex_obj.select_set(True)
    tail_obj.select_set(True)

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
    print(f"[NEON-014] Exported {OUT_GLB} ({size_kb:.1f} KB)")


def _aim_camera(cam_obj, pos_3js, target_3js, lens_mm=28.0):
    cam_obj.data.lens = lens_mm
    cam_obj.location = T(*pos_3js)
    direction = T(*target_3js) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render_review_stills(turret_obj, perspex_obj, tail_obj):
    """Render NEON-014 push-1 review stills:
      - swing-0.jpg, swing-left.jpg (+70 deg), swing-right.jpg (-70 deg) from outside
      - inside-70.jpg from gunner's seat with turret at +70 deg looking out past the tailplane
    """
    os.makedirs(OUT_REVIEW_DIR, exist_ok=True)
    sc = bpy.context.scene
    setup_cycles_cpu(RENDER_SAMPLES, is_final_render=True)
    sc.render.resolution_x = RENDER_W
    sc.render.resolution_y = RENDER_H
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 88

    # Dusk-moonlit inspection world so dark camo, bulkhead, and split are clearly readable
    world = bpy.data.worlds.new("ReviewWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.14, 0.18, 0.28, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    sc.world = world

    # Soft directional moonlight from above-aft + gentle fill from opposite quarter
    sun1_d = bpy.data.lights.new("MoonKey", type="SUN")
    sun1_d.energy = 3.2
    sun1_d.color = (0.82, 0.90, 1.0)
    sun1 = bpy.data.objects.new("MoonKey", sun1_d)
    sun1.rotation_euler = Euler((math.radians(52), math.radians(-18), math.radians(-35)), "XYZ")
    bpy.context.collection.objects.link(sun1)

    sun2_d = bpy.data.lights.new("RimFill", type="SUN")
    sun2_d.energy = 1.4
    sun2_d.color = (1.0, 0.84, 0.68)
    sun2 = bpy.data.objects.new("RimFill", sun2_d)
    sun2.rotation_euler = Euler((math.radians(38), math.radians(24), math.radians(145)), "XYZ")
    bpy.context.collection.objects.link(sun2)

    # Subtle interior fill lamp for the inside-70 shot
    pt_d = bpy.data.lights.new("TurretLamp", type="POINT")
    pt_d.energy = 12.0
    pt_d.color = (1.0, 0.72, 0.45)
    pt_d.shadow_soft_size = 0.25
    pt = bpy.data.objects.new("TurretLamp", pt_d)
    pt.location = T(TX, 1.25, TZ - 0.12)
    bpy.context.collection.objects.link(pt)

    cam_d = bpy.data.cameras.new("ReviewCam")
    cam_d.clip_start = 0.05
    cam_d.clip_end = 100.0
    cam = bpy.data.objects.new("ReviewCam", cam_d)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    def set_turret_yaw(yaw_rad):
        turret_obj.rotation_euler = (0.0, 0.0, yaw_rad)
        perspex_obj.rotation_euler = (0.0, 0.0, yaw_rad)

    shots = [
        ("swing-0.jpg", 0.0, (-2.1, 2.25, 13.3), (0.0, 0.98, 10.35), 32.0),
        ("swing-left.jpg", math.radians(70.0), (-2.2, 2.20, 13.0), (0.0, 0.98, 10.42), 34.0),
        ("swing-right.jpg", math.radians(-70.0), (2.2, 2.20, 13.0), (0.0, 0.98, 10.42), 34.0),
    ]
    for fname, yaw, cpos, ctgt, lens in shots:
        set_turret_yaw(yaw)
        _aim_camera(cam, cpos, ctgt, lens_mm=lens)
        out_path = os.path.join(OUT_REVIEW_DIR, fname)
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"[NEON-014] Rendered {out_path} ({os.path.getsize(out_path) / 1024.0:.1f} KB)")

    # Inside shot at +70 deg: gunner's eye rotated around (TX, TZ) looking out sideways past tailplane
    yaw70 = math.radians(70.0)
    set_turret_yaw(yaw70)
    dz_eye = EYE[2] - TZ  # -0.04
    eye_x = TX + dz_eye * math.sin(yaw70)
    eye_z = TZ + dz_eye * math.cos(yaw70)
    eye_y = EYE[1]
    tgt_x = eye_x + 6.0 * math.sin(yaw70)
    tgt_z = eye_z + 6.0 * math.cos(yaw70)
    tgt_y = eye_y - 0.55
    _aim_camera(cam, (eye_x, eye_y, eye_z), (tgt_x, tgt_y, tgt_z), lens_mm=18.0)
    out_in = os.path.join(OUT_REVIEW_DIR, "inside-70.jpg")
    sc.render.filepath = out_in
    bpy.ops.render.render(write_still=True)
    print(f"[NEON-014] Rendered {out_in} ({os.path.getsize(out_in) / 1024.0:.1f} KB)")

    set_turret_yaw(0.0)


def main():
    os.makedirs(OUT_MODELS_DIR, exist_ok=True)
    os.makedirs(OUT_REVIEW_DIR, exist_ok=True)

    clear_scene()
    bake_mats = create_bake_materials()

    turret_obj = build_turret_opaque()
    tail_obj = build_tail_opaque()
    for obj in (turret_obj, tail_obj):
        for m in bake_mats:
            obj.data.materials.append(m)

    perspex_obj = build_perspex_cupola()

    turret_tris = sum(len(p.vertices) - 2 for p in turret_obj.data.polygons)
    tail_tris = sum(len(p.vertices) - 2 for p in tail_obj.data.polygons)
    perspex_tris = sum(len(p.vertices) - 2 for p in perspex_obj.data.polygons)
    total_tris = turret_tris + tail_tris + perspex_tris
    print(
        f"[NEON-014] Geometry: Turret_Opaque={turret_tris} tris, "
        f"Tail_Opaque={tail_tris} tris, Turret_Perspex={perspex_tris} tris, "
        f"total={total_tris} tris"
    )

    frost_img = generate_frost_texture(OUT_FROST, size=512)
    baked_atlas = bake_colour_atlas(turret_obj, tail_obj, perspex_obj)
    assign_final_materials(turret_obj, tail_obj, perspex_obj, baked_atlas, frost_img)

    export_glb(turret_obj, tail_obj, perspex_obj)

    if not SKIP_RENDER:
        render_review_stills(turret_obj, perspex_obj, tail_obj)


if __name__ == "__main__":
    main()

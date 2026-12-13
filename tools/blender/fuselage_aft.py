"""
Avro Lancaster Mk I/III Aft Fuselage Dressing (z = -1.25 .. +2.38)
Headless Blender Builder, Baker & Mock-up Renderer
Brief: NEON-010 / NEON-010b

Run:
    blender --background --python tools/blender/fuselage_aft.py -- --render

Coordinate mapping (Scene Three.js -> Blender):
    Scene   (+X starboard, +Y up, -Z forward, +Z aft)
    Blender (+X starboard, +Y forward, +Z up)
    S(x, y, z) -> (x, -z, y)
    glTF export (export_yup=True) maps Blender (X, Y, Z) -> Scene (X, Z, -Y) = (x, y, z).

Replaces stand-in piece in src/scene/lanc-inside.js:
    - Main spar step box: addBox(floorGeos, 1.66, 0.42, 0.28, 0, 0.18, 1.28, ...)
    (Aft bulkhead box at z=2.38 stays as dark backing behind our detailed bulkhead face at z=2.34.)
"""

import os
import sys
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
MODELS_DIR = os.path.join(REPO, 'assets', 'models')
REVIEW_DIR = os.path.join(REPO, 'review', 'NEON-010')
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(REVIEW_DIR, exist_ok=True)

GLB_PATH = os.path.join(MODELS_DIR, 'aft-fuselage.glb')
ATLAS_PATH = os.path.join(MODELS_DIR, 'aft-atlas.jpg')
MOCK_FROM_SEAT = os.path.join(REVIEW_DIR, 'mock-aft-from-seat.jpg')
MOCK_FORWARD = os.path.join(REVIEW_DIR, 'mock-aft-forward.jpg')
MOCK_UP = os.path.join(REVIEW_DIR, 'mock-aft-up.jpg')


def S(x, y, z):
    """Scene (+X stbd, +Y up, -Z fwd) -> Blender (+X stbd, +Y fwd, +Z up)."""
    return Vector((x, -z, y))


def wall_x(y, radius=0.965):
    """Inner hull half-width at height y (round aft hull centred y=1.02)."""
    dy = y - 1.02
    val = radius * radius - dy * dy
    return math.sqrt(max(0.0, val))


def hull_pt(angle_rad, radius=0.972, y_scale=1.04):
    """Point on inner aft hull cross-section: angle 0 = bottom, pi/2 = stbd, pi = top, -pi/2 = port."""
    x = radius * math.sin(angle_rad)
    y = 1.02 - radius * y_scale * math.cos(angle_rad)
    return x, y


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_col(h):
    r = ((h >> 16) & 0xFF) / 255.0
    g = ((h >> 8) & 0xFF) / 255.0
    b = (h & 0xFF) / 255.0
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), 1.0)


# Material palette: (name, hex_color, roughness, metallic, wear_strength, seam_strength)
PALETTE = [
    ('green',      0x5d6a4b, 0.84, 0.10, 0.55, 0.35),  # 0: RAF Interior Grey-Green (structure/stringers)
    ('green_dark', 0x3e4832, 0.86, 0.10, 0.45, 0.45),  # 1: Deeper interior green (bulkhead/door/frames)
    ('black',      0x141618, 0.78, 0.14, 0.65, 0.10),  # 2: Matt black equipment boxes / cables
    ('black_soft', 0x222528, 0.82, 0.12, 0.45, 0.05),  # 3: Charcoal rubber grommets / cables
    ('metal',      0x686e72, 0.52, 0.65, 0.25, 0.15),  # 4: Worn aluminium / pipes / step treads
    ('metal_dark', 0x3c4144, 0.62, 0.55, 0.35, 0.15),  # 5: Galvanized steel / Elsan / brackets
    ('canvas',     0x6b6248, 0.94, 0.00, 0.05, 0.00),  # 6: Khaki canvas bunk / straps / pouches
    ('blanket',    0x4a4936, 0.96, 0.00, 0.00, 0.00),  # 7: Olive-grey RAF wool blanket
    ('red',        0x941e16, 0.62, 0.15, 0.40, 0.00),  # 8: Fire extinguisher / emergency handle
    ('yellow',     0xb8921e, 0.72, 0.10, 0.25, 0.00),  # 9: Emergency stencil / warning trim
    ('brass',      0x947638, 0.42, 0.75, 0.15, 0.00),  # 10: Brass valves / unions / buckles
    ('wood',       0x4c3422, 0.76, 0.00, 0.10, 0.00),  # 11: Bakelite / dark wood seat ring
    ('placard',    0x262a2c, 0.58, 0.45, 0.30, 0.00),  # 12: Blank dark metallic placard
]
MAT_IDX = {name: i for i, (name, *_rest) in enumerate(PALETTE)}


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------------------
# BMesh helpers with material_index assignment
# ---------------------------------------------------------------------------

def set_mat_verts(verts, mat_name):
    idx = MAT_IDX[mat_name]
    vset = set(verts)
    faces = {f for v in vset for f in v.link_faces}
    for f in faces:
        if all(v in vset for v in f.verts):
            f.material_index = idx


def add_box(bm, center_s, size_s, mat_name, rot_s=(0.0, 0.0, 0.0), bevel=0.0):
    """Add a box at Scene center_s=(x,y,z) with Scene size_s=(wx,hy,dz) and Scene Euler rot_s=(rx,ry,rz)."""
    rot_b = Euler((rot_s[0], -rot_s[2], rot_s[1]), 'XYZ').to_matrix().to_4x4()
    mat = Matrix.Translation(S(*center_s)) @ rot_b
    scale_m = Matrix.Diagonal((size_s[0], size_s[2], size_s[1], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat @ scale_m)
    verts = ret['verts']
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        ret_b = bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect='EDGES', clamp_overlap=True)
        verts = [v for v in verts if v.is_valid] + list(ret_b.get('verts', []))
    set_mat_verts(verts, mat_name)
    return verts


def add_cyl(bm, p0_s, p1_s, r0, mat_name, r1=None, segs=12, cap=True):
    if r1 is None:
        r1 = r0
    a = S(*p0_s)
    b = S(*p1_s)
    vec = b - a
    length = vec.length
    if length < 1e-5:
        return []
    mid = (a + b) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(vec.normalized())
    mat = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm, cap_ends=cap, cap_tris=False, segments=segs,
        radius1=r0, radius2=r1, depth=length, matrix=mat
    )
    set_mat_verts(ret['verts'], mat_name)
    return ret['verts']


def add_tube_path(bm, pts_s, radius, mat_name, segs=6):
    """Sweep a circular tube along a list of Scene points."""
    pts = [S(*p) for p in pts_s]
    n = len(pts)
    if n < 2:
        return
    idx = MAT_IDX[mat_name]
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            pos = p + (u * math.cos(a) + v * math.sin(a)) * radius
            ring.append(bm.verts.new(pos))
        rings.append(ring)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            try:
                f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                f.smooth = True
                f.material_index = idx
            except ValueError:
                pass


def add_torus_ring(bm, center_s, normal_s, r_major, r_minor, mat_name, maj_segs=24, min_segs=8):
    """Add a 3D torus ring centred at center_s with axis normal_s."""
    c = S(*center_s)
    n = S(*normal_s).normalized()
    q = Vector((0, 0, 1)).rotation_difference(n)
    mat = Matrix.Translation(c) @ q.to_matrix().to_4x4()
    idx = MAT_IDX[mat_name]
    rings = []
    for i in range(maj_segs):
        theta = 2.0 * math.pi * i / maj_segs
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(min_segs):
            phi = 2.0 * math.pi * j / min_segs
            cp, sp = math.cos(phi), math.sin(phi)
            rr = r_major + r_minor * cp
            local = Vector((rr * ct, rr * st, r_minor * sp))
            ring.append(bm.verts.new(mat @ local))
        rings.append(ring)
    for i in range(maj_segs):
        inext = (i + 1) % maj_segs
        for j in range(min_segs):
            jnext = (j + 1) % min_segs
            try:
                f = bm.faces.new((rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext]))
                f.smooth = True
                f.material_index = idx
            except ValueError:
                pass


# ---------------------------------------------------------------------------
# Section builders
# ---------------------------------------------------------------------------

def build_stringers(bm):
    """
    Longitudinal hat-section aircraft stringers along the inner hull skin, every ~13.5 deg
    from floor edge (24 deg) to upper roof (162 deg) on both port and starboard,
    broken cleanly where the 6 lanc-kit.js formers cross them.
    Low-poly 3-quad hat profile (~950 tris total) so structural ribs + baked AO read unmistakably as an airframe.
    """
    idx_str = MAT_IDX['green']
    # Bays between formers at z = -0.92, -0.30, 0.32, 0.94, 1.56, 2.18
    bays = [
        (-1.25, -0.95),
        (-0.89, -0.33),
        (-0.27,  0.29),
        ( 0.35,  0.91),
        ( 0.97,  1.53),
        ( 1.59,  2.15),
        ( 2.21,  2.33),
    ]
    # 11 stringers per side (every 13.8 deg from 24 deg to 162 deg)
    angles_deg = [24.0 + i * 13.8 for i in range(11)]
    r_skin = 0.974
    h_hat = 0.022      # inward protrusion from skin
    w_base = 0.022     # half-width at skin
    w_cap = 0.011      # half-width at inner cap

    for sgn in (-1.0, 1.0):
        for deg in angles_deg:
            a = sgn * math.radians(deg)
            sx, sy = hull_pt(a, r_skin, y_scale=1.04)
            # Inward normal toward hull axis (0, 1.02)
            nx = -sx
            ny = 1.02 - sy
            nlen = math.hypot(nx, ny)
            nx /= nlen
            ny /= nlen
            # Tangent around circumference
            tx = -ny
            ty = nx

            # 4-point hat profile (outer-left, cap-left, cap-right, outer-right) in (x, y)
            p0 = (sx - tx * w_base, sy - ty * w_base)
            p1 = (sx - tx * w_cap + nx * h_hat, sy - ty * w_cap + ny * h_hat)
            p2 = (sx + tx * w_cap + nx * h_hat, sy + ty * w_cap + ny * h_hat)
            p3 = (sx + tx * w_base, sy + ty * w_base)
            prof = (p0, p1, p2, p3)

            for z0, z1 in bays:
                # Skip top stringers right across the astrodome (z=-0.58) or escape hatch (z=0.62..1.18)
                if deg > 152.0 and ((z0 < -0.31 and z1 > -0.89) or (z0 < 1.20 and z1 > 0.60)):
                    continue
                v_front = [bm.verts.new(S(px, py, z0)) for px, py in prof]
                v_back  = [bm.verts.new(S(px, py, z1)) for px, py in prof]
                for k in range(3):
                    try:
                        f = bm.faces.new((v_front[k], v_front[k + 1], v_back[k + 1], v_back[k]))
                        f.material_index = idx_str
                    except ValueError:
                        pass


def build_main_spar(bm):
    """
    Iconic Lancaster main wing spar across the floor at z = 1.28.
    Replaces the plain step box in lanc-inside.js (1.66 x 0.42 x 0.28 at y=0.18, z=1.28).
    """
    z0 = 1.28
    span_x = 1.72  # -0.86 .. +0.86

    add_box(bm, (0.0, 0.20, z0), (span_x, 0.36, 0.22), 'green')
    add_box(bm, (0.0, 0.395, z0), (span_x + 0.04, 0.045, 0.295), 'green_dark', bevel=0.005)
    add_box(bm, (0.0, 0.022, z0), (span_x + 0.04, 0.044, 0.30), 'green_dark', bevel=0.004)

    for x in (-0.76, -0.56, -0.36, -0.16, 0.04, 0.24, 0.44, 0.64, 0.78):
        for sgn in (-1, 1):
            add_box(bm, (x, 0.21, z0 + sgn * 0.125), (0.026, 0.34, 0.028), 'green', bevel=0.002)

    for x in (-0.66, -0.26, 0.14, 0.54):
        for sgn in (-1, 1):
            add_box(bm, (x, 0.21, z0 + sgn * 0.114), (0.14, 0.20, 0.012), 'green_dark', bevel=0.002)

    for i in range(17):
        rx = -0.78 + i * 0.0975
        for sgn in (-1, 1):
            add_cyl(bm, (rx, 0.395, z0 + sgn * 0.146), (rx, 0.395, z0 + sgn * 0.155), 0.007, 'metal', segs=6)
            add_cyl(bm, (rx, 0.024, z0 + sgn * 0.148), (rx, 0.024, z0 + sgn * 0.157), 0.007, 'metal', segs=6)

    # Non-slip ribbed metal step plates across the aisle (x = -0.10 .. +0.48)
    add_box(bm, (0.19, 0.422, z0), (0.58, 0.012, 0.27), 'metal_dark', bevel=0.002)
    for k in range(6):
        sz = z0 - 0.10 + k * 0.04
        add_box(bm, (0.19, 0.431, sz), (0.54, 0.006, 0.010), 'metal')
    for sgn in (-1, 1):
        add_box(bm, (0.19, 0.008, z0 + sgn * 0.22), (0.56, 0.014, 0.12), 'metal_dark')

    # Hydraulic pipes climbing over and crossing the spar
    pipe_specs = [
        (-0.74, 0.013, 'metal'),
        (-0.70, 0.010, 'black'),
        (-0.66, 0.012, 'metal'),
        (-0.62, 0.009, 'brass'),
        (0.68,  0.012, 'metal'),
        (0.72,  0.010, 'black'),
        (0.76,  0.013, 'metal'),
    ]
    for px, pr, pmat in pipe_specs:
        pts = [
            (px, 0.04, z0 - 0.30),
            (px, 0.05, z0 - 0.18),
            (px, 0.445, z0 - 0.15),
            (px, 0.455, z0),
            (px, 0.445, z0 + 0.15),
            (px, 0.05, z0 + 0.18),
            (px, 0.04, z0 + 0.30),
        ]
        add_tube_path(bm, pts, pr, pmat, segs=6)
        add_cyl(bm, (px, 0.455, z0 - 0.05), (px, 0.455, z0 + 0.05), pr * 1.45, 'brass', segs=6)

    add_box(bm, (-0.68, 0.452, z0), (0.18, 0.018, 0.032), 'black')
    add_box(bm, (0.72, 0.452, z0), (0.14, 0.018, 0.032), 'black')


def build_astrodome(bm, bm_glass):
    """Navigation astrodome in the roof above the navigator (z = -0.58, centred between formers -0.92 & -0.30)."""
    cx, cy, cz = -0.02, 1.94, -0.58
    r_inner = 0.22

    # Heavy bolted base coaming ring (green) + structural roof doubler plate
    add_torus_ring(bm, (cx, cy, cz), (0, 1, 0), 0.245, 0.028, 'green', maj_segs=24, min_segs=8)
    add_torus_ring(bm, (cx, cy + 0.022, cz), (0, 1, 0), 0.225, 0.016, 'black', maj_segs=24, min_segs=6)

    for i in range(8):
        a = 2.0 * math.pi * i / 8.0 + 0.2
        lx = cx + math.cos(a) * 0.24
        lz = cz + math.sin(a) * 0.24
        add_box(bm, (lx, cy - 0.015, lz), (0.024, 0.032, 0.024), 'metal', rot_s=(0, -a, 0))

    for sgn in (-1, 1):
        hx = cx + sgn * 0.30
        pts = [
            (hx, cy - 0.01, cz - 0.11),
            (hx, cy - 0.06, cz - 0.09),
            (hx, cy - 0.06, cz + 0.09),
            (hx, cy - 0.01, cz + 0.11),
        ]
        add_tube_path(bm, pts, 0.010, 'black', segs=6)

    rings = 8
    segs = 20
    dome_verts = []
    for i in range(rings):
        phi = (math.pi * 0.46) * i / (rings - 1)
        rr = r_inner * math.cos(phi)
        yy = cy + 0.025 + 0.20 * math.sin(phi)
        ring = []
        for j in range(segs):
            th = 2.0 * math.pi * j / segs
            ring.append(bm_glass.verts.new(S(cx + rr * math.cos(th), yy, cz + rr * math.sin(th))))
        dome_verts.append(ring)
    apex = bm_glass.verts.new(S(cx, cy + 0.23, cz))
    for i in range(rings - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            f = bm_glass.faces.new((dome_verts[i][j], dome_verts[i][jn], dome_verts[i + 1][jn], dome_verts[i + 1][j]))
            f.smooth = True
    for j in range(segs):
        jn = (j + 1) % segs
        f = bm_glass.faces.new((dome_verts[-1][j], dome_verts[-1][jn], apex))
        f.smooth = True


def build_rest_bunk(bm):
    """Folded-down rest bunk on the starboard side aft of the main spar (z = 1.44 .. 2.30, y = 0.68)."""
    y_bunk = 0.68
    x_in = 0.48
    x_out = 0.88
    z0, z1 = 1.44, 2.30
    cx = 0.5 * (x_in + x_out)
    cz = 0.5 * (z0 + z1)
    w = x_out - x_in
    l = z1 - z0

    r_f = 0.014
    add_cyl(bm, (x_in, y_bunk, z0), (x_in, y_bunk, z1), r_f, 'metal_dark', segs=8)
    add_cyl(bm, (x_out, y_bunk, z0), (x_out, y_bunk, z1), r_f, 'metal_dark', segs=8)
    add_cyl(bm, (x_in, y_bunk, z0), (x_out, y_bunk, z0), r_f, 'metal_dark', segs=8)
    add_cyl(bm, (x_in, y_bunk, z1), (x_out, y_bunk, z1), r_f, 'metal_dark', segs=8)
    add_cyl(bm, (x_in, y_bunk - 0.015, cz), (x_out, y_bunk - 0.015, cz), 0.010, 'metal_dark', segs=6)

    for zb in (z0 + 0.08, z1 - 0.08):
        add_box(bm, (x_out + 0.01, y_bunk, zb), (0.04, 0.05, 0.045), 'green')
        add_cyl(bm, (x_in + 0.04, y_bunk - 0.01, zb), (0.85, 0.44, zb), 0.010, 'metal_dark', segs=6)

    add_box(bm, (cx, y_bunk + 0.012, cz), (w - 0.025, 0.032, l - 0.03), 'canvas', bevel=0.008)
    for k in range(4):
        qz = z0 + 0.14 + k * 0.19
        add_box(bm, (cx, y_bunk + 0.026, qz), (w - 0.05, 0.008, 0.015), 'blanket')

    add_cyl(bm, (x_in + 0.02, y_bunk + 0.105, 2.12), (x_out - 0.02, y_bunk + 0.105, 2.12), 0.082, 'blanket', segs=14)
    add_cyl(bm, (x_in + 0.01, y_bunk + 0.105, 2.12), (x_out - 0.01, y_bunk + 0.105, 2.12), 0.055, 'canvas', segs=10)
    for sx in (x_in + 0.11, x_out - 0.11):
        add_torus_ring(bm, (sx, y_bunk + 0.105, 2.12), (1, 0, 0), 0.084, 0.009, 'canvas', maj_segs=14, min_segs=6)
        add_box(bm, (sx, y_bunk + 0.188, 2.10), (0.026, 0.014, 0.028), 'brass')

    add_box(bm, (cx + 0.02, y_bunk + 0.055, 1.56), (0.28, 0.065, 0.16), 'canvas', rot_s=(0, 0.12, 0), bevel=0.015)


def build_overhead(bm):
    """Overhead cable trays, looms, trim rods, roof escape hatch, and 2 unlit ceiling lamps."""
    for sgn in (-1, 1):
        tx = sgn * 0.38
        ty = 1.84
        add_box(bm, (tx, ty, 0.56), (0.11, 0.012, 3.54), 'green')
        add_box(bm, (tx - 0.052, ty + 0.018, 0.56), (0.010, 0.032, 3.54), 'green_dark')
        add_box(bm, (tx + 0.052, ty + 0.018, 0.56), (0.010, 0.032, 3.54), 'green_dark')
        for hz in (-0.92, -0.30, 0.32, 0.94, 1.56, 2.18):
            add_box(bm, (tx, ty + 0.05, hz), (0.13, 0.014, 0.024), 'black')
        for k in range(3):
            cx = tx + (k - 1) * 0.028
            pts = []
            for i in range(13):
                zz = -1.20 + i * (3.52 / 12.0)
                sag = 0.014 if (i % 2 == 1) else 0.0
                pts.append((cx, ty - 0.010 - sag, zz))
            add_tube_path(bm, pts, 0.0085 - k * 0.001, 'black' if k != 1 else 'black_soft', segs=5)

    for ox in (0.25, 0.29):
        add_cyl(bm, (ox, 1.90, -1.20), (ox, 1.90, 2.34), 0.007, 'metal', segs=6)
    for fz in (-0.92, -0.30, 0.32, 0.94, 1.56, 2.18):
        add_box(bm, (0.27, 1.90, fz), (0.08, 0.026, 0.018), 'black')

    hx, hy, hz = 0.0, 1.96, 0.90
    hw, hl = 0.46, 0.56
    add_box(bm, (hx, hy, hz - hl * 0.5), (hw + 0.05, 0.036, 0.04), 'green_dark', bevel=0.004)
    add_box(bm, (hx, hy, hz + hl * 0.5), (hw + 0.05, 0.036, 0.04), 'green_dark', bevel=0.004)
    add_box(bm, (hx - hw * 0.5, hy, hz), (0.04, 0.036, hl), 'green_dark', bevel=0.004)
    add_box(bm, (hx + hw * 0.5, hy, hz), (0.04, 0.036, hl), 'green_dark', bevel=0.004)
    add_box(bm, (hx, hy + 0.018, hz), (hw - 0.02, 0.016, hl - 0.02), 'green')
    add_box(bm, (hx, hy + 0.004, hz), (hw - 0.04, 0.018, 0.025), 'green_dark')
    add_box(bm, (hx, hy + 0.004, hz), (0.025, 0.018, hl - 0.04), 'green_dark')
    add_box(bm, (hx, hy - 0.008, hz - 0.16), (0.16, 0.008, 0.06), 'yellow')
    add_cyl(bm, (hx - 0.055, hy - 0.032, hz - 0.16), (hx + 0.055, hy - 0.032, hz - 0.16), 0.011, 'red', segs=8)
    for sx in (-0.05, 0.05):
        add_cyl(bm, (hx + sx, hy - 0.005, hz - 0.16), (hx + sx, hy - 0.032, hz - 0.16), 0.007, 'red', segs=6)

    for lx, ly, lz in ((-0.04, 1.95, 0.16), (0.02, 1.95, 1.78)):
        add_cyl(bm, (lx, ly + 0.015, lz), (lx, ly - 0.015, lz), 0.062, 'black', segs=12)
        add_cyl(bm, (lx, ly - 0.015, lz), (lx, ly - 0.058, lz), 0.042, 'metal', r1=0.028, segs=10)
        add_torus_ring(bm, (lx, ly - 0.042, lz), (0, 1, 0), 0.046, 0.004, 'brass', maj_segs=12, min_segs=5)
        add_cyl(bm, (lx - 0.048, ly - 0.015, lz), (lx + 0.048, ly - 0.062, lz), 0.0035, 'brass', segs=5)
        add_cyl(bm, (lx, ly - 0.015, lz - 0.048), (lx, ly - 0.062, lz + 0.048), 0.0035, 'brass', segs=5)


def add_wall_box(bm, sgn, y, z, depth, height, width, mat_name, style='junction'):
    """
    Mount an equipment box FLUSH against the inner hull skin/stringers on a visible mounting rail/bracket.
    No protruding antenna-like rods.
    """
    wx = wall_x(y, 0.968)
    # Normal pointing inward toward hull center (0, 1.02)
    nx = -sgn * wx
    ny = 1.02 - y
    nlen = math.hypot(nx, ny)
    nx /= nlen
    ny /= nlen
    # Center placed half-depth inward from skin so back face hugs skin/stringers tightly
    cx = sgn * wx + nx * (depth * 0.5 + 0.010)
    cy = y + ny * (depth * 0.5 + 0.010)
    # Tilt angle matching hull tangent
    tilt = math.atan2(y - 1.02, wx) * sgn

    # Visible green mounting rail / backplate bolted across stringers behind box
    rail_x = sgn * wx + nx * 0.008
    rail_y = y + ny * 0.008
    add_box(bm, (rail_x, rail_y, z), (0.018, height + 0.032, width + 0.045), 'green_dark', rot_s=(0, 0, -tilt))
    # Main equipment casing
    add_box(bm, (cx, cy, z), (depth, height, width), mat_name, rot_s=(0, 0, -tilt), bevel=0.004)

    # Front detail sitting on the inward face
    fx = cx + nx * (depth * 0.5 + 0.004)
    fy = cy + ny * (depth * 0.5 + 0.004)
    if style == 'radio':
        # Recessed panel strip + twin rotary knobs
        add_box(bm, (fx, fy, z), (0.008, height * 0.20, width * 0.78), 'metal_dark', rot_s=(0, 0, -tilt))
        for dz in (-width * 0.25, width * 0.25):
            add_cyl(bm, (fx, fy, z + dz), (fx + nx * 0.016, fy + ny * 0.016, z + dz), 0.010, 'brass', segs=6)
    elif style == 'strip':
        # Long low breaker/switch bar with row of small toggles
        n_sw = max(3, int(width / 0.065))
        for i in range(n_sw):
            sz = z - width * 0.36 + (width * 0.72) * i / max(1, n_sw - 1)
            add_cyl(bm, (fx, fy, sz), (fx + nx * 0.014, fy + ny * 0.014, sz), 0.0055, 'metal', segs=5)
    elif style == 'tall':
        # Tall narrow distribution box with central latch strap & top/bottom mounting ears
        add_box(bm, (fx, fy, z), (0.008, height * 0.82, 0.016), 'metal_dark', rot_s=(0, 0, -tilt))
        add_box(bm, (fx + nx * 0.005, fy + ny * 0.005, z), (0.010, 0.028, 0.022), 'brass', rot_s=(0, 0, -tilt))
    else:
        # Compact junction box with cover clasp
        add_box(bm, (fx, fy, z), (0.008, 0.022, width * 0.65), 'metal_dark', rot_s=(0, 0, -tilt))


def add_skin_cable(bm, sgn, y0, z0, y1, z1, r=0.007, mat_name='black_soft'):
    """Short jumper cable hugging the inner skin between two adjacent boxes in a cluster."""
    pts = []
    for i in range(5):
        t = i / 4.0
        yy = y0 + (y1 - y0) * t
        zz = z0 + (z1 - z0) * t
        wx = wall_x(yy, 0.945)
        pts.append((sgn * wx, yy, zz))
    add_tube_path(bm, pts, r, mat_name, segs=5)


def build_wall_dressing(bm):
    """
    Clustered, flush-mounted RAF wall gear (leaving stretches of plain stringer-lined hull between clusters):
    - Cluster A (Port Navigator & Radio stations, z = -1.12 .. +0.86)
    - Cluster B (Around main spar, z = 1.15 .. 1.50)
    - Cluster C (Aft bay & bulkhead door, z = 1.65 .. 2.30)
    Zero floating boxes, zero antenna rods, zero collision with Meshy props / lanc-kit / clear aisle.
    """
    # --- Cluster A: Port Navigator (z = -1.12..-0.40) & Wireless Operator (z = 0.06..0.88) ---
    add_wall_box(bm, -1, 1.46, -1.08, 0.052, 0.24, 0.13, 'black', 'tall')          # tall thin nav junction
    add_wall_box(bm, -1, 1.54, -0.62, 0.044, 0.09, 0.42, 'black', 'strip')         # long low breaker strip above nav
    add_skin_cable(bm, -1, 1.46, -1.01, 1.54, -0.83)

    add_wall_box(bm, -1, 1.46,  0.46, 0.065, 0.25, 0.16, 'black', 'tall')          # tall thin aerial tuner above radio
    add_wall_box(bm, -1, 1.50,  0.74, 0.042, 0.10, 0.28, 'black_soft', 'strip')    # long low radio terminal strip
    add_skin_cable(bm, -1, 1.46, 0.54, 1.50, 0.60)

    # --- Cluster B: Around main spar (z = 1.10..1.52) ---
    add_wall_box(bm, -1, 0.66,  1.44, 0.055, 0.11, 0.20, 'metal_dark', 'junction') # hydraulic manifold above spar pipes
    add_wall_box(bm,  1, 1.48,  1.18, 0.046, 0.10, 0.30, 'black', 'strip')         # stbd spar breaker strip

    # --- Cluster C: By bulkhead door & aft bay (z = 1.68..2.28) ---
    add_wall_box(bm, -1, 1.40,  2.00, 0.060, 0.26, 0.15, 'black', 'tall')          # tall aft distribution box
    add_wall_box(bm, -1, 1.36,  2.24, 0.046, 0.14, 0.12, 'black_soft', 'junction') # bulkhead terminal box
    add_skin_cable(bm, -1, 1.40, 2.08, 1.36, 2.18)
    add_wall_box(bm, -1, 0.72,  1.86, 0.072, 0.18, 0.24, 'black', 'radio')         # lower aft transformer unit

    add_wall_box(bm,  1, 1.44,  1.72, 0.048, 0.12, 0.22, 'black', 'junction')      # stbd aft junction above bunk
    # Sparse forward starboard: one long low switch strip near cockpit transition (plain stringers behind it)
    add_wall_box(bm,  1, 1.36, -1.08, 0.044, 0.10, 0.30, 'black', 'strip')

    # --- Canvas stowage pouches & webbing straps flush on skin ---
    for sgn, py, pz, pw, ph in ((-1, 1.34, -0.78, 0.20, 0.14), (1, 1.36, 1.44, 0.22, 0.14)):
        wx = wall_x(py, 0.962)
        tilt = math.atan2(py - 1.02, wx) * sgn
        px = sgn * (wx - 0.024)
        add_box(bm, (px, py, pz), (0.040, ph, pw), 'canvas', rot_s=(0, 0, -tilt), bevel=0.006)
        add_box(bm, (px - sgn * 0.020, py + ph * 0.16, pz), (0.008, ph * 0.44, pw * 0.94), 'blanket', rot_s=(0, 0, -tilt))
        add_box(bm, (px - sgn * 0.024, py - ph * 0.04, pz), (0.008, 0.022, 0.022), 'brass', rot_s=(0, 0, -tilt))

    for sgn, sy, sz in ((-1, 1.18, 1.86), (1, 1.42, -0.58), (1, 1.18, 1.66)):
        wx = wall_x(sy, 0.962)
        tilt = math.atan2(sy - 1.02, wx) * sgn
        sx = sgn * (wx - 0.012)
        add_box(bm, (sx, sy, sz), (0.012, 0.032, 0.26), 'canvas', rot_s=(0, 0, -tilt))
        add_box(bm, (sx - sgn * 0.008, sy, sz), (0.010, 0.038, 0.024), 'brass', rot_s=(0, 0, -tilt))
        for dz in (-0.12, 0.12):
            add_box(bm, (sx + sgn * 0.004, sy, sz + dz), (0.018, 0.040, 0.014), 'metal_dark', rot_s=(0, 0, -tilt))

    # --- Fire extinguisher on port aft wall (z = 1.72, y = 0.96) with flush backing plate ---
    wx_f = wall_x(0.96, 0.962)
    fx = -(wx_f - 0.056)
    fy, fz = 0.96, 1.72
    add_box(bm, (-(wx_f - 0.008), fy, fz), (0.018, 0.34, 0.12), 'green_dark')  # wall backing plate
    add_cyl(bm, (fx, fy - 0.16, fz), (fx, fy + 0.16, fz), 0.046, 'red', segs=12)
    add_cyl(bm, (fx, fy + 0.16, fz), (fx, fy + 0.21, fz), 0.022, 'brass', r1=0.016, segs=10)
    add_cyl(bm, (fx, fy + 0.21, fz - 0.04), (fx, fy + 0.21, fz + 0.04), 0.009, 'brass', segs=6)
    for dy in (-0.09, 0.09):
        add_torus_ring(bm, (fx, fy + dy, fz), (0, 1, 0), 0.048, 0.007, 'black', maj_segs=12, min_segs=5)
        add_box(bm, (fx - 0.034, fy + dy, fz), (0.042, 0.024, 0.11), 'black')

    # --- Thermos flask in spring clip (port wall near navigator, z = -1.08, y = 1.14) ---
    wx_t = wall_x(1.14, 0.962)
    tx = -(wx_t - 0.052)
    ty, tz = 1.14, -1.08
    add_box(bm, (-(wx_t - 0.008), ty, tz), (0.016, 0.26, 0.09), 'green_dark')
    add_cyl(bm, (tx, ty - 0.10, tz), (tx, ty + 0.09, tz), 0.036, 'metal_dark', segs=12)
    add_cyl(bm, (tx, ty + 0.09, tz), (tx, ty + 0.14, tz), 0.037, 'metal', r1=0.032, segs=12)
    add_torus_ring(bm, (tx, ty - 0.01, tz), (0, 1, 0), 0.039, 0.006, 'black', maj_segs=12, min_segs=5)
    add_box(bm, (tx - 0.008, ty - 0.108, tz), (0.085, 0.012, 0.08), 'green')

    # --- Oxygen hose reels (port z = 0.06, y = 1.16; starboard z = 1.18, y = 1.32) ---
    for sgn, ry, rz in ((-1, 1.16, 0.06), (1, 1.32, 1.18)):
        wx_r = wall_x(ry, 0.962)
        rx = sgn * (wx_r - 0.046)
        add_box(bm, (sgn * (wx_r - 0.008), ry, rz), (0.018, 0.18, 0.18), 'green_dark')
        add_cyl(bm, (rx + sgn * 0.035, ry, rz), (rx - sgn * 0.018, ry, rz), 0.084, 'green_dark', segs=14)
        add_cyl(bm, (rx - sgn * 0.018, ry, rz), (rx - sgn * 0.040, ry, rz), 0.034, 'brass', segs=10)
        add_torus_ring(bm, (rx - sgn * 0.008, ry, rz), (1, 0, 0), 0.068, 0.013, 'black', maj_segs=16, min_segs=6)
        add_torus_ring(bm, (rx - sgn * 0.008, ry, rz), (1, 0, 0), 0.048, 0.011, 'black_soft', maj_segs=14, min_segs=6)
        tail_pts = [
            (rx - sgn * 0.008, ry - 0.068, rz + 0.02),
            (rx - sgn * 0.016, ry - 0.145, rz + 0.04),
            (rx - sgn * 0.012, ry - 0.210, rz + 0.02),
        ]
        add_tube_path(bm, tail_pts, 0.010, 'black', segs=6)
        add_cyl(bm, (rx - sgn * 0.012, ry - 0.210, rz + 0.02), (rx - sgn * 0.012, ry - 0.242, rz + 0.02), 0.012, 'brass', segs=8)

    # --- Flare-chute housing low on starboard floor near bulkhead (x = 0.60, z = 2.22) ---
    fcx, fcz = 0.60, 2.22
    add_box(bm, (fcx, 0.025, fcz), (0.24, 0.05, 0.24), 'green_dark', bevel=0.005)
    add_cyl(bm, (fcx, 0.04, fcz), (fcx - 0.02, 0.42, fcz - 0.04), 0.088, 'green', r1=0.082, segs=14)
    add_cyl(bm, (fcx - 0.02, 0.41, fcz - 0.04), (fcx - 0.022, 0.445, fcz - 0.045), 0.098, 'metal_dark', segs=14)
    add_box(bm, (fcx - 0.022, 0.46, fcz - 0.045), (0.04, 0.024, 0.12), 'brass')
    for gx in (-0.095, 0.095):
        add_box(bm, (fcx + gx, 0.11, fcz), (0.016, 0.14, 0.08), 'green')

    # --- Elsan-style chemical toilet can on port floor aft of spar (x = -0.58, z = 2.02) ---
    ex, ez = -0.58, 2.02
    add_cyl(bm, (ex, 0.0, ez), (ex, 0.37, ez), 0.165, 'metal_dark', r1=0.178, segs=16)
    add_torus_ring(bm, (ex, 0.08, ez), (0, 1, 0), 0.170, 0.008, 'metal', maj_segs=16, min_segs=5)
    add_torus_ring(bm, (ex, 0.35, ez), (0, 1, 0), 0.180, 0.010, 'metal', maj_segs=16, min_segs=5)
    add_cyl(bm, (ex, 0.37, ez), (ex, 0.398, ez), 0.186, 'wood', segs=16)
    add_cyl(bm, (ex, 0.398, ez), (ex, 0.418, ez), 0.172, 'black', segs=16)
    for sgn in (-1, 1):
        add_box(bm, (ex + sgn * 0.185, 0.28, ez), (0.022, 0.06, 0.022), 'metal')
    add_box(bm, (ex, 0.22, ez + 0.18), (0.036, 0.42, 0.016), 'canvas')
    add_box(bm, (ex, 0.42, ez), (0.036, 0.016, 0.36), 'canvas')
    add_box(bm, (ex, 0.43, ez - 0.05), (0.044, 0.014, 0.034), 'brass')


def build_aft_bulkhead(bm, bm_glass):
    """Aft bulkhead at z = 2.34: dark interior-green stiffened wall & door (same darkness as walls), window, latch, blank placards, cable glands."""
    bz = 2.34
    add_box(bm, (-0.48, 0.98, bz + 0.012), (0.88, 1.90, 0.022), 'green_dark')
    add_box(bm, (0.74, 0.98, bz + 0.012), (0.40, 1.82, 0.022), 'green_dark')
    add_box(bm, (0.25, 1.82, bz + 0.012), (0.62, 0.36, 0.022), 'green_dark')

    for sx in (-0.72, -0.38, -0.04, 0.54, 0.78):
        add_box(bm, (sx, 0.98, bz - 0.014), (0.032, 1.84, 0.032), 'green', bevel=0.003)
    for sy in (0.42, 0.95, 1.64):
        add_box(bm, (-0.48, sy, bz - 0.012), (0.86, 0.032, 0.028), 'green', bevel=0.002)
        add_box(bm, (0.74, sy, bz - 0.012), (0.38, 0.032, 0.028), 'green', bevel=0.002)

    dx_c, dw, dh = 0.25, 0.54, 1.60
    add_box(bm, (dx_c - dw * 0.5, dh * 0.5 + 0.02, bz - 0.022), (0.042, dh + 0.04, 0.048), 'green_dark', bevel=0.004)
    add_box(bm, (dx_c + dw * 0.5, dh * 0.5 + 0.02, bz - 0.022), (0.042, dh + 0.04, 0.048), 'green_dark', bevel=0.004)
    add_box(bm, (dx_c, dh + 0.02, bz - 0.022), (dw + 0.04, 0.042, 0.048), 'green_dark', bevel=0.004)
    add_box(bm, (dx_c, 0.03, bz - 0.022), (dw + 0.04, 0.055, 0.052), 'metal_dark', bevel=0.004)

    # Door leaf uses green_dark so it matches wall darkness instead of reading brighter
    add_box(bm, (dx_c, 0.645, bz - 0.004), (dw - 0.04, 1.19, 0.026), 'green_dark')
    add_box(bm, (dx_c, 1.53, bz - 0.004), (dw - 0.04, 0.14, 0.026), 'green_dark')
    add_box(bm, (0.055, 1.35, bz - 0.004), (0.11, 0.22, 0.026), 'green_dark')
    add_box(bm, (0.445, 1.35, bz - 0.004), (0.11, 0.22, 0.026), 'green_dark')
    add_box(bm, (dx_c, 0.78, bz - 0.020), (dw - 0.06, 0.034, 0.018), 'green')
    add_box(bm, (dx_c, 0.22, bz - 0.020), (dw - 0.06, 0.034, 0.018), 'green')

    # Window bezel + glass
    wx0, wx1, wy0, wy1 = 0.11, 0.39, 1.24, 1.46
    add_box(bm, (dx_c, wy0, bz - 0.020), (wx1 - wx0 + 0.04, 0.024, 0.024), 'black', bevel=0.003)
    add_box(bm, (dx_c, wy1, bz - 0.020), (wx1 - wx0 + 0.04, 0.024, 0.024), 'black', bevel=0.003)
    add_box(bm, (wx0, 0.5 * (wy0 + wy1), bz - 0.020), (0.024, wy1 - wy0, 0.024), 'black', bevel=0.003)
    add_box(bm, (wx1, 0.5 * (wy0 + wy1), bz - 0.020), (0.024, wy1 - wy0, 0.024), 'black', bevel=0.003)
    v0 = bm_glass.verts.new(S(wx0 + 0.008, wy0 + 0.008, bz - 0.012))
    v1 = bm_glass.verts.new(S(wx1 - 0.008, wy0 + 0.008, bz - 0.012))
    v2 = bm_glass.verts.new(S(wx1 - 0.008, wy1 - 0.008, bz - 0.012))
    v3 = bm_glass.verts.new(S(wx0 + 0.008, wy1 - 0.008, bz - 0.012))
    bm_glass.faces.new((v0, v1, v2, v3))

    # Door latch & lever handle + hinges
    add_box(bm, (0.045, 0.92, bz - 0.028), (0.065, 0.13, 0.032), 'black', bevel=0.004)
    add_cyl(bm, (0.045, 0.92, bz - 0.044), (0.045, 0.92, bz - 0.080), 0.011, 'metal', segs=8)
    add_cyl(bm, (0.045, 0.92, bz - 0.076), (0.145, 0.90, bz - 0.076), 0.010, 'metal', segs=8)
    for hy in (0.28, 0.88, 1.44):
        add_cyl(bm, (0.505, hy - 0.045, bz - 0.028), (0.505, hy + 0.045, bz - 0.028), 0.012, 'metal_dark', segs=8)

    # Blank placards (no text)
    for px, py, pz, pw, ph in (
        (dx_c, 1.12, bz - 0.022, 0.18, 0.075),
        (dx_c, 0.96, bz - 0.022, 0.12, 0.055),
        (-0.24, 1.28, bz - 0.016, 0.16, 0.095),
        (-0.24, 1.12, bz - 0.016, 0.14, 0.065),
    ):
        add_box(bm, (px, py, pz), (pw, ph, 0.008), 'placard', bevel=0.001)
        for rx in (-pw * 0.42, pw * 0.42):
            for ry in (-ph * 0.38, ph * 0.38):
                add_cyl(bm, (px + rx, py + ry, pz - 0.004), (px + rx, py + ry, pz - 0.008), 0.0035, 'metal', segs=5)

    # Bulkhead cable & pipe pass-through grommets
    glands = [
        (-0.38, 1.84, 0.045), (0.38, 1.84, 0.045),
        (-0.78, 1.34, 0.032), (-0.82, 0.86, 0.026), (-0.80, 0.64, 0.030), (-0.70, 0.32, 0.028),
        ( 0.78, 1.34, 0.032), ( 0.82, 0.86, 0.026), ( 0.80, 0.64, 0.030), ( 0.70, 0.32, 0.028),
    ]
    for gx, gy, gr in glands:
        add_cyl(bm, (gx, gy, bz + 0.01), (gx, gy, bz - 0.045), gr, 'black', segs=10)
        add_torus_ring(bm, (gx, gy, bz - 0.038), (0, 0, -1), gr * 0.92, 0.008, 'metal_dark', maj_segs=10, min_segs=5)
        add_cyl(bm, (gx, gy, bz - 0.04), (gx, gy, bz - 0.14), gr * 0.55, 'black_soft', segs=8)


def build_aft_fuselage(bake_mats):
    bm = bmesh.new()
    bm_glass = bmesh.new()

    build_stringers(bm)
    build_main_spar(bm)
    build_astrodome(bm, bm_glass)
    build_rest_bunk(bm)
    build_overhead(bm)
    build_wall_dressing(bm)
    build_aft_bulkhead(bm, bm_glass)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm_glass, faces=bm_glass.faces)

    mesh_main = bpy.data.meshes.new('AftFuselage')
    for m in bake_mats:
        mesh_main.materials.append(m)
    bm.to_mesh(mesh_main)
    bm.free()
    if hasattr(mesh_main, 'use_auto_smooth'):
        mesh_main.use_auto_smooth = True
        mesh_main.auto_smooth_angle = math.radians(38)
    obj_main = bpy.data.objects.new('AftFuselage', mesh_main)
    bpy.context.collection.objects.link(obj_main)

    mesh_glass = bpy.data.meshes.new('AftGlass')
    bm_glass.to_mesh(mesh_glass)
    bm_glass.free()
    obj_glass = bpy.data.objects.new('AftGlass', mesh_glass)
    bpy.context.collection.objects.link(obj_glass)

    tri_main = sum(len(p.vertices) - 2 for p in mesh_main.polygons)
    tri_glass = sum(len(p.vertices) - 2 for p in mesh_glass.polygons)
    counts = {}
    for p in mesh_main.polygons:
        counts[p.material_index] = counts.get(p.material_index, 0) + 1
    print(f'[aft] Built meshes: AftFuselage={tri_main} tris, AftGlass={tri_glass} tris (Total={tri_main + tri_glass})', flush=True)
    print(f'[aft] Material poly counts: {counts}', flush=True)
    return obj_main, obj_glass


# ---------------------------------------------------------------------------
# Per-palette baking materials -> single 2048x2048 baked atlas -> 1 material
# ---------------------------------------------------------------------------

def build_palette_bake_materials(bake_img):
    """Procedural Cycles material per palette entry (grain, baked panel seams/rivets, worn edges, AO)."""
    mats = []
    for name, hx, rough, metal, wear, seam_str in PALETTE:
        mat = bpy.data.materials.new(f'Bake_{name}')
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        bsdf.inputs['Roughness'].default_value = rough
        bsdf.inputs['Metallic'].default_value = metal
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

        base_rgba = hex_col(hx)
        tc = nt.nodes.new('ShaderNodeTexCoord')

        # Fine paint grain noise
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 34.0
        noise.inputs['Detail'].default_value = 6.0
        noise.inputs['Roughness'].default_value = 0.65
        nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])

        map_g = nt.nodes.new('ShaderNodeMapRange')
        map_g.inputs['To Min'].default_value = 0.80
        map_g.inputs['To Max'].default_value = 1.18
        nt.links.new(noise.outputs['Fac'], map_g.inputs['Value'])

        mix_g = nt.nodes.new('ShaderNodeMix')
        mix_g.data_type = 'RGBA'
        mix_g.blend_type = 'MULTIPLY'
        mix_g.inputs[0].default_value = 1.0
        mix_g.inputs[6].default_value = base_rgba
        nt.links.new(map_g.outputs['Result'], mix_g.inputs[7])

        col_out = mix_g.outputs[2]

        # Procedural panel seams & rivet lines baked into the atlas (zero extra triangles)
        if seam_str > 0.0:
            brick = nt.nodes.new('ShaderNodeTexBrick')
            brick.offset = 0.0
            brick.inputs['Scale'].default_value = 3.2
            brick.inputs['Mortar Size'].default_value = 0.018
            brick.inputs['Mortar Smooth'].default_value = 0.25
            brick.inputs['Color1'].default_value = (1.0, 1.0, 1.0, 1.0)
            brick.inputs['Color2'].default_value = (0.90, 0.92, 0.90, 1.0)
            brick.inputs['Mortar'].default_value = (0.35, 0.35, 0.35, 1.0)
            nt.links.new(tc.outputs['Object'], brick.inputs['Vector'])

            # Fine rivet dot wave along stringer/panel seams
            riv = nt.nodes.new('ShaderNodeTexVoronoi')
            riv.inputs['Scale'].default_value = 26.0
            riv.inputs['Randomness'].default_value = 0.0
            nt.links.new(tc.outputs['Object'], riv.inputs['Vector'])
            riv_ramp = nt.nodes.new('ShaderNodeValToRGB')
            riv_ramp.color_ramp.elements[0].position = 0.08
            riv_ramp.color_ramp.elements[0].color = (0.55, 0.55, 0.55, 1.0)
            riv_ramp.color_ramp.elements[1].position = 0.22
            riv_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
            nt.links.new(riv.outputs['Distance'], riv_ramp.inputs['Fac'])

            mix_seam = nt.nodes.new('ShaderNodeMix')
            mix_seam.data_type = 'RGBA'
            mix_seam.blend_type = 'MULTIPLY'
            mix_seam.inputs[0].default_value = seam_str
            nt.links.new(col_out, mix_seam.inputs[6])
            nt.links.new(brick.outputs['Color'], mix_seam.inputs[7])

            mix_riv = nt.nodes.new('ShaderNodeMix')
            mix_riv.data_type = 'RGBA'
            mix_riv.blend_type = 'MULTIPLY'
            mix_riv.inputs[0].default_value = seam_str * 0.6
            nt.links.new(mix_seam.outputs[2], mix_riv.inputs[6])
            nt.links.new(riv_ramp.outputs['Color'], mix_riv.inputs[7])
            col_out = mix_riv.outputs[2]

        # Worn scratched edges from Geometry Pointiness (sharp bevels only)
        geom = nt.nodes.new('ShaderNodeNewGeometry')
        ramp_e = nt.nodes.new('ShaderNodeValToRGB')
        ramp_e.color_ramp.elements[0].position = 0.535
        ramp_e.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        ramp_e.color_ramp.elements[1].position = 0.610
        w_amt = wear * 0.45
        ramp_e.color_ramp.elements[1].color = (w_amt, w_amt, w_amt, 1.0)
        nt.links.new(geom.outputs['Pointiness'], ramp_e.inputs['Fac'])

        mix_wear = nt.nodes.new('ShaderNodeMix')
        mix_wear.data_type = 'RGBA'
        mix_wear.inputs[7].default_value = (0.14, 0.15, 0.16, 1.0)
        nt.links.new(ramp_e.outputs['Color'], mix_wear.inputs[0])
        nt.links.new(col_out, mix_wear.inputs[6])

        # Strong Ambient Occlusion
        ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
        ao.samples = 16
        ao.inputs['Distance'].default_value = 0.45
        nt.links.new(mix_wear.outputs[2], ao.inputs['Color'])

        ao_pow = nt.nodes.new('ShaderNodeMath')
        ao_pow.operation = 'POWER'
        ao_pow.inputs[1].default_value = 1.8
        nt.links.new(ao.outputs['AO'], ao_pow.inputs[0])

        mix_ao = nt.nodes.new('ShaderNodeMix')
        mix_ao.data_type = 'RGBA'
        mix_ao.blend_type = 'MULTIPLY'
        mix_ao.inputs[0].default_value = 0.94
        nt.links.new(mix_wear.outputs[2], mix_ao.inputs[6])
        nt.links.new(ao_pow.outputs['Value'], mix_ao.inputs[7])

        nt.links.new(mix_ao.outputs[2], bsdf.inputs['Base Color'])

        img_node = nt.nodes.new('ShaderNodeTexImage')
        img_node.image = bake_img
        nt.nodes.active = img_node

        mats.append(mat)
    return mats


def build_glass_material():
    """Subtle night-tinted Perspex for astrodome & bulkhead door window."""
    mat = bpy.data.materials.new('AftGlassMat')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = (0.55, 0.68, 0.84, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.16
    bsdf.inputs['Alpha'].default_value = 0.22
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    mat.blend_method = 'BLEND'
    return mat


def create_context_shell():
    """
    Temporary dark aft hull cylinder + floor + former rings for AO baking & mock-up stills.
    NOT exported in GLB.
    """
    bm = bmesh.new()
    z_steps = 20
    a_steps = 40
    verts_grid = []
    for iz in range(z_steps + 1):
        z = -1.28 + 3.68 * iz / z_steps
        ring = []
        for ia in range(a_steps):
            a = 2.0 * math.pi * ia / a_steps
            x = 0.98 * math.sin(a)
            y = 1.02 - 0.98 * 1.08 * math.cos(a)
            ring.append(bm.verts.new(S(x, y, z)))
        verts_grid.append(ring)
    for iz in range(z_steps):
        for ia in range(a_steps):
            ian = (ia + 1) % a_steps
            z_mid = -1.28 + 3.68 * (iz + 0.5) / z_steps
            a_mid = 2.0 * math.pi * (ia + 0.5) / a_steps
            x_mid = 0.98 * math.sin(a_mid)
            y_mid = 1.02 - 0.98 * 1.08 * math.cos(a_mid)
            if y_mid > 1.85 and math.hypot(x_mid + 0.02, z_mid + 0.58) < 0.23:
                continue
            f = bm.faces.new((verts_grid[iz][ia], verts_grid[iz + 1][ia], verts_grid[iz + 1][ian], verts_grid[iz][ian]))
            f.smooth = True

    f0 = bm.verts.new(S(-0.90, 0.0, -1.28))
    f1 = bm.verts.new(S( 0.90, 0.0, -1.28))
    f2 = bm.verts.new(S( 0.90, 0.0,  2.40))
    f3 = bm.verts.new(S(-0.90, 0.0,  2.40))
    bm.faces.new((f0, f1, f2, f3))

    for fz in (-0.92, -0.30, 0.32, 0.94, 1.56, 2.18):
        segs = 32
        r_out = 0.97
        r_in = 0.87
        for i in range(segs):
            a0 = 0.32 + (2.0 * math.pi - 0.64) * i / segs
            a1 = 0.32 + (2.0 * math.pi - 0.64) * (i + 1) / segs
            p0 = S(r_out * math.sin(a0), 1.02 - r_out * math.cos(a0), fz)
            p1 = S(r_out * math.sin(a1), 1.02 - r_out * math.cos(a1), fz)
            p2 = S(r_in  * math.sin(a1), 1.02 - r_in  * math.cos(a1), fz)
            p3 = S(r_in  * math.sin(a0), 1.02 - r_in  * math.cos(a0), fz)
            try:
                bm.faces.new((bm.verts.new(p0), bm.verts.new(p1), bm.verts.new(p2), bm.verts.new(p3)))
            except ValueError:
                pass

    mesh = bpy.data.meshes.new('ContextHull')
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new('ContextHull', mesh)
    bpy.context.collection.objects.link(obj)

    mat = bpy.data.materials.new('ContextHullMat')
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = hex_col(0x3a4430)
    bsdf.inputs['Roughness'].default_value = 0.88
    bsdf.inputs['Metallic'].default_value = 0.12
    obj.data.materials.append(mat)
    return obj


def setup_bake_lights():
    """Even neutral AO fill along the cabin (balanced so the bulkhead door is NOT brighter than the walls)."""
    world = bpy.data.worlds.new('BakeWorld')
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.34, 0.36, 0.38, 1.0)
    bg.inputs['Strength'].default_value = 0.85

    def add_point(name, pos_s, energy, radius, color):
        ld = bpy.data.lights.new(name, type='POINT')
        ld.energy = energy
        ld.shadow_soft_size = radius
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = S(*pos_s)

    add_point('FillFwd',  (0.10, 1.22, -0.75), 44.0, 0.25, (0.90, 0.92, 0.95))
    add_point('FillMid',  (0.10, 1.22,  0.42), 46.0, 0.28, (0.90, 0.92, 0.95))
    # Kept further forward & lower energy so the aft bulkhead matches wall darkness
    add_point('FillAft',  (0.10, 1.18,  1.45), 26.0, 0.28, (0.90, 0.92, 0.95))
    add_point('FillSpar', (0.15, 0.84,  0.90), 18.0, 0.18, (0.90, 0.92, 0.95))
    add_point('NavSpill', (-0.38, 1.18, -0.68), 9.0, 0.22, (1.0, 0.34, 0.18))


def bake_atlas(obj_main, obj_glass, obj_ctx, bake_img):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = False  # Ubuntu Blender has no OIDN
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 2

    obj_glass.hide_render = True
    obj_ctx.hide_render = False

    if not obj_main.data.uv_layers:
        obj_main.data.uv_layers.new(name='UVMap')
    obj_main.data.uv_layers.active_index = 0

    bpy.ops.object.select_all(action='DESELECT')
    obj_main.select_set(True)
    bpy.context.view_layer.objects.active = obj_main
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')

    print(f'[aft] Baking {bake_img.size[0]}x{bake_img.size[1]} AO + fill atlas...', flush=True)
    scene.render.bake.use_pass_direct = True
    scene.render.bake.use_pass_indirect = True
    scene.render.bake.use_pass_diffuse = True
    scene.render.bake.use_pass_glossy = False
    scene.render.bake.use_pass_emit = False
    scene.render.bake.margin = 6
    bpy.ops.object.bake(type='COMBINED')

    px = bake_img.pixels[:][::64]
    print(f'[aft] Bake pixel stats: min={min(px):.3f}, mean={sum(px)/len(px):.3f}, max={max(px):.3f}', flush=True)

    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 88
    bake_img.filepath_raw = ATLAS_PATH
    bake_img.file_format = 'JPEG'
    bake_img.save_render(ATLAS_PATH)

    loaded = bpy.data.images.load(ATLAS_PATH)
    loaded.pack()
    obj_glass.hide_render = False
    print(f'[aft] Saved atlas: {ATLAS_PATH} ({os.path.getsize(ATLAS_PATH) // 1024} KB)', flush=True)
    return loaded


def build_baked_material(bake_img):
    """Single lightweight GLB material: baked colour+AO+fill texture, matt finish."""
    mat = bpy.data.materials.new('AftFuselageMat')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.84
    bsdf.inputs['Metallic'].default_value = 0.12
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bake_img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def collapse_to_single_material(obj_main, mat_baked):
    obj_main.data.materials.clear()
    obj_main.data.materials.append(mat_baked)
    for p in obj_main.data.polygons:
        p.material_index = 0


def export_glb(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_image_format='JPEG',
        export_jpeg_quality=86,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    sz = os.path.getsize(GLB_PATH)
    print(f'[aft] Exported {GLB_PATH} ({sz / 1024:.1f} KB)', flush=True)


# ---------------------------------------------------------------------------
# Mock-up Render Setup (50 deg vertical FOV, 2.16:1, night-dark)
# ---------------------------------------------------------------------------

def render_mockup_stills(obj_main, obj_ctx):
    for obj in list(bpy.data.objects):
        if obj.type == 'LIGHT':
            bpy.data.objects.remove(obj, do_unlink=True)

    world = bpy.data.worlds.new('NightMockWorld')
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.010, 0.018, 0.038, 1.0)
    bg.inputs['Strength'].default_value = 1.0

    mat_m = obj_main.data.materials[0]
    nt = mat_m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 0.34

    mat_c = obj_ctx.data.materials[0]
    bsdf_c = mat_c.node_tree.nodes['Principled BSDF']
    bsdf_c.inputs['Emission Color'].default_value = hex_col(0x3a4430)
    bsdf_c.inputs['Emission Strength'].default_value = 0.14

    l_cockpit = bpy.data.lights.new('MockCockpitLamp', type='POINT')
    l_cockpit.energy = 7.5
    l_cockpit.shadow_soft_size = 0.25
    l_cockpit.color = (0.95, 0.34, 0.18)
    o_lc = bpy.data.objects.new('MockCockpitLamp', l_cockpit)
    bpy.context.collection.objects.link(o_lc)
    o_lc.location = S(0.05, 1.72, -1.45)

    l_moon = bpy.data.lights.new('MockMoonAstro', type='POINT')
    l_moon.energy = 6.5
    l_moon.shadow_soft_size = 0.30
    l_moon.color = (0.58, 0.74, 1.0)
    o_lm = bpy.data.objects.new('MockMoonAstro', l_moon)
    bpy.context.collection.objects.link(o_lm)
    o_lm.location = S(-0.02, 2.02, -0.58)

    l_aft = bpy.data.lights.new('MockAftBounce', type='POINT')
    l_aft.energy = 2.4
    l_aft.shadow_soft_size = 0.35
    l_aft.color = (0.76, 0.80, 0.88)
    o_la = bpy.data.objects.new('MockAftBounce', l_aft)
    bpy.context.collection.objects.link(o_la)
    o_la.location = S(0.18, 1.38, 1.40)

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.use_denoising = False

    scene.render.resolution_x = 1296
    scene.render.resolution_y = 600
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 86

    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.25

    cam_d = bpy.data.cameras.new('AftCam')
    cam_d.sensor_fit = 'VERTICAL'
    cam_d.lens_unit = 'FOV'
    cam_d.angle = math.radians(50.0)
    cam_d.clip_start = 0.05
    cam_d.clip_end = 100.0
    cam_o = bpy.data.objects.new('AftCam', cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o

    def aim_and_render(pos_s, target_s, out_path):
        cam_o.location = S(*pos_s)
        direction = S(*target_s) - cam_o.location
        cam_o.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = out_path
        print(f'[aft] Rendering {os.path.basename(out_path)}...', flush=True)
        bpy.ops.render.render(write_still=True)
        print(f'[aft] Saved {out_path} ({os.path.getsize(out_path) // 1024} KB)', flush=True)

    # Still 1: from cockpit seat (0.22, 1.36, -1.62) looking straight back
    aim_and_render((0.22, 1.36, -1.62), (0.14, 1.04, 2.34), MOCK_FROM_SEAT)

    # Dark forward cockpit backdrop (for Still 2 & Still 3)
    bm_fwd = bmesh.new()
    bmesh.ops.create_cube(bm_fwd, size=1.0, matrix=Matrix.Translation(S(0.0, 1.0, -2.1)) @ Matrix.Diagonal((2.6, 0.05, 2.6, 1.0)))
    m_fwd = bpy.data.meshes.new('MockFwdBackdrop')
    bm_fwd.to_mesh(m_fwd)
    bm_fwd.free()
    o_fwd = bpy.data.objects.new('MockFwdBackdrop', m_fwd)
    bpy.context.collection.objects.link(o_fwd)
    mat_fwd = bpy.data.materials.new('MockFwdMat')
    mat_fwd.use_nodes = True
    mat_fwd.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.008, 0.011, 0.016, 1.0)
    o_fwd.data.materials.append(mat_fwd)

    # Still 2: from (0.2, 1.3, 2.2) looking forward
    aim_and_render((0.20, 1.30, 2.20), (0.06, 0.66, -0.35), MOCK_FORWARD)

    # Still 3: from navigator's seat area (-0.3, 1.1, -0.4) looking up at the astrodome
    aim_and_render((-0.30, 1.10, -0.40), (-0.02, 2.00, -0.58), MOCK_UP)


def main():
    clear_scene()
    bake_img = bpy.data.images.new('AftBakedAtlas', width=2048, height=2048, alpha=False)
    bake_img.colorspace_settings.name = 'sRGB'
    bake_mats = build_palette_bake_materials(bake_img)

    obj_main, obj_glass = build_aft_fuselage(bake_mats)
    obj_ctx = create_context_shell()

    obj_glass.data.materials.append(build_glass_material())

    setup_bake_lights()
    baked_loaded = bake_atlas(obj_main, obj_glass, obj_ctx, bake_img)

    collapse_to_single_material(obj_main, build_baked_material(baked_loaded))
    export_glb([obj_main, obj_glass])

    if '--render' in sys.argv:
        render_mockup_stills(obj_main, obj_ctx)
    print('[aft] Done.', flush=True)


if __name__ == '__main__':
    main()

"""
Headless Blender 4.0 script to build the Avro Lancaster bomb aimer's nose
compartment and Mk XIV Stabilised Vector Bombsight, bake ambient occlusion and
worn matt-black paint into a single 2048x2048 atlas, export assets/models/nose.glb,
and render the two Push-1 mock-up stills.

Coordinate convention:
  Scene (Three.js):  +X starboard, +Y up, -Z forward
  Blender (Z-up):    +X starboard, +Y forward (-Z_three), +Z up (+Y_three)
  glTF export uses export_yup=True so exported vertices match Three.js directly.

Run from repo root:
    blender --background --python tools/blender/nose.py

Optional env vars:
    NOSE_SAMPLES=48       Cycles samples for mock-up stills (default 48)
    NOSE_BAKE_SAMPLES=24  Cycles samples for AO bake (default 24)
    NOSE_ATLAS_SIZE=2048  Baked atlas resolution (default 2048)
    NOSE_SKIP_BAKE=0      Set 1 to reuse existing baked textures during look-dev
    NOSE_SKIP_EXPORT=0    Set 1 to skip GLB export
"""

import math
import os
import random
import struct
import time
import zlib

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# Paths & settings
# ---------------------------------------------------------------------------
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_MODELS_DIR = os.path.join(REPO_ROOT, "assets", "models")
OUT_REVIEW_DIR = os.path.join(REPO_ROOT, "review", "NEON-009")
OUT_GLB = os.path.join(OUT_MODELS_DIR, "nose.glb")
OUT_ATLAS = os.path.join(OUT_MODELS_DIR, "nose-atlas.jpg")
OUT_RETICLE = os.path.join(OUT_MODELS_DIR, "nose-reticle.png")
OUT_FROST = os.path.join(OUT_MODELS_DIR, "nose-frost.png")
OUT_MOCK_MAIN = os.path.join(OUT_REVIEW_DIR, "mock-nose.jpg")
OUT_MOCK_SIDE = os.path.join(OUT_REVIEW_DIR, "mock-nose-side.jpg")

RENDER_SAMPLES = int(os.environ.get("NOSE_SAMPLES", "36"))
BAKE_SAMPLES = int(os.environ.get("NOSE_BAKE_SAMPLES", "20"))
ATLAS_SIZE = int(os.environ.get("NOSE_ATLAS_SIZE", "2048"))
RENDER_SCALE = int(os.environ.get("NOSE_SCALE", "100"))
SKIP_BAKE = os.environ.get("NOSE_SKIP_BAKE", "0") == "1"
SKIP_EXPORT = os.environ.get("NOSE_SKIP_EXPORT", "0") == "1"

# Lens from PLAN.md / NEON-009: 50 deg vertical, 2.16:1 (1688 x 780)
RENDER_W = 1688
RENDER_H = 780
CAM_VFOV_DEG = 50.0

# Recommended VIEWS.nose for the 50-degree lens (Three.js coords):
# Prone eye behind the Mk XIV sight, framing the circular frosted blister ring,
# side windows, sight head + glowing sword reticle, flat aiming window, and release "tit".
NOSE_CAM_THREE = (0.10, 0.30, -4.28)
NOSE_CAM_YAW = 0.07      # rad (slightly left toward sight center)
NOSE_CAM_PITCH = -0.20   # rad (~-11.5 deg down-forward)

# Side view looking right at the starboard bomb selector / fuzing panel
SIDE_CAM_THREE = (-0.18, 0.24, -4.68)
SIDE_CAM_YAW = -1.44     # rad (looking starboard across the nose)
SIDE_CAM_PITCH = -0.06   # rad


def t2b(tx, ty, tz):
    """Convert Three.js (x, y, z) to Blender (x, -z, y)."""
    return Vector((tx, -tz, ty))


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def ensure_dirs():
    os.makedirs(OUT_MODELS_DIR, exist_ok=True)
    os.makedirs(OUT_REVIEW_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Pure-Python PNG writer (for crisp reticle & frost maps)
# ---------------------------------------------------------------------------
def write_png_rgba(filepath, width, height, rgba_bytes):
    def chunk(tag, data):
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw.extend(rgba_bytes[y * stride:(y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(filepath, "wb") as f:
        f.write(png)


def generate_reticle_texture(filepath, size=512):
    """
    Generate the Mk XIV collimator sword-shaped aiming line (amber-green).
    Vertical drift/course line with range cross-guard ("hilt") and fine ticks,
    with soft optical bloom halo around the crisp core.
    """
    buf = bytearray(size * size * 4)
    cx = size * 0.5
    cy = size * 0.52

    def clamp01(v):
        return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)

    # Tick marks along the sword blade (above the main cross-guard)
    ticks = [
        (0.0, 0.24, 0.0055),    # main release cross-guard (wide)
        (-0.08, 0.075, 0.0030), # short pommel bar below cross-guard
        (0.09, 0.065, 0.0028),  # range ticks above cross-guard
        (0.18, 0.055, 0.0028),
        (0.27, 0.045, 0.0028),
    ]

    for py in range(size):
        # v in [-0.5, 0.5], positive upward (image row 0 = top)
        ny = (cy - py) / size
        for px in range(size):
            nx = (px - cx) / size

            # Distance to main vertical sword shaft (ny from -0.24 to +0.36)
            if -0.24 <= ny <= 0.36:
                d_shaft = abs(nx)
            elif ny < -0.24:
                d_shaft = math.hypot(nx, ny + 0.24)
            else:
                d_shaft = math.hypot(nx, ny - 0.36)

            # Tapered sword tip above ny = 0.30
            shaft_w = 0.0048
            if ny > 0.30:
                shaft_w *= max(0.25, 1.0 - (ny - 0.30) / 0.07)

            # Distance to cross-bars / ticks
            d_min = max(0.0, d_shaft - shaft_w)
            for ty, half_w, bar_h in ticks:
                dx = max(0.0, abs(nx) - half_w)
                dy = abs(ny - ty)
                d_bar = max(0.0, math.hypot(dx, dy) - bar_h)
                if d_bar < d_min:
                    d_min = d_bar

            # Subtle aiming ring / drift circle around the intersection (ny = 0)
            r_ring = math.hypot(nx, ny)
            d_ring = abs(r_ring - 0.042) - 0.0022
            if d_ring < d_min:
                d_min = max(0.0, d_ring)

            # Sharp core + warm optical collimator halo
            core = math.exp(-((d_min / 0.0042) ** 2))
            halo = 0.42 * math.exp(-((d_min / 0.020) ** 2))
            wide = 0.12 * math.exp(-((d_min / 0.055) ** 2))
            val = clamp01(core + halo + wide)

            # Subtle edge fade so glass border never shows a hard rectangle
            ex = min(px / size, 1.0 - px / size)
            ey = min(py / size, 1.0 - py / size)
            edge_fade = clamp01(min(ex, ey) / 0.06)
            val *= edge_fade

            # Amber-green collimator phosphor tint (bright yellow-green core, warmer amber halo)
            r = clamp01(val * (0.72 + 0.28 * core))
            g = clamp01(val * (0.96 + 0.04 * core))
            b = clamp01(val * (0.28 + 0.35 * core))
            a = clamp01(val * 1.15)

            idx = (py * size + px) * 4
            buf[idx] = int(r * 255)
            buf[idx + 1] = int(g * 255)
            buf[idx + 2] = int(b * 255)
            buf[idx + 3] = int(a * 255)

    write_png_rgba(filepath, size, size, buf)


def generate_frost_texture(filepath, size=512):
    """
    Generate a crystalline edge-only rime frost texture (512x512 RGBA).
    Center stays completely clear (alpha ~0.04); crystalline frost builds up
    organically from the frame edges and corners (10-22% inward).
    """
    def hash2(ix, iy):
        s = math.sin(ix * 127.1 + iy * 311.7) * 43758.5453123
        return s - math.floor(s)

    def vnoise(x, y):
        ix = math.floor(x)
        iy = math.floor(y)
        fx = x - ix
        fy = y - iy
        ux = fx * fx * (3.0 - 2.0 * fx)
        uy = fy * fy * (3.0 - 2.0 * fy)
        a = hash2(ix, iy)
        b = hash2(ix + 1, iy)
        c = hash2(ix, iy + 1)
        d = hash2(ix + 1, iy + 1)
        return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy

    def fbm(x, y):
        return (
            0.52 * vnoise(x, y)
            + 0.28 * vnoise(x * 2.13 + 3.1, y * 2.13 + 1.7)
            + 0.14 * vnoise(x * 4.7 + 7.3, y * 4.7 + 5.2)
            + 0.06 * vnoise(x * 9.8 + 2.4, y * 9.8 + 8.9)
        )

    buf = bytearray(size * size * 4)
    inv = 1.0 / (size - 1)
    for py in range(size):
        v = py * inv
        dv = min(v, 1.0 - v)
        for px in range(size):
            u = px * inv
            du = min(u, 1.0 - u)
            # Works for both square panes (min edge dist) and circular dome UVs (radial dist)
            edge_dist = min(du, dv)
            radial_dist = max(0.0, 0.5 - math.hypot(u - 0.5, v - 0.5))
            d_eff = min(edge_dist, radial_dist)
            corner_dist = math.hypot(du, dv)

            n_macro = fbm(u * 12.0, v * 12.0)
            # Anisotropic crystalline feathery streaks
            n_cryst = fbm(u * 32.0 + n_macro * 1.8, v * 32.0 - n_macro * 1.4)
            cryst_ridge = 1.0 - abs(n_cryst * 2.0 - 1.0)
            cryst = pow(max(0.0, min(1.0, cryst_ridge)), 1.7)

            # Narrow rime band (4-11% from rim) so pane centers stay crystal clear
            band_w = 0.032 + n_macro * 0.068
            edge_mask = max(0.0, min(1.0, 1.0 - (d_eff - 0.008) / band_w))
            corner_mask = max(0.0, min(1.0, 1.0 - (corner_dist - 0.02) / (0.11 + n_macro * 0.08)))
            frost = max(edge_mask ** 2.6, (corner_mask ** 2.8) * 0.85)

            # Keep center 100% clear; frost crystalline & crisp only at frame rim
            frost_val = frost * (0.40 + 0.60 * cryst)
            alpha = max(0.0, min(1.0, frost_val * 0.78))
            # Cool ice-white rime tint
            r = int(max(0.0, min(1.0, 0.80 + 0.18 * cryst)) * 255)
            g = int(max(0.0, min(1.0, 0.86 + 0.12 * cryst)) * 255)
            b = int(max(0.0, min(1.0, 0.96 + 0.04 * cryst)) * 255)
            a = int(alpha * 255)

            idx = (py * size + px) * 4
            buf[idx] = r
            buf[idx + 1] = g
            buf[idx + 2] = b
            buf[idx + 3] = a

    write_png_rgba(filepath, size, size, buf)


# ---------------------------------------------------------------------------
# BMesh geometry helpers
# ---------------------------------------------------------------------------
def new_mesh_obj(name, bm, collection, mat=None):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    # Smooth shading with auto-smooth angle behavior via sharp edges or flat where needed
    return obj


def set_mat_index(faces, idx):
    for f in faces:
        if f.is_valid:
            f.material_index = idx


def add_box(bm, center_three, size_three, rot_euler_b=(0, 0, 0), bevel=0.0, mat_idx=0):
    """Add a box in Three.js center/size coords (size = sx, sy_up, sz_fwd)."""
    sx, sy_up, sz_fwd = size_three
    m_scale = Matrix.Diagonal((sx, sz_fwd, sy_up, 1.0))
    m_rot = Euler(rot_euler_b, "XYZ").to_matrix().to_4x4()
    m_loc = Matrix.Translation(t2b(*center_three))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m_loc @ m_rot @ m_scale)
    verts = res["verts"]
    faces = list({f for v in verts for f in v.link_faces})
    set_mat_index(faces, mat_idx)
    if bevel > 0.0:
        edges = list({e for f in faces for e in f.edges})
        bev = bmesh.ops.bevel(
            bm, geom=edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True
        )
        faces = [f for f in set(faces) | set(bev.get("faces", [])) if f.is_valid]
        set_mat_index(faces, mat_idx)
    return faces


def add_cyl(bm, p0_three, p1_three, r0, r1=None, segs=16, cap=True, mat_idx=0):
    """Add a cylinder/frustum between two Three.js points."""
    if r1 is None:
        r1 = r0
    a = t2b(*p0_three)
    b = t2b(*p1_three)
    diff = b - a
    length = diff.length
    if length < 1e-5:
        return []
    mid = (a + b) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
    mat = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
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
    verts = res["verts"]
    faces = list({f for v in verts for f in v.link_faces})
    set_mat_index(faces, mat_idx)
    for f in faces:
        f.smooth = True
    return faces


def add_ring(bm, center_three, major_r, minor_r, seg_major=48, seg_minor=10,
             angle_start=0.0, angle_end=2.0 * math.pi, rot_euler_b=(0, 0, 0), mat_idx=0):
    """Add a torus / curved structural rib or mounting ring."""
    m_rot = Euler(rot_euler_b, "XYZ").to_matrix().to_4x4()
    m_loc = Matrix.Translation(t2b(*center_three))
    xform = m_loc @ m_rot

    closed = abs((angle_end - angle_start) - 2.0 * math.pi) < 1e-3
    rings = []
    steps = seg_major if closed else seg_major + 1
    for i in range(steps):
        t = i / seg_major
        ang = angle_start + t * (angle_end - angle_start)
        ca, sa = math.cos(ang), math.sin(ang)
        ring = []
        for j in range(seg_minor):
            phi = 2.0 * math.pi * j / seg_minor
            cp, sp = math.cos(phi), math.sin(phi)
            rr = major_r + minor_r * cp
            p_local = Vector((rr * ca, rr * sa, minor_r * sp))
            ring.append(bm.verts.new(xform @ p_local))
        rings.append(ring)

    faces = []
    n_rings = len(rings)
    limit = n_rings if closed else n_rings - 1
    for i in range(limit):
        r_a = rings[i]
        r_b = rings[(i + 1) % n_rings]
        for j in range(seg_minor):
            j2 = (j + 1) % seg_minor
            f = bm.faces.new((r_a[j], r_b[j], r_b[j2], r_a[j2]))
            f.smooth = True
            f.material_index = mat_idx
            faces.append(f)
    return faces


def add_tube_along_points(bm, pts_three, radius, segs=10, mat_idx=0):
    """Sweep a circular tube along a 3D polyline (for cables, hoses, mount arms)."""
    pts = [t2b(*p) for p in pts_three]
    if len(pts) < 2:
        return []
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[i + 1] - pts[i - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(tan.z) < 0.92 else Vector((1, 0, 0))
        side = tan.cross(up).normalized()
        up2 = side.cross(tan).normalized()
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs
            offset = (side * math.cos(ang) + up2 * math.sin(ang)) * radius
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    faces = []
    for i in range(len(rings) - 1):
        ra, rb = rings[i], rings[i + 1]
        for j in range(segs):
            j2 = (j + 1) % segs
            f = bm.faces.new((ra[j], rb[j], rb[j2], ra[j2]))
            f.smooth = True
            f.material_index = mat_idx
            faces.append(f)
    return faces


def add_rivet_row(bm, p0_three, p1_three, normal_three, count=8, r=0.0045, mat_idx=1):
    """Add small low-poly rivet heads along a frame bar."""
    a = Vector(p0_three)
    b = Vector(p1_three)
    n = Vector(normal_three).normalized()
    for i in range(count):
        t = (i + 0.5) / count
        p = a.lerp(b, t)
        add_cyl(bm, tuple(p), tuple(p + n * 0.003), r, r * 0.6, segs=6, cap=True, mat_idx=mat_idx)


# ---------------------------------------------------------------------------
# Nose geometry builders (material indices on opaque mesh before bake)
# ---------------------------------------------------------------------------
# Material index palette for procedural pre-bake shading:
#   0 = Matt black aircraft interior paint (hull, panels, frames)
#   1 = Worn dark gunmetal / bare-edge aluminum (frames, rivets, levers, sight hardware)
#   2 = Black crackle-finish instrument enamel (Mk XIV gyro body, selector box)
#   3 = Dark worn leather/canvas (prone cushion & bolster)
#   4 = Brass / bronze hardware (fittings, release button, dial bezels)
#   5 = Rubber / braided cable (cables, vacuum hose, eye-pad)
#   6 = Stencilled switch panel face (dark black with crisp white RAF markings)


def hull_radius_and_center(tz):
    """
    Smooth nose fuselage cross-section matching lanc-inside.js:
      z = -3.60 (cockpit step): rx=0.94, ry=0.92, cy=0.68
      z = -5.08 (blister ring): rx=0.82, ry=0.82, cy=0.46
    """
    t = max(0.0, min(1.0, (-3.60 - tz) / (5.08 - 3.60)))
    rx = 0.94 + (0.82 - 0.94) * t
    ry = 0.92 + (0.82 - 0.92) * t
    cy = 0.68 + (0.46 - 0.68) * t
    return rx, ry, cy


def build_nose_hull_and_frames(bm_op, bm_gl):
    """
    Build the nose tunnel shell (z = -3.60..-5.08), side glazing panes,
    main circular blister mounting ring (z = -5.08), perspex nose dome
    (z = -5.08..-5.86), optically flat aiming panel at bottom-front of blister,
    and slim structural ribs/stringers.
    """
    uv_gl = bm_gl.loops.layers.uv.verify()

    # 1. Fuselage tunnel shell from z = -3.55 to -5.08
    # Open at the side-upper glazing cutouts between z = -4.35 and -5.08
    z_stations = [-3.55, -3.95, -4.35, -4.72, -5.08]
    n_ang = 40
    # Angles around the fuselage cross-section: 0 = starboard, pi/2 = top, pi = port, -pi/2 = bottom
    # Floor cuts across around y = -0.32 (angle ~ -125 deg to -55 deg)
    # Build full lower/side/upper solid shell from -3.55 to -4.35, and solid lower/top
    # with side window cutouts from -4.35 to -5.08.
    ring_verts = []
    for tz in z_stations:
        rx, ry, cy = hull_radius_and_center(tz)
        ring = []
        for i in range(n_ang):
            ang = -math.pi + 2.0 * math.pi * i / n_ang
            tx = rx * math.cos(ang)
            ty = cy + ry * math.sin(ang)
            ring.append(bm_op.verts.new(t2b(tx, ty, tz)))
        ring_verts.append(ring)

    # Solid hull faces (skip side window bays between z=-4.35 and -5.08)
    for zi in range(len(z_stations) - 1):
        ra = ring_verts[zi]
        rb = ring_verts[zi + 1]
        is_window_bay = zi >= 2  # z = -4.35 to -5.08
        for i in range(n_ang):
            i2 = (i + 1) % n_ang
            ang_mid = -math.pi + 2.0 * math.pi * (i + 0.5) / n_ang
            # Side glazing cutouts: upper-port (12 deg..56 deg mirrored) and upper-starboard
            # Specifically: starboard window [12..54 deg], port window [126..168 deg]
            deg = math.degrees(ang_mid)
            in_stbd_win = is_window_bay and (10.0 <= deg <= 56.0)
            in_port_win = is_window_bay and (124.0 <= deg <= 170.0)
            # Also leave bottom open below floor (y < -0.34, roughly -128..-52 deg)
            in_bottom = -128.0 <= deg <= -52.0
            if in_stbd_win or in_port_win or in_bottom:
                continue
            f = bm_op.faces.new((ra[i], ra[i2], rb[i2], rb[i]))
            f.smooth = True
            f.material_index = 0

    # Side glazing panes (port & starboard, 2 bays each: z=-4.35..-4.72 and -4.72..-5.08)
    for deg0, deg1 in [(10.0, 56.0), (124.0, 170.0)]:
        for z0, z1 in [(-4.35, -4.72), (-4.72, -5.08)]:
            segs_u, segs_v = 6, 4
            grid = []
            for iv in range(segs_v + 1):
                v = iv / segs_v
                tz = z0 + (z1 - z0) * v
                rx, ry, cy = hull_radius_and_center(tz)
                row = []
                for iu in range(segs_u + 1):
                    u = iu / segs_u
                    ang = math.radians(deg0 + (deg1 - deg0) * u)
                    tx = (rx - 0.008) * math.cos(ang)
                    ty = cy + (ry - 0.008) * math.sin(ang)
                    row.append(bm_gl.verts.new(t2b(tx, ty, tz)))
                grid.append(row)
            for iv in range(segs_v):
                for iu in range(segs_u):
                    f = bm_gl.faces.new((
                        grid[iv][iu], grid[iv][iu + 1],
                        grid[iv + 1][iu + 1], grid[iv + 1][iu]
                    ))
                    f.smooth = True
                    f.material_index = 0
                    u0, u1 = iu / segs_u, (iu + 1) / segs_u
                    v0, v1 = iv / segs_v, (iv + 1) / segs_v
                    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                    for loop, uv in zip(f.loops, uvs):
                        loop[uv_gl].uv = uv

    # 2. Internal circumferential fuselage frames (ribs) + longitudinal stringers
    for tz in [-3.72, -4.08, -4.35, -4.72]:
        rx, ry, cy = hull_radius_and_center(tz)
        r_avg = (rx + ry) * 0.5 - 0.022
        add_ring(
            bm_op, (0.0, cy, tz), r_avg, 0.017,
            seg_major=36, seg_minor=8,
            angle_start=-math.radians(52), angle_end=math.radians(232),
            rot_euler_b=(math.pi / 2, 0, 0), mat_idx=1,
        )

    # Longitudinal stringers along port & starboard walls (framing the side windows)
    for deg in [10.0, 56.0, 124.0, 170.0, -14.0, -166.0]:
        ang = math.radians(deg)
        pts = []
        for tz in [-3.60, -4.05, -4.35, -4.72, -5.08]:
            rx, ry, cy = hull_radius_and_center(tz)
            pts.append(((rx - 0.018) * math.cos(ang), cy + (ry - 0.018) * math.sin(ang), tz))
        add_tube_along_points(bm_op, pts, 0.014, segs=8, mat_idx=1)

    # 3. Main circular nose blister mounting ring at z = -5.08 (iconic Lancaster ring)
    # Slim flanged ring (major_r = 0.81, minor_r = 0.022) + inner lip
    add_ring(
        bm_op, (0.0, 0.46, -5.08), 0.812, 0.022,
        seg_major=52, seg_minor=10,
        rot_euler_b=(math.pi / 2, 0, 0), mat_idx=1,
    )
    add_ring(
        bm_op, (0.0, 0.46, -5.05), 0.822, 0.014,
        seg_major=52, seg_minor=8,
        rot_euler_b=(math.pi / 2, 0, 0), mat_idx=0,
    )

    # Subtle rivets around the main blister ring
    for i in range(28):
        ang = 2.0 * math.pi * i / 28
        rx_p = 0.798 * math.cos(ang)
        ry_p = 0.46 + 0.798 * math.sin(ang)
        add_cyl(
            bm_op,
            (rx_p, ry_p, -5.07),
            (rx_p, ry_p, -5.055),
            0.005, 0.0035, segs=6, cap=True, mat_idx=1,
        )

    # 4. Perspex nose blister dome (z = -5.08 to -5.88, centered at (0, 0.46, -5.08))
    # Blown clear perspex hemisphere with a recessed optically flat aiming panel
    # on the lower-front slope (for distortion-free Mk XIV bombing).
    dome_c = Vector((0.0, 0.46, -5.08))
    dome_r = 0.815
    n_lat = 18
    n_lon = 40
    dome_grid = []
    # Latitudes from rim (theta = pi/2) to apex (theta = 0.04)
    for ilat in range(n_lat + 1):
        # theta = 0 is forward apex (-Z), theta = pi/2 is rim (z = -5.08)
        theta = (math.pi * 0.50) * (1.0 - ilat / n_lat)
        # Slight flattening near the lower-front optically flat panel
        row = []
        for ilon in range(n_lon):
            phi = 2.0 * math.pi * ilon / n_lon
            sx = math.sin(theta) * math.cos(phi)
            sy = math.sin(theta) * math.sin(phi)
            sz = -math.cos(theta)  # forward is -Z
            tx = dome_c.x + dome_r * sx
            ty = dome_c.y + dome_r * sy
            tz = dome_c.z + dome_r * sz * 0.96  # slightly oblate like real Lancaster blister
            row.append(bm_gl.verts.new(t2b(tx, ty, tz)))
        dome_grid.append(row)

    # Create dome faces, cutting out the optically flat aiming window aperture
    # Aperture: lower-front region roughly x in [-0.23, 0.23], y in [-0.26, 0.14], z < -5.32
    for ilat in range(n_lat):
        for ilon in range(n_lon):
            ilon2 = (ilon + 1) % n_lon
            v00 = dome_grid[ilat][ilon]
            v10 = dome_grid[ilat][ilon2]
            v11 = dome_grid[ilat + 1][ilon2]
            v01 = dome_grid[ilat + 1][ilon]
            # Check centroid in Three.js coords: bx=tx, by=-tz, bz=ty
            cent = (v00.co + v10.co + v11.co + v01.co) * 0.25
            tx, ty, tz = cent.x, cent.z, -cent.y
            # Cut out below floor deck (y < -0.34)
            if ty < -0.34:
                continue
            f = bm_gl.faces.new((v00, v10, v11, v01))
            f.smooth = True
            f.material_index = 0
            # Map dome UVs radially from apex so center is (0.5, 0.5) clear and rim catches frost
            for loop in f.loops:
                co = loop.vert.co
                ltx, lty = co.x, co.z
                u = 0.5 + (ltx - dome_c.x) / (dome_r * 2.04)
                v = 0.5 + (lty - dome_c.y) / (dome_r * 2.04)
                loop[uv_gl].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, v)))

    # 5. Optically flat aiming panel frame + flat glass pane at bottom-forward of blister
    # Real Lancaster Mk I/III had a rectangular/trapezoidal flat optical glass panel
    # set into the lower chin of the perspex blister, angled ~38 deg from horizontal,
    # plus a slim frame bezel and wiper/demister duct.
    fp_w = 0.42
    fp_h = 0.34
    fp_center = (0.0, -0.14, -5.56)
    fp_tilt = math.radians(40.0)  # tilted forward-down

    # Frame bars around the flat aiming window (slim 1.8 cm alloy frame)
    c_b = t2b(*fp_center)
    rot_fp = Euler((-fp_tilt, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    hw, hh = fp_w * 0.5, fp_h * 0.5
    corners_local = [
        Vector((-hw, -hh, 0.0)),
        Vector((hw, -hh, 0.0)),
        Vector((hw, hh, 0.0)),
        Vector((-hw, hh, 0.0)),
    ]
    corners_b = [c_b + (rot_fp @ p) for p in corners_local]
    corners_t = [(p.x, p.z, -p.y) for p in corners_b]

    for i in range(4):
        p0 = corners_t[i]
        p1 = corners_t[(i + 1) % 4]
        add_cyl(bm_op, p0, p1, 0.013, 0.013, segs=8, cap=True, mat_idx=1)

    # Flat aiming glass quad (subdivided 4x4 with clean [0,1] UVs)
    fgrid = []
    for iv in range(5):
        v = iv / 4.0
        row = []
        for iu in range(5):
            u = iu / 4.0
            px = -hw + fp_w * u
            py = -hh + fp_h * v
            p_b = c_b + (rot_fp @ Vector((px, py, 0.0)))
            row.append(bm_gl.verts.new(p_b))
        fgrid.append(row)
    for iv in range(4):
        for iu in range(4):
            f = bm_gl.faces.new((
                fgrid[iv][iu], fgrid[iv][iu + 1],
                fgrid[iv + 1][iu + 1], fgrid[iv + 1][iu]
            ))
            f.smooth = False
            f.material_index = 0
            u0, u1 = iu / 4.0, (iu + 1) / 4.0
            v0, v1 = iv / 4.0, (iv + 1) / 4.0
            for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_gl].uv = uv

    # 6. Lower floor observation window frame (matching target frame lower-center window)
    # Recessed rectangular glass window in the nose floor at z = -5.18..-5.46
    add_box(bm_op, (0.0, -0.305, -5.14), (0.44, 0.025, 0.03), mat_idx=1)
    add_box(bm_op, (0.0, -0.305, -5.44), (0.44, 0.025, 0.03), mat_idx=1)
    add_box(bm_op, (-0.21, -0.305, -5.29), (0.03, 0.025, 0.32), mat_idx=1)
    add_box(bm_op, (0.21, -0.305, -5.29), (0.03, 0.025, 0.32), mat_idx=1)

    # Slim external/internal blister arch stiffener on top of dome (subtle, out of sightline)
    add_ring(
        bm_op, (0.0, 0.46, -5.08), 0.805, 0.011,
        seg_major=24, seg_minor=8,
        angle_start=math.radians(25), angle_end=math.radians(155),
        rot_euler_b=(0.0, math.pi / 2, 0.0), mat_idx=1,
    )


def build_floor_and_cushion(bm_op):
    """
    Build the stepped-down nose floor (y = -0.34, z = -3.58..-5.22),
    cockpit step bulkhead at z = -3.58, escape hatch rim, and the
    bomb aimer's quilted prone leather cushion + chest bolster.
    """
    # Main nose floor plates (leaving open cutout for lower floor window at z=-5.15..-5.43)
    add_box(bm_op, (0.0, -0.33, -4.36), (1.36, 0.05, 1.56), bevel=0.004, mat_idx=0)
    # Floor side wings flanking the forward floor window
    add_box(bm_op, (-0.42, -0.33, -5.30), (0.38, 0.05, 0.34), bevel=0.004, mat_idx=0)
    add_box(bm_op, (0.42, -0.33, -5.30), (0.38, 0.05, 0.34), bevel=0.004, mat_idx=0)
    # Forward chin sill under the blister
    add_box(bm_op, (0.0, -0.31, -5.50), (0.90, 0.05, 0.14), bevel=0.005, mat_idx=0)

    # Step-up riser at aft end (z = -3.60) connecting nose floor (-0.34) to cockpit floor (-0.04)
    add_box(bm_op, (0.0, -0.17, -3.58), (1.42, 0.32, 0.06), bevel=0.005, mat_idx=0)
    # Anti-slip tread strips on nose floor
    for i in range(4):
        tz = -3.76 - i * 0.14
        add_box(bm_op, (0.38, -0.30, tz), (0.34, 0.008, 0.02), mat_idx=1)

    # Nose escape hatch recessed rim on starboard floor
    add_box(bm_op, (0.34, -0.302, -4.45), (0.46, 0.012, 0.022), mat_idx=1)
    add_box(bm_op, (0.34, -0.302, -4.92), (0.46, 0.012, 0.022), mat_idx=1)
    add_box(bm_op, (0.12, -0.302, -4.685), (0.022, 0.012, 0.48), mat_idx=1)
    add_box(bm_op, (0.56, -0.302, -4.685), (0.022, 0.012, 0.48), mat_idx=1)

    # Bomb aimer's prone cushion (dark worn leather, tufted/ribbed, resting at x=-0.10)
    # Matches lanc-inside.js cushion footprint (-0.14, -0.24, -4.55)
    cush_x = -0.10
    cush_z0 = -3.92
    cush_z1 = -5.06
    # Base mattress pad
    add_box(bm_op, (cush_x, -0.265, (cush_z0 + cush_z1) * 0.5),
            (0.64, 0.075, abs(cush_z1 - cush_z0)), bevel=0.022, mat_idx=3)
    # Transverse quilted bolsters along the mattress
    for i in range(6):
        tz = cush_z0 - 0.10 - i * 0.18
        add_cyl(
            bm_op,
            (cush_x - 0.29, -0.232, tz),
            (cush_x + 0.29, -0.232, tz),
            0.032, 0.032, segs=12, cap=True, mat_idx=3,
        )
    # Forward chest/elbow bolster roll at z = -5.04
    add_cyl(
        bm_op,
        (cush_x - 0.30, -0.21, -5.04),
        (cush_x + 0.30, -0.21, -5.04),
        0.055, 0.055, segs=14, cap=True, mat_idx=3,
    )
    # Side leather edging straps
    add_box(bm_op, (cush_x - 0.31, -0.25, -4.49), (0.025, 0.05, 1.12), bevel=0.008, mat_idx=5)
    add_box(bm_op, (cush_x + 0.31, -0.25, -4.49), (0.025, 0.05, 1.12), bevel=0.008, mat_idx=5)


def build_front_turret_base(bm_op):
    """
    Build the underside of the Frazer-Nash FN5 front nose turret directly above
    the bomb aimer's station (y = 1.05..1.38, z = -4.35..-5.12):
    turret ring, apron floor, twin .303 Browning ammunition feed chutes & boxes,
    hydraulic pipes, and overhead grab rail.
    """
    # Turret base ring / bearing race overhead
    add_ring(
        bm_op, (0.0, 1.12, -4.82), 0.48, 0.038,
        seg_major=36, seg_minor=10,
        rot_euler_b=(0.0, 0.0, 0.0), mat_idx=1,
    )
    # Turret floor plate / apron overhanging the nose roof
    add_cyl(bm_op, (0.0, 1.14, -4.82), (0.0, 1.20, -4.82), 0.47, 0.45, segs=32, cap=True, mat_idx=0)
    # Central turret azimuth column / slip-ring housing descending slightly
    add_cyl(bm_op, (0.0, 1.04, -4.82), (0.0, 1.14, -4.82), 0.14, 0.16, segs=20, cap=True, mat_idx=2)
    add_cyl(bm_op, (0.0, 1.01, -4.82), (0.0, 1.04, -4.82), 0.08, 0.12, segs=16, cap=True, mat_idx=1)

    # Twin .303 Browning ammunition boxes & flexible feed chutes tucked port & starboard overhead
    for side in (-1.0, 1.0):
        # Ammo box bolted to upper nose wall
        add_box(bm_op, (side * 0.46, 0.96, -4.64), (0.16, 0.20, 0.34),
                rot_euler_b=(0.0, side * 0.28, 0.0), bevel=0.008, mat_idx=0)
        # Latch straps on ammo box
        add_box(bm_op, (side * 0.38, 0.96, -4.56), (0.015, 0.18, 0.022), mat_idx=1)
        add_box(bm_op, (side * 0.38, 0.96, -4.72), (0.015, 0.18, 0.022), mat_idx=1)
        # Ribbed metallic ammo feed chute curving from ammo box into turret base
        chute_pts = [
            (side * 0.40, 0.98, -4.76),
            (side * 0.34, 1.04, -4.82),
            (side * 0.24, 1.09, -4.84),
            (side * 0.15, 1.12, -4.84),
        ]
        add_tube_along_points(bm_op, chute_pts, 0.036, segs=8, mat_idx=1)

    # Overhead hydraulic / electrical conduit pipes running aft to cockpit
    for ox in (-0.22, -0.18, 0.20):
        pts = [(ox, 1.09, -4.82), (ox, 1.14, -4.40), (ox, 1.18, -3.95), (ox, 1.20, -3.60)]
        add_tube_along_points(bm_op, pts, 0.011, segs=8, mat_idx=1)

    # Curved overhead grab handle bar (used when standing up into FN5 turret)
    add_tube_along_points(
        bm_op,
        [(-0.34, 1.02, -4.38), (-0.26, 0.96, -4.38), (0.26, 0.96, -4.38), (0.34, 1.02, -4.38)],
        0.013, segs=8, mat_idx=1,
    )


def build_mk14_bombsight(bm_op, bm_gl, bm_ret):
    """
    Build the hero Mk XIV Stabilised Vector Bombsight sighting head on its mount
    (following wartime photo CH12283 and RAF Museum Mk XIVA references):
      - Port-side tubular mounting bracket & quick-release locking collar
      - Leveling platform & drift-scale drum
      - Cylindrical gyro-stabilizer housing (crackle black)
      - Collimator projector tube, lamp housing & right-side operating handle
      - Tilted rectangular reflector glass in slim black U-frame
      - Glowing amber-green sword-shaped aiming reticle plane
      - Hinged mirror-protector flap folded rearward
      - Flexible drive cables & vacuum hose to the port-wall Mk XIV computor box
    """
    uv_gl = bm_gl.loops.layers.uv.verify()
    uv_ret = bm_ret.loops.layers.uv.verify()

    # Sighting head center right in front of bomb aimer's face (Three.js coords)
    sx, sy, sz = -0.02, 0.06, -4.96

    # 1. Port-side tubular mounting shaft & structural bracket from nose wall/floor
    mount_pts = [
        (-0.58, -0.08, -4.76),
        (-0.42, -0.05, -4.86),
        (-0.24, -0.03, -4.93),
        (sx - 0.08, sy - 0.09, sz),
    ]
    add_tube_along_points(bm_op, mount_pts, 0.018, segs=12, mat_idx=1)
    # Vertical floor strut bracing the mount
    add_cyl(bm_op, (-0.26, -0.32, -4.92), (-0.24, -0.03, -4.93), 0.014, 0.014, segs=10, mat_idx=1)
    # Wall mounting flange on port fuselage
    add_box(bm_op, (-0.60, -0.08, -4.75), (0.04, 0.11, 0.11), bevel=0.004, mat_idx=1)
    # Quick-release locking collar & lever at the sight base
    add_cyl(bm_op, (sx - 0.11, sy - 0.09, sz), (sx - 0.04, sy - 0.09, sz), 0.026, 0.026, segs=14, mat_idx=1)
    add_cyl(bm_op, (sx - 0.09, sy - 0.09, sz), (sx - 0.13, sy - 0.04, sz + 0.03), 0.006, 0.005, segs=8, mat_idx=4)

    # 2. Mounting platform & azimuth drift-scale ring
    add_box(bm_op, (sx, sy - 0.085, sz), (0.14, 0.022, 0.14), bevel=0.004, mat_idx=1)
    add_cyl(bm_op, (sx, sy - 0.074, sz), (sx, sy - 0.042, sz), 0.062, 0.064, segs=24, mat_idx=2)
    # Engraved brass drift scale collar band
    add_cyl(bm_op, (sx, sy - 0.056, sz), (sx, sy - 0.046, sz), 0.065, 0.065, segs=24, mat_idx=4)

    # 3. Main Mk XIV gyro-stabilizer cylindrical drum & casting housing
    # Iconic crackle-black drum (~11 cm dia, ~10.5 cm tall) with cast side cheek plates
    add_cyl(bm_op, (sx, sy - 0.042, sz), (sx, sy + 0.068, sz), 0.056, 0.054, segs=24, mat_idx=2)
    # Top & bottom machined flange rings on gyro drum
    add_cyl(bm_op, (sx, sy + 0.062, sz), (sx, sy + 0.074, sz), 0.059, 0.057, segs=24, mat_idx=1)
    add_cyl(bm_op, (sx, sy - 0.044, sz), (sx, sy - 0.034, sz), 0.060, 0.060, segs=24, mat_idx=1)
    # Forward-left cast gearbox / 2:1 lever housing
    add_box(bm_op, (sx - 0.042, sy + 0.015, sz - 0.032), (0.065, 0.088, 0.075), bevel=0.006, mat_idx=2)
    # Right-side collimator drive gearbox & knurled knobs
    add_box(bm_op, (sx + 0.058, sy + 0.018, sz - 0.008), (0.048, 0.076, 0.072), bevel=0.005, mat_idx=2)
    add_cyl(bm_op, (sx + 0.082, sy + 0.024, sz + 0.012), (sx + 0.106, sy + 0.024, sz + 0.012),
            0.017, 0.017, segs=16, mat_idx=1)
    add_cyl(bm_op, (sx + 0.082, sy - 0.012, sz - 0.018), (sx + 0.104, sy - 0.012, sz - 0.018),
            0.013, 0.013, segs=14, mat_idx=4)

    # 4. Prominent collimator arm & projector tube projecting forward-upward
    add_box(bm_op, (sx + 0.048, sy + 0.082, sz - 0.055), (0.024, 0.088, 0.032),
            rot_euler_b=(0.35, 0.0, 0.0), bevel=0.004, mat_idx=1)
    # Optical collimator barrel (pointing up-back into the tilted reflector glass)
    add_cyl(bm_op, (sx, sy + 0.055, sz - 0.062), (sx, sy + 0.115, sz - 0.085),
            0.022, 0.026, segs=18, mat_idx=2)
    # Lamp house & brass dimmer cap at base of collimator
    add_cyl(bm_op, (sx, sy + 0.032, sz - 0.052), (sx, sy + 0.058, sz - 0.062),
            0.025, 0.023, segs=16, mat_idx=1)
    add_cyl(bm_op, (sx, sy + 0.022, sz - 0.048), (sx, sy + 0.032, sz - 0.052),
            0.018, 0.020, segs=14, mat_idx=4)

    # Manual range/collimator operating handle on the right side
    add_cyl(bm_op, (sx + 0.082, sy + 0.005, sz + 0.015), (sx + 0.145, sy - 0.020, sz + 0.045),
            0.007, 0.007, segs=10, mat_idx=1)
    add_cyl(bm_op, (sx + 0.142, sy - 0.018, sz + 0.044), (sx + 0.165, sy - 0.028, sz + 0.055),
            0.013, 0.012, segs=12, mat_idx=5)

    # Hinged metal reflector-protector flap (folded back toward the bomb aimer, covering spirit level)
    add_box(bm_op, (sx, sy + 0.082, sz + 0.045), (0.082, 0.006, 0.056),
            rot_euler_b=(-0.22, 0.0, 0.0), bevel=0.002, mat_idx=1)

    # 5. Tilted rectangular reflector glass (half-mirror) & slim black metal U-frame
    # Centered at (sx, sy + 0.128, sz - 0.010), tilted ~42 deg so the bomb aimer looks
    # down-forward through it and sees the glowing sword reticle projected onto the target.
    ref_c = Vector((sx, sy + 0.128, sz - 0.010))
    ref_w = 0.092
    ref_h = 0.086
    ref_tilt = math.radians(34.0)  # tilted top-forward toward the nose
    ref_c_b = t2b(*ref_c)
    rot_ref = Euler((ref_tilt, 0.0, 0.0), "XYZ").to_matrix().to_4x4()

    # Slim U-frame holding the reflector glass (left, right, bottom rails; top open like Mk XIV)
    hw, hh = ref_w * 0.5, ref_h * 0.5
    def ref_pt(lx, ly, lz=0.0):
        p_b = ref_c_b + (rot_ref @ Vector((lx, lz, ly)))
        return (p_b.x, p_b.z, -p_b.y)

    # Left & right side posts of reflector frame
    add_cyl(bm_op, ref_pt(-hw - 0.005, -hh), ref_pt(-hw - 0.005, hh * 0.65), 0.0055, 0.0055, segs=8, mat_idx=1)
    add_cyl(bm_op, ref_pt(hw + 0.005, -hh), ref_pt(hw + 0.005, hh * 0.65), 0.0055, 0.0055, segs=8, mat_idx=1)
    # Bottom support bar + trunnion hinges
    add_cyl(bm_op, ref_pt(-hw - 0.008, -hh - 0.004), ref_pt(hw + 0.008, -hh - 0.004), 0.0065, 0.0065, segs=8, mat_idx=1)
    # Support struts connecting reflector frame down to gyro body
    add_cyl(bm_op, (sx - 0.048, sy + 0.068, sz - 0.008), ref_pt(-hw - 0.005, -hh), 0.006, 0.006, segs=8, mat_idx=1)
    add_cyl(bm_op, (sx + 0.048, sy + 0.068, sz - 0.008), ref_pt(hw + 0.005, -hh), 0.006, 0.006, segs=8, mat_idx=1)

    # Reflector glass plate (chamfered top corners, clear glass in bm_gl)
    ch = 0.014
    poly_local = [
        (-hw, -hh),
        (hw, -hh),
        (hw, hh - ch),
        (hw - ch, hh),
        (-hw + ch, hh),
        (-hw, hh - ch),
    ]
    gl_verts = [bm_gl.verts.new(ref_c_b + (rot_ref @ Vector((lx, 0.0, ly)))) for lx, ly in poly_local]
    f_ref = bm_gl.faces.new(gl_verts)
    f_ref.smooth = False
    f_ref.material_index = 0
    # Center UVs in the clear middle of the frost texture (0.45..0.55) so reflector is NEVER frosted
    for loop, (lx, ly) in zip(f_ref.loops, poly_local):
        loop[uv_gl].uv = (0.5 + lx * 0.4, 0.5 + ly * 0.4)

    # Glowing sword-shaped aiming reticle plane (offset 1.5 mm toward eye on the reflector glass)
    ret_corners = [
        (-hw * 0.92, -hh * 0.92, 0.0, 0.0),
        (hw * 0.92, -hh * 0.92, 1.0, 0.0),
        (hw * 0.92, hh * 0.92, 1.0, 1.0),
        (-hw * 0.92, hh * 0.92, 0.0, 1.0),
    ]
    ret_verts = [
        bm_ret.verts.new(ref_c_b + (rot_ref @ Vector((lx, -0.0015, ly))))
        for lx, ly, _, _ in ret_corners
    ]
    f_ret = bm_ret.faces.new(ret_verts)
    f_ret.smooth = False
    f_ret.material_index = 0
    for loop, (_, _, u, v) in zip(f_ret.loops, ret_corners):
        loop[uv_ret].uv = (u, v)

    # 6. Flexible drive cables & vacuum hose looping from sight head to port-wall Mk XIV computor
    cable1 = [
        (sx - 0.05, sy - 0.04, sz + 0.03),
        (sx - 0.22, sy - 0.12, sz + 0.12),
        (-0.46, -0.04, -5.00),
        (-0.66, 0.12, -4.82),
    ]
    cable2 = [
        (sx - 0.03, sy - 0.06, sz + 0.05),
        (sx - 0.24, sy - 0.18, sz + 0.18),
        (-0.48, -0.10, -4.94),
        (-0.66, 0.06, -4.76),
    ]
    add_tube_along_points(bm_op, cable1, 0.009, segs=8, mat_idx=5)
    add_tube_along_points(bm_op, cable2, 0.007, segs=8, mat_idx=5)

    # Mk XIV Computor box mounted on port fuselage wall (x = -0.70, y = 0.18, z = -4.68)
    add_box(bm_op, (-0.70, 0.18, -4.68), (0.20, 0.26, 0.34),
            rot_euler_b=(0.0, 0.18, 0.0), bevel=0.008, mat_idx=2)
    # Wind & altitude setting dials on the computor face
    for dz in (-0.08, 0.06):
        for dy in (-0.05, 0.06):
            add_cyl(
                bm_op,
                (-0.60, 0.18 + dy, -4.68 + dz),
                (-0.575, 0.18 + dy, -4.68 + dz),
                0.026, 0.022, segs=14, mat_idx=1,
            )


def build_selector_panel_and_release(bm_op):
    """
    Build the starboard bomb selector & fuzing panel (right wall, x ~ 0.66..0.82,
    y ~ 0.02..0.52, z ~ -4.35..-5.00) and the bomb-release "tit" push-button
    on its coiled cable within gloved reach on the right-front edge of the cushion.
    """
    # Main bomb selector / distributor panel box bolted to starboard wall, angled slightly toward eye
    px, py, pz = 0.67, 0.25, -4.68
    tilt_y = -0.20  # tilted slightly inward toward nose floor

    # Panel backing chassis & mounting brackets
    add_box(bm_op, (px + 0.04, py, pz), (0.10, 0.44, 0.56),
            rot_euler_b=(0.0, tilt_y, 0.0), bevel=0.008, mat_idx=2)
    # Raised faceplate (slightly inset)
    add_box(bm_op, (px - 0.012, py, pz), (0.016, 0.40, 0.52),
            rot_euler_b=(0.0, tilt_y, 0.0), bevel=0.003, mat_idx=6)

    # Helper to place controls on the angled starboard panel face
    # Face normal points roughly (-cos(tilt_y), -sin(tilt_y), 0) in Three.js
    def panel_pt(du_aft, dv_up, depth_in=0.0):
        # du_aft along Z (+ aft, - forward), dv_up along Y
        nx = -math.cos(tilt_y)
        ny = -math.sin(tilt_y)
        tx = px - 0.020 + dv_up * math.sin(tilt_y) + depth_in * nx
        ty = py + dv_up * math.cos(tilt_y) + depth_in * ny
        tz = pz + du_aft
        return (tx, ty, tz)

    # 1. Two rows of 7 bomb-station selector toggle switches (14 stations) with guard rails
    for row_i, dv in enumerate((0.11, 0.02)):
        # Horizontal metal switch guard bars above & below row
        add_cyl(bm_op, panel_pt(-0.21, dv + 0.024, 0.012), panel_pt(0.19, dv + 0.024, 0.012),
                0.0035, 0.0035, segs=6, mat_idx=1)
        add_cyl(bm_op, panel_pt(-0.21, dv - 0.024, 0.012), panel_pt(0.19, dv - 0.024, 0.012),
                0.0035, 0.0035, segs=6, mat_idx=1)
        for col_i in range(7):
            du = -0.18 + col_i * 0.058
            # Switch hex nut bezel
            add_cyl(bm_op, panel_pt(du, dv, 0.0), panel_pt(du, dv, 0.008),
                    0.008, 0.007, segs=6, mat_idx=4)
            # Toggle bat (some switched up/live, some down)
            up_ang = 0.014 if (col_i + row_i) % 3 != 0 else -0.012
            add_cyl(bm_op, panel_pt(du, dv, 0.007), panel_pt(du, dv + up_ang, 0.028),
                    0.003, 0.0042, segs=8, mat_idx=1)

    # 2. Lower fuzing & distributor controls (Nose/Tail fuse selectors, Salvo/Stick rotary dial)
    # Three rotary bakelite selector knobs with pointer skirts
    for du in (-0.16, -0.04, 0.08):
        add_cyl(bm_op, panel_pt(du, -0.10, 0.0), panel_pt(du, -0.10, 0.014),
                0.024, 0.022, segs=16, mat_idx=1)
        add_cyl(bm_op, panel_pt(du, -0.10, 0.014), panel_pt(du, -0.10, 0.032),
                0.016, 0.014, segs=14, mat_idx=5)
        # Brass pointer bar across knob
        add_box(bm_op, panel_pt(du, -0.10, 0.032), (0.006, 0.028, 0.008),
                rot_euler_b=(0.4 + du * 4.0, tilt_y, 0.0), mat_idx=4)

    # 3. Guarded Master Bomb Switch & Emergency Jettison lever (aft-lower corner)
    add_box(bm_op, panel_pt(0.19, -0.09, 0.016), (0.032, 0.068, 0.046),
            rot_euler_b=(0.0, tilt_y, 0.0), bevel=0.003, mat_idx=1)
    add_cyl(bm_op, panel_pt(0.19, -0.09, 0.010), panel_pt(0.19, -0.06, 0.044),
            0.005, 0.009, segs=10, mat_idx=4)

    # 4. Dim shrouded indicator lamp bezels along top edge of panel
    for col_i in range(4):
        du = -0.15 + col_i * 0.09
        add_cyl(bm_op, panel_pt(du, 0.17, 0.0), panel_pt(du, 0.17, 0.016),
                0.010, 0.008, segs=12, mat_idx=4)

    # 5. Secondary fuzing junction box & conduit pipes aft of selector panel
    add_box(bm_op, (0.76, 0.14, -4.18), (0.10, 0.22, 0.24),
            rot_euler_b=(0.0, -0.18, 0.0), bevel=0.006, mat_idx=0)
    # Conduit loom running from junction box into selector panel and forward
    loom1 = [(0.74, 0.22, -4.06), (0.72, 0.22, -4.40), (0.68, 0.04, -4.74), (0.62, -0.14, -4.96)]
    loom2 = [(0.74, 0.16, -4.06), (0.72, 0.15, -4.40), (0.68, -0.02, -4.74)]
    add_tube_along_points(bm_op, loom1, 0.011, segs=8, mat_idx=1)
    add_tube_along_points(bm_op, loom2, 0.009, segs=8, mat_idx=5)

    # 6. Bomb-release "tit" (handheld push-button release switch) on coiled cable
    # Positioned within gloved reach on the right-front corner of the cushion
    tit_base = (0.25, -0.20, -4.84)
    tit_top = (0.22, -0.10, -4.90)
    # Cylindrical handgrip body (knurled black bakelite/metal)
    add_cyl(bm_op, tit_base, tit_top, 0.018, 0.017, segs=16, mat_idx=5)
    # Upper collar & guard shroud around the release button
    add_cyl(bm_op, tit_top, (0.215, -0.085, -4.908), 0.020, 0.019, segs=16, mat_idx=1)
    # Prominent thumb push-button ("the tit") in worn brass
    add_cyl(bm_op, (0.215, -0.085, -4.908), (0.210, -0.070, -4.916), 0.011, 0.009, segs=14, mat_idx=4)

    # Coiled rubber cable curving from starboard selector box across floor to the release grip
    cable_pts = []
    p_start = Vector((0.64, -0.12, -4.84))
    p_mid1 = Vector((0.50, -0.26, -4.88))
    p_mid2 = Vector((0.36, -0.27, -4.86))
    p_end = Vector(tit_base)
    n_seg = 18
    for i in range(n_seg + 1):
        t = i / n_seg
        # Cubic Bezier
        mt = 1.0 - t
        p = (mt**3) * p_start + 3 * (mt**2) * t * p_mid1 + 3 * mt * (t**2) * p_mid2 + (t**3) * p_end
        cable_pts.append((p.x, p.y, p.z))
    add_tube_along_points(bm_op, cable_pts, 0.0065, segs=8, mat_idx=5)


# ---------------------------------------------------------------------------
# Procedural pre-bake materials (rich matt-black paint, worn edges, leather, stencils)
# ---------------------------------------------------------------------------
def make_prebake_materials():
    """
    Create 7 procedural Cycles materials assigned to face material indices on
    nose_opaque before baking into the single 2048x2048 colour+AO atlas.
    """
    mats = []

    def base_pbr(name, color, rough, metal=0.0, wear_color=None, wear_amt=0.35, bump_scale=40.0, bump_str=0.08):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

        # Base colour slightly varied by procedural grime noise
        mix_grime = nt.nodes.new("ShaderNodeMix")
        mix_grime.data_type = "RGBA"
        mix_grime.inputs["Factor"].default_value = 0.28
        mix_grime.inputs["A"].default_value = (*color, 1.0)
        mix_grime.inputs["B"].default_value = (color[0] * 0.65, color[1] * 0.65, color[2] * 0.68, 1.0)
        nt.links.new(noise.outputs["Fac"], mix_grime.inputs["Factor"])

        col_out = mix_grime.outputs["Result"]

        # Edge wear via Geometry Pointiness + Noise
        if wear_color is not None and wear_amt > 0.0:
            geom = nt.nodes.new("ShaderNodeNewGeometry")
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0.51
            ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
            ramp.color_ramp.elements[1].position = 0.58
            ramp.color_ramp.elements[1].color = (wear_amt, wear_amt, wear_amt, 1.0)
            nt.links.new(geom.outputs["Pointiness"], ramp.inputs["Fac"])

            mix_wear = nt.nodes.new("ShaderNodeMix")
            mix_wear.data_type = "RGBA"
            mix_wear.inputs["B"].default_value = (*wear_color, 1.0)
            nt.links.new(ramp.outputs["Color"], mix_wear.inputs["Factor"])
            nt.links.new(col_out, mix_wear.inputs["A"])
            col_out = mix_wear.outputs["Result"]

        # Ambient Occlusion baked directly into colour for rich cramped depth!
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 0.42
        nt.links.new(col_out, ao.inputs["Color"])

        # Darken crevices with AO^1.35 while keeping a dark floor
        ao_pow = nt.nodes.new("ShaderNodeMath")
        ao_pow.operation = "POWER"
        ao_pow.inputs[1].default_value = 1.45
        nt.links.new(ao.outputs["AO"], ao_pow.inputs[0])

        ao_map = nt.nodes.new("ShaderNodeMapRange")
        ao_map.inputs["From Min"].default_value = 0.0
        ao_map.inputs["From Max"].default_value = 1.0
        ao_map.inputs["To Min"].default_value = 0.22
        ao_map.inputs["To Max"].default_value = 1.05
        nt.links.new(ao_pow.outputs["Value"], ao_map.inputs["Value"])

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 1.0
        nt.links.new(col_out, mix_ao.inputs["A"])
        nt.links.new(ao_map.outputs["Result"], mix_ao.inputs["B"])

        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

        if bump_str > 0.0:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = bump_str
            bump.inputs["Distance"].default_value = 0.004
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        return mat

    # 0: Matt black aircraft interior paint (true deep matt black with worn grey edges)
    mats.append(base_pbr("NoseMattBlack", (0.042, 0.044, 0.048), rough=0.88, metal=0.12,
                         wear_color=(0.24, 0.26, 0.28), wear_amt=0.45, bump_scale=32.0, bump_str=0.06))
    # 1: Worn dark gunmetal / rubbed aluminum frame edges (catches fire rim highlights)
    mats.append(base_pbr("NoseWornMetal", (0.14, 0.15, 0.16), rough=0.48, metal=0.68,
                         wear_color=(0.44, 0.46, 0.48), wear_amt=0.60, bump_scale=48.0, bump_str=0.05))
    # 2: Black crackle instrument enamel (Mk XIV sight body, selector box)
    mats.append(base_pbr("NoseCrackleBlack", (0.036, 0.038, 0.042), rough=0.70, metal=0.28,
                         wear_color=(0.30, 0.32, 0.34), wear_amt=0.52, bump_scale=160.0, bump_str=0.12))
    # 3: Dark worn leather/canvas prone cushion
    mats.append(base_pbr("NoseLeather", (0.12, 0.068, 0.040), rough=0.72, metal=0.02,
                         wear_color=(0.22, 0.13, 0.08), wear_amt=0.40, bump_scale=55.0, bump_str=0.14))
    # 4: Worn brass / bronze fittings & release button
    mats.append(base_pbr("NoseBrass", (0.46, 0.34, 0.12), rough=0.36, metal=0.84,
                         wear_color=(0.66, 0.54, 0.24), wear_amt=0.35, bump_scale=60.0, bump_str=0.03))
    # 5: Matte black rubber / braided cable
    mats.append(base_pbr("NoseRubber", (0.032, 0.032, 0.035), rough=0.82, metal=0.02,
                         wear_color=(0.10, 0.10, 0.10), wear_amt=0.22, bump_scale=90.0, bump_str=0.07))
    # 6: Selector panel faceplate (deep matt black with crisp edge wear)
    mats.append(base_pbr("NosePanelFace", (0.038, 0.040, 0.044), rough=0.78, metal=0.16,
                         wear_color=(0.28, 0.30, 0.32), wear_amt=0.48, bump_scale=85.0, bump_str=0.04))

    return mats


def make_glass_material(frost_img):
    """
    Clear perspex with crystalline rime frost ONLY around panel edges.
    Uses transparent BSDF mixed with glossy/translucent frosted rime driven by
    frost_img alpha so the burning town below reads crisply through the middle.
    """
    mat = bpy.data.materials.new("NosePerspex")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = frost_img
    tex.extension = "CLIP"

    # Clear glass path: crystal clear + very subtle grazing reflection
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.97, 0.98, 1.0, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.85, 0.90, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.08

    fresnel = nt.nodes.new("ShaderNodeLayerWeight")
    fresnel.inputs["Blend"].default_value = 0.03

    mix_clear = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fresnel.outputs["Fresnel"], mix_clear.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_clear.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_clear.inputs[2])

    # Frosted rime path: cool crystalline ice that catches fire glow & moonlight at edges only
    frost_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    frost_bsdf.inputs["Base Color"].default_value = (0.58, 0.65, 0.74, 1.0)
    frost_bsdf.inputs["Roughness"].default_value = 0.72
    frost_bsdf.inputs["Specular IOR Level"].default_value = 0.30

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex.outputs["Alpha"], mix_final.inputs["Fac"])
    nt.links.new(mix_clear.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(frost_bsdf.outputs["BSDF"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])

    return mat


def make_reticle_material(reticle_img):
    """Emissive amber-green Mk XIV sword reticle on transparent reflector plane."""
    mat = bpy.data.materials.new("NoseReticle")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = reticle_img
    tex.extension = "CLIP"

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 7.5
    nt.links.new(tex.outputs["Color"], emit.inputs["Color"])

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_baked_export_material(atlas_img):
    """
    Single clean Principled BSDF material for nose_opaque using the baked
    colour+AO atlas (ready for glTF export and Cycles mock-up render).
    """
    mat = bpy.data.materials.new("NoseBakedAtlas")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.76
    bsdf.inputs["Metallic"].default_value = 0.16
    bsdf.inputs["Specular IOR Level"].default_value = 0.38

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = atlas_img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_glb_glass_material(frost_img):
    """glTF-friendly transparent frosted glass material for export."""
    mat = bpy.data.materials.new("NosePerspexGLB")
    mat.use_nodes = True
    mat.blend_method = "BLEND"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Metallic"].default_value = 0.05
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = frost_img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_glb_reticle_material(reticle_img):
    """glTF-friendly emissive reticle material for export."""
    mat = bpy.data.materials.new("NoseReticleGLB")
    mat.use_nodes = True
    mat.blend_method = "BLEND"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Emission Strength"].default_value = 4.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = reticle_img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# UV unwrap & AO + colour atlas baking
# ---------------------------------------------------------------------------
def setup_cycles(samples):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.022
    scene.cycles.use_denoising = False
    scene.cycles.sample_clamp_direct = 14.0
    scene.cycles.sample_clamp_indirect = 2.0
    # AO is already baked into the atlas, so direct lighting + 1 glossy bounce
    # gives crisp, low-noise night renders at 3x speed.
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 0
    scene.cycles.glossy_bounces = 1
    scene.cycles.transmission_bounces = 1
    scene.cycles.transparent_max_bounces = 3
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    scene.view_settings.exposure = 0.12


def smart_unwrap_and_bake(obj_opaque):
    """
    UV-unwrap nose_opaque into a single 0..1 atlas and bake DIFFUSE (Color only,
    which includes our procedural grime, worn edges, and Cycles Ambient Occlusion!)
    into assets/models/nose-atlas.jpg.
    """
    bpy.ops.object.select_all(action="DESELECT")
    obj_opaque.select_set(True)
    bpy.context.view_layer.objects.active = obj_opaque

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.008, area_weight=0.5)
    bpy.ops.object.mode_set(mode="OBJECT")

    if SKIP_BAKE and os.path.exists(OUT_ATLAS):
        print(f"[nose] Skipping bake; reusing {OUT_ATLAS}")
        img = bpy.data.images.load(OUT_ATLAS, check_existing=True)
        return img

    print(f"[nose] Baking {ATLAS_SIZE}x{ATLAS_SIZE} AO + matt-black paint atlas ({BAKE_SAMPLES} samples)...")
    t0 = time.time()
    setup_cycles(BAKE_SAMPLES)
    scene = bpy.context.scene
    scene.cycles.use_denoising = False  # clean direct diffuse+AO bake

    bake_img = bpy.data.images.new("NoseAtlasBake", width=ATLAS_SIZE, height=ATLAS_SIZE, alpha=False)
    bake_img.colorspace_settings.name = "sRGB"

    # Add an unconnected active Image Texture node to every material slot on obj_opaque
    for mat in obj_opaque.data.materials:
        nt = mat.node_tree
        img_node = nt.nodes.new("ShaderNodeTexImage")
        img_node.image = bake_img
        img_node.select = True
        nt.nodes.active = img_node

    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    scene.render.bake.margin = 6
    bpy.ops.object.bake(type="DIFFUSE")

    # Save as JPEG (Q88) <= 2 MB budget
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 88
    bake_img.filepath_raw = OUT_ATLAS
    bake_img.save_render(OUT_ATLAS, scene=scene)
    # Reload saved JPEG so both GLB and render use exact final compressed atlas
    loaded = bpy.data.images.load(OUT_ATLAS, check_existing=True)
    print(f"[nose] Baked atlas in {time.time() - t0:.1f}s -> {OUT_ATLAS} ({os.path.getsize(OUT_ATLAS)//1024} KB)")
    return loaded


# ---------------------------------------------------------------------------
# Render-only night backdrop & burning town lighting (NOT exported to GLB)
# ---------------------------------------------------------------------------
def build_night_backdrop_and_lights(col_env):
    """
    Build the blackout night sky, burning industrial town far below, red/green
    Pathfinder target markers, incendiary clusters, and faint searchlight beams
    for the Push-1 mock-up stills. Light comes ONLY from below and the sight.
    """
    scene = bpy.context.scene
    world = bpy.data.worlds.new("NightWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    # Near-black night navy sky (no dusk/sunset band!)
    bg.inputs["Color"].default_value = (0.0015, 0.0028, 0.0065, 1.0)
    bg.inputs["Strength"].default_value = 0.6
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # 1. Burning town plane far below & ahead (visible through blister & aiming panel)
    bm = bmesh.new()
    # Ground at y_three = -18 m, z_three = -20..-95 m (angled perspective)
    pts = [
        t2b(-45.0, -18.0, -12.0),
        t2b(45.0, -18.0, -12.0),
        t2b(55.0, -18.0, -95.0),
        t2b(-55.0, -18.0, -95.0),
    ]
    verts = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(verts)
    uv_layer = bm.loops.layers.uv.verify()
    for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_layer].uv = uv

    # Procedural burning blackout town shader (pure blackout ground + intense fire pockets
    # + incendiary sparkles + drifting orange-underlit smoke)
    mat_city = bpy.data.materials.new("BurningTownBackdrop")
    mat_city.use_nodes = True
    cnt = mat_city.node_tree
    cnt.nodes.clear()
    c_out = cnt.nodes.new("ShaderNodeOutputMaterial")
    emit = cnt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0

    tc = cnt.nodes.new("ShaderNodeTexCoord")
    # Large fire cluster noise
    n_fire = cnt.nodes.new("ShaderNodeTexNoise")
    n_fire.inputs["Scale"].default_value = 9.0
    n_fire.inputs["Detail"].default_value = 8.0
    n_fire.inputs["Roughness"].default_value = 0.65
    cnt.links.new(tc.outputs["UV"], n_fire.inputs["Vector"])

    # Fine incendiary sparkle noise
    n_spark = cnt.nodes.new("ShaderNodeTexVoronoi")
    n_spark.inputs["Scale"].default_value = 95.0
    cnt.links.new(tc.outputs["UV"], n_spark.inputs["Vector"])

    # Fire colour ramp (deep blackout -> warm smoky orange -> intense conflagration -> hot core)
    ramp_f = cnt.nodes.new("ShaderNodeValToRGB")
    e0 = ramp_f.color_ramp.elements[0]
    e0.position = 0.44
    e0.color = (0.002, 0.002, 0.004, 1.0)
    e1 = ramp_f.color_ramp.elements[1]
    e1.position = 0.56
    e1.color = (0.65, 0.14, 0.015, 1.0)
    e2 = ramp_f.color_ramp.elements.new(0.66)
    e2.color = (3.6, 1.15, 0.14, 1.0)
    e3 = ramp_f.color_ramp.elements.new(0.77)
    e3.color = (8.5, 4.8, 1.4, 1.0)
    cnt.links.new(n_fire.outputs["Fac"], ramp_f.inputs["Fac"])

    # Sparkle ramp (bright incendiary carpet clusters)
    ramp_s = cnt.nodes.new("ShaderNodeValToRGB")
    ramp_s.color_ramp.elements[0].position = 0.0
    ramp_s.color_ramp.elements[0].color = (9.0, 6.5, 3.0, 1.0)
    ramp_s.color_ramp.elements[1].position = 0.11
    ramp_s.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    cnt.links.new(n_spark.outputs["Distance"], ramp_s.inputs["Fac"])

    # Combine fires + incendiaries, masked to central target zone
    grad = cnt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    mp = cnt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1.0, -0.80, 0.0)
    mp.inputs["Scale"].default_value = (2.0, 1.85, 1.0)
    cnt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    cnt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])

    add_col = cnt.nodes.new("ShaderNodeMix")
    add_col.data_type = "RGBA"
    add_col.blend_type = "ADD"
    add_col.inputs["Factor"].default_value = 0.75
    cnt.links.new(ramp_f.outputs["Color"], add_col.inputs["A"])
    cnt.links.new(ramp_s.outputs["Color"], add_col.inputs["B"])

    mask_mul = cnt.nodes.new("ShaderNodeMix")
    mask_mul.data_type = "RGBA"
    mask_mul.blend_type = "MULTIPLY"
    mask_mul.inputs["Factor"].default_value = 1.0
    cnt.links.new(add_col.outputs["Result"], mask_mul.inputs["A"])
    cnt.links.new(grad.outputs["Fac"], mask_mul.inputs["B"])

    cnt.links.new(mask_mul.outputs["Result"], emit.inputs["Color"])
    cnt.links.new(emit.outputs["Emission"], c_out.inputs["Surface"])

    new_mesh_obj("EnvBurningTown", bm, col_env, mat_city)

    # 2. Pathfinder Target Indicators (red & green cascading flares in the night distance)
    rng = random.Random(1944)
    for label, col_rgb, center_t in [
        ("TI_Red", (1.0, 0.14, 0.05), (4.2, -3.0, -36.0)),
        ("TI_Green", (0.14, 1.0, 0.28), (11.5, -1.6, -44.0)),
        ("TI_Flare", (1.0, 0.92, 0.72), (-5.2, -0.8, -40.0)),
    ]:
        bm_ti = bmesh.new()
        for k in range(16):
            ox = rng.gauss(0.0, 0.75)
            oy = -k * 0.24 + rng.gauss(0.0, 0.22)
            oz = rng.gauss(0.0, 0.5)
            r = 0.11 if k < 4 else 0.065
            bmesh.ops.create_icosphere(
                bm_ti, subdivisions=1, radius=r,
                matrix=Matrix.Translation(t2b(center_t[0] + ox, center_t[1] + oy, center_t[2] + oz)),
            )
        m_ti = bpy.data.materials.new(label)
        m_ti.use_nodes = True
        e = m_ti.node_tree.nodes.get("Principled BSDF")
        e.inputs["Base Color"].default_value = (*col_rgb, 1.0)
        e.inputs["Emission Color"].default_value = (*col_rgb, 1.0)
        e.inputs["Emission Strength"].default_value = 22.0
        new_mesh_obj(label, bm_ti, col_env, m_ti)

    # 3. Warm orange fire-glow area light from below-forward (primary interior light!)
    l_fire_data = bpy.data.lights.new("FireUnderGlow", type="AREA")
    l_fire_data.shape = "RECTANGLE"
    l_fire_data.size = 3.0
    l_fire_data.size_y = 2.4
    l_fire_data.color = (1.0, 0.36, 0.08)
    l_fire_data.energy = 68.0
    l_fire = bpy.data.objects.new("FireUnderGlow", l_fire_data)
    col_env.objects.link(l_fire)
    l_fire.location = t2b(0.20, -0.85, -6.35)
    l_fire.visible_camera = False
    l_fire.visible_glossy = False
    direction = (t2b(0.0, 0.22, -4.65) - l_fire.location).normalized()
    l_fire.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    # 4. Warm fire-bounce point light inside the blister bowl (lights Mk XIV sight,
    #    blister ribs, frosted rim, cushion, release "tit", and starboard selector panel!)
    l_bounce_data = bpy.data.lights.new("FireInsideBounce", type="POINT")
    l_bounce_data.color = (1.0, 0.40, 0.10)
    l_bounce_data.energy = 6.2
    l_bounce_data.shadow_soft_size = 0.35
    l_bounce = bpy.data.objects.new("FireInsideBounce", l_bounce_data)
    col_env.objects.link(l_bounce)
    l_bounce.location = t2b(0.16, -0.06, -5.28)
    l_bounce.visible_camera = False
    l_bounce.visible_glossy = False

    # 5. Subtle warm bounce into the starboard selector panel from below-left
    l_side_data = bpy.data.lights.new("FireSideBounce", type="POINT")
    l_side_data.color = (1.0, 0.44, 0.12)
    l_side_data.energy = 4.2
    l_side_data.shadow_soft_size = 0.28
    l_side = bpy.data.objects.new("FireSideBounce", l_side_data)
    col_env.objects.link(l_side)
    l_side.location = t2b(0.15, 0.10, -4.66)
    l_side.visible_camera = False
    l_side.visible_glossy = False

    # 6. Subtle cold moonlight rim from upper-port (picks out frost crystals & metal edges)
    l_moon_data = bpy.data.lights.new("MoonRim", type="SUN")
    l_moon_data.color = (0.48, 0.66, 1.0)
    l_moon_data.energy = 0.28
    l_moon_data.angle = math.radians(5.0)
    l_moon = bpy.data.objects.new("MoonRim", l_moon_data)
    col_env.objects.link(l_moon)
    dir_m = (t2b(0.0, 0.0, -5.0) - t2b(-3.5, 4.5, -4.0)).normalized()
    l_moon.rotation_euler = dir_m.to_track_quat("-Z", "Y").to_euler()


# ---------------------------------------------------------------------------
# Camera setup (exact 50 deg vertical, 2.16:1 lens matching Three.js VIEWS.nose)
# ---------------------------------------------------------------------------
def make_camera(name, pos_three, yaw_three, pitch_three, col_env):
    cam_data = bpy.data.cameras.new(name)
    cam_data.sensor_fit = "VERTICAL"
    cam_data.lens_unit = "FOV"
    cam_data.angle = math.radians(CAM_VFOV_DEG)
    cam_data.clip_start = 0.05
    cam_data.clip_end = 300.0

    cam_obj = bpy.data.objects.new(name, cam_data)
    col_env.objects.link(cam_obj)
    cam_obj.location = t2b(*pos_three)

    # Convert Three.js yaw/pitch (forward = -Z_three = +Y_blender) to Blender camera Euler.
    # At yaw=0, pitch=0: Three.js forward is (0, 0, -1) -> Blender (0, 1, 0).
    # Positive yaw turns left (-X_three = -X_blender).
    # Negative pitch tilts down (-Y_three = -Z_blender).
    fwd_three = Vector((
        -math.sin(yaw_three) * math.cos(pitch_three),
        math.sin(pitch_three),
        -math.cos(yaw_three) * math.cos(pitch_three),
    ))
    fwd_b = t2b(*fwd_three).normalized()
    cam_obj.rotation_euler = fwd_b.to_track_quat("-Z", "Y").to_euler()
    return cam_obj


def render_still(cam_obj, filepath):
    scene = bpy.context.scene
    scene.camera = cam_obj
    scene.render.resolution_x = RENDER_W
    scene.render.resolution_y = RENDER_H
    scene.render.resolution_percentage = RENDER_SCALE
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 86
    scene.render.filepath = filepath
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    kb = os.path.getsize(filepath) // 1024
    print(f"[nose] Rendered {os.path.basename(filepath)} in {time.time() - t0:.1f}s ({kb} KB)")


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    clear_scene()
    ensure_dirs()

    # 1. Generate crisp reticle & edge-frost textures
    generate_reticle_texture(OUT_RETICLE, size=512)
    generate_frost_texture(OUT_FROST, size=512)

    col_export = bpy.data.collections.new("NoseExport")
    col_env = bpy.data.collections.new("RenderEnv")
    bpy.context.scene.collection.children.link(col_export)
    bpy.context.scene.collection.children.link(col_env)

    # 2. Build all geometry into 3 clean meshes (= 3 draw calls total)
    bm_op = bmesh.new()
    bm_gl = bmesh.new()
    bm_ret = bmesh.new()

    build_nose_hull_and_frames(bm_op, bm_gl)
    build_floor_and_cushion(bm_op)
    build_front_turret_base(bm_op)
    build_mk14_bombsight(bm_op, bm_gl, bm_ret)
    build_selector_panel_and_release(bm_op)

    # Count triangles before freeing bmeshes
    def tri_count(bm):
        return sum(max(1, len(f.verts) - 2) for f in bm.faces)

    n_op = tri_count(bm_op)
    n_gl = tri_count(bm_gl)
    n_ret = tri_count(bm_ret)
    print(f"[nose] Geometry built: opaque={n_op} tris, glass={n_gl} tris, reticle={n_ret} tris, total={n_op + n_gl + n_ret} tris")

    obj_opaque = new_mesh_obj("nose_opaque", bm_op, col_export)
    obj_glass = new_mesh_obj("nose_glass", bm_gl, col_export)
    obj_reticle = new_mesh_obj("nose_reticle", bm_ret, col_export)

    # Assign procedural pre-bake materials to opaque mesh
    pre_mats = make_prebake_materials()
    for m in pre_mats:
        obj_opaque.data.materials.append(m)

    # 3. Smart UV project & bake AO + worn matt-black paint into single 2048^2 atlas
    atlas_img = smart_unwrap_and_bake(obj_opaque)
    frost_img = bpy.data.images.load(OUT_FROST, check_existing=True)
    reticle_img = bpy.data.images.load(OUT_RETICLE, check_existing=True)

    # 4. Replace pre-bake materials with the single baked atlas + export GLB
    mat_baked = make_baked_export_material(atlas_img)
    mat_glb_glass = make_glb_glass_material(frost_img)
    mat_glb_reticle = make_glb_reticle_material(reticle_img)

    obj_opaque.data.materials.clear()
    obj_opaque.data.materials.append(mat_baked)
    obj_glass.data.materials.clear()
    obj_glass.data.materials.append(mat_glb_glass)
    obj_reticle.data.materials.clear()
    obj_reticle.data.materials.append(mat_glb_reticle)

    if not SKIP_EXPORT:
        bpy.ops.object.select_all(action="DESELECT")
        for o in (obj_opaque, obj_glass, obj_reticle):
            o.select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=OUT_GLB,
            export_format="GLB",
            use_selection=True,
            export_yup=True,
            export_apply=True,
            export_texcoords=True,
            export_normals=True,
            export_materials="EXPORT",
            export_image_format="AUTO",
            export_draco_mesh_compression_enable=False,
        )
        glb_kb = os.path.getsize(OUT_GLB) // 1024
        print(f"[nose] Exported {OUT_GLB} ({glb_kb} KB)")

    # 5. Switch glass & reticle to rich Cycles render shaders, build night backdrop, render 2 stills
    obj_glass.data.materials.clear()
    obj_glass.data.materials.append(make_glass_material(frost_img))
    obj_glass.visible_shadow = False  # let fire under-glow pass freely through clear perspex
    obj_reticle.data.materials.clear()
    obj_reticle.data.materials.append(make_reticle_material(reticle_img))
    obj_reticle.visible_shadow = False

    build_night_backdrop_and_lights(col_env)
    setup_cycles(RENDER_SAMPLES)

    cam_main = make_camera("CamNoseMain", NOSE_CAM_THREE, NOSE_CAM_YAW, NOSE_CAM_PITCH, col_env)
    cam_side = make_camera("CamNoseSide", SIDE_CAM_THREE, SIDE_CAM_YAW, SIDE_CAM_PITCH, col_env)

    render_still(cam_main, OUT_MOCK_MAIN)
    render_still(cam_side, OUT_MOCK_SIDE)

    print(f"[nose] Done in {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()

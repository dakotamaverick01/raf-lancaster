"""
Avro Lancaster Mk I/III Cockpit — Headless Blender Builder, Baker & Mock-up Renderer
Brief: NEON-005 (Push 1 = mock-up + assets/models/cockpit.glb)

Run:
    blender --background --python tools/blender/cockpit.py

Coordinate mapping (Scene Three.js -> Blender):
    Scene  (+X starboard, +Y up, -Z forward)
    Blender (+X starboard, +Y forward, +Z up)
    S(x, y, z) -> (x, -z, y)
    glTF export (export_yup=True) maps Blender (X, Y, Z) -> Scene (X, Z, -Y) = (x, y, z).
"""

import os
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
MODELS_DIR = os.path.join(REPO, 'assets', 'models')
REVIEW_DIR = os.path.join(REPO, 'review', 'NEON-005')
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(REVIEW_DIR, exist_ok=True)

GLB_PATH = os.path.join(MODELS_DIR, 'cockpit.glb')
BAKE_IMG_PATH = os.path.join(MODELS_DIR, 'cockpit-bake.jpg')
DIALS_IMG_PATH = os.path.join(MODELS_DIR, 'cockpit-dials.jpg')
MOCK_MAIN_PATH = os.path.join(REVIEW_DIR, 'mock-cockpit.jpg')
MOCK_UP_PATH = os.path.join(REVIEW_DIR, 'mock-cockpit-up.jpg')


def S(x, y, z):
    """Convert Scene (Three.js: +X right, +Y up, -Z forward) to Blender (+X right, +Y forward, +Z up)."""
    return Vector((x, -z, y))


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------------------
# Procedural texture generators (numpy -> bpy.data.images)
# ---------------------------------------------------------------------------

def generate_dial_atlas(size=1024):
    """Generate a 4x2 grid of 8 authentic WWII RAF green UV-lit instrument dials."""
    img_arr = np.zeros((size, size, 4), dtype=np.float32)
    # Deep matt black dial background
    img_arr[:, :, 0] = 0.012
    img_arr[:, :, 1] = 0.016
    img_arr[:, :, 2] = 0.013
    img_arr[:, :, 3] = 1.0

    cw = size // 4
    ch = size // 2
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    nx = (xx - cw * 0.5) / (cw * 0.46)
    ny = (yy - ch * 0.5) / (ch * 0.46)
    r = np.sqrt(nx * nx + ny * ny)
    ang = np.arctan2(ny, nx)  # -pi..pi

    def draw_cell(col, row, dial_type):
        cell = np.zeros((ch, cw, 3), dtype=np.float32)
        cell[:, :] = (0.014, 0.018, 0.015)

        # Subtle inner dial face ring & vignette
        inner = (r < 0.96).astype(np.float32)
        cell *= (0.6 + 0.4 * inner[:, :, None])

        # UV-lit fluorescent green phosphor colour
        uv_green = np.array([0.18, 0.92, 0.34], dtype=np.float32)
        uv_bright = np.array([0.45, 1.00, 0.52], dtype=np.float32)
        uv_dim = np.array([0.08, 0.42, 0.16], dtype=np.float32)
        uv_amber = np.array([0.85, 0.62, 0.16], dtype=np.float32)

        def add_layer(mask, colour, strength=1.0):
            m = np.clip(mask, 0.0, 1.0)[:, :, None] * strength
            cell[:] = np.clip(cell + m * colour[None, None, :], 0.0, 1.0)

        def draw_needle(angle_rad, length=0.78, width=0.032, tail=0.18, col_rgb=uv_bright):
            ca, sa = math.cos(angle_rad), math.sin(angle_rad)
            along = nx * ca + ny * sa
            perp = np.abs(-nx * sa + ny * ca)
            w = width * (1.0 - 0.55 * np.clip(along / max(length, 1e-4), 0.0, 1.0))
            m = ((along > -tail) & (along < length) & (perp < w)).astype(np.float32)
            # Soft AA edge
            m_soft = np.clip(1.0 - (perp - w * 0.7) / 0.015, 0.0, 1.0) * ((along > -tail) & (along < length))
            add_layer(np.maximum(m, m_soft), col_rgb, 1.0)

        # Outer thin calibration circle
        ring = np.exp(-((r - 0.88) / 0.018) ** 2)
        add_layer(ring, uv_dim, 0.75)

        if dial_type == 0:
            # Artificial Horizon (RAF Sperry style)
            # Horizon bar + aircraft silhouette
            hbar = np.exp(-((ny + 0.04 + nx * 0.08) / 0.028) ** 2) * (r < 0.76)
            add_layer(hbar, uv_bright, 0.95)
            # Bank angle ticks at top
            for deg in range(-60, 61, 15):
                a = math.radians(90 + deg)
                da = np.abs(np.arctan2(np.sin(ang - a), np.cos(ang - a)))
                tlen = 0.16 if deg % 30 == 0 else 0.09
                tm = (da < 0.025) & (r > 0.88 - tlen) & (r < 0.90)
                add_layer(tm.astype(np.float32), uv_green, 0.9)
            # Pitch reference gull wing
            wing = ((np.abs(ny) < 0.028) & (np.abs(nx) > 0.12) & (np.abs(nx) < 0.42)) | (r < 0.06)
            add_layer(wing.astype(np.float32), uv_amber, 0.85)

        elif dial_type == 1:
            # Airspeed Indicator (full-circle ticks + long needle)
            for i in range(24):
                a = math.radians(-90 - i * 14.2)
                da = np.abs(np.arctan2(np.sin(ang - a), np.cos(ang - a)))
                major = (i % 3 == 0)
                tlen = 0.17 if major else 0.09
                tw = 0.026 if major else 0.014
                tm = (da < tw) & (r > 0.88 - tlen) & (r < 0.89)
                add_layer(tm.astype(np.float32), uv_green, 0.95 if major else 0.65)
            draw_needle(math.radians(-35), 0.78, 0.036, 0.18)

        elif dial_type == 2:
            # Altimeter (10 major ticks + 2 needles: 1000ft & 10000ft)
            for i in range(50):
                a = math.radians(90 - i * 7.2)
                da = np.abs(np.arctan2(np.sin(ang - a), np.cos(ang - a)))
                major = (i % 5 == 0)
                tlen = 0.18 if major else 0.08
                tw = 0.026 if major else 0.012
                tm = (da < tw) & (r > 0.88 - tlen) & (r < 0.89)
                add_layer(tm.astype(np.float32), uv_green, 0.95 if major else 0.55)
            draw_needle(math.radians(15), 0.78, 0.030, 0.15)
            draw_needle(math.radians(145), 0.50, 0.048, 0.12)

        elif dial_type == 3:
            # Directional Gyro (compass card window + lubber line)
            win = (np.abs(ny) < 0.24) & (np.abs(nx) < 0.72)
            add_layer(win.astype(np.float32), uv_dim, 0.35)
            for k in range(-6, 7):
                tx = k * 0.11
                tbar = (np.abs(nx - tx) < 0.016) & (np.abs(ny) < (0.18 if k % 2 == 0 else 0.10))
                add_layer(tbar.astype(np.float32), uv_green, 0.9)
            lub = (np.abs(nx) < 0.022) & (ny > 0.12) & (ny < 0.36)
            add_layer(lub.astype(np.float32), uv_bright, 1.0)

        elif dial_type == 4:
            # Vertical Speed / Rate of Climb (horizontal zero left)
            for deg in range(-150, 151, 15):
                a = math.radians(180 - deg)
                da = np.abs(np.arctan2(np.sin(ang - a), np.cos(ang - a)))
                major = (deg % 30 == 0)
                tlen = 0.16 if major else 0.09
                tm = (da < (0.025 if major else 0.014)) & (r > 0.88 - tlen) & (r < 0.89)
                add_layer(tm.astype(np.float32), uv_green, 0.9 if major else 0.6)
            draw_needle(math.radians(174), 0.76, 0.032, 0.16)

        elif dial_type == 5:
            # Turn & Bank Indicator (two crossed bars)
            for deg in (-30, -15, 0, 15, 30):
                for base_a in (90, -90):
                    a = math.radians(base_a + deg)
                    da = np.abs(np.arctan2(np.sin(ang - a), np.cos(ang - a)))
                    tm = (da < 0.024) & (r > 0.72) & (r < 0.89)
                    add_layer(tm.astype(np.float32), uv_green, 0.85)
            draw_needle(math.radians(88), 0.74, 0.038, 0.05)
            draw_needle(math.radians(-92), 0.74, 0.038, 0.05)

        elif dial_type == 6:
            # Merlin Engine RPM / Boost Gauge (270-deg arc + needle)
            for i in range(19):
                a = math.radians(-225 + i * 15)
                da = np.abs(np.arctan2(np.sin(ang - a), np.cos(ang - a)))
                major = (i % 3 == 0)
                tlen = 0.17 if major else 0.09
                tm = (da < (0.028 if major else 0.015)) & (r > 0.88 - tlen) & (r < 0.89)
                col_t = uv_amber if i >= 16 else uv_green
                add_layer(tm.astype(np.float32), col_t, 0.95 if major else 0.65)
            draw_needle(math.radians(38), 0.76, 0.034, 0.16)

        else:
            # Fuel / Oil Temp / Engineer gauge (twin-arc + needle)
            for i in range(13):
                a = math.radians(150 - i * 20)
                da = np.abs(np.arctan2(np.sin(ang - a), np.cos(ang - a)))
                major = (i % 2 == 0)
                tlen = 0.16 if major else 0.09
                tm = (da < (0.028 if major else 0.015)) & (r > 0.88 - tlen) & (r < 0.89)
                add_layer(tm.astype(np.float32), uv_green, 0.9 if major else 0.6)
            draw_needle(math.radians(52), 0.72, 0.034, 0.14)

        # Center hub cap
        hub = (r < 0.085).astype(np.float32)
        cell[:] = cell * (1.0 - hub[:, :, None] * 0.85) + hub[:, :, None] * np.array([0.04, 0.05, 0.04])

        y0 = row * ch
        x0 = col * cw
        img_arr[y0:y0 + ch, x0:x0 + cw, :3] = cell

    for idx in range(8):
        draw_cell(idx % 4, idx // 4, idx)

    img = bpy.data.images.new('CockpitDialsTex', width=size, height=size, alpha=False)
    img.pixels.foreach_set(img_arr.ravel())
    img.pack()
    img.filepath_raw = DIALS_IMG_PATH
    img.file_format = 'JPEG'
    img.save()
    return img


def generate_edge_frost_texture(size=512):
    """512x512 edge-only frost mask: clear center (~0.0), crystalline rime frost ONLY at pane edges/corners."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / (size - 1)
    du = np.minimum(xx, 1.0 - xx)
    dv = np.minimum(yy, 1.0 - yy)
    edge_dist = np.minimum(du, dv)
    corner_dist = np.sqrt(du * du + dv * dv)

    def vnoise(px, py):
        ix = np.floor(px)
        iy = np.floor(py)
        fx = px - ix
        fy = py - iy
        ux = fx * fx * (3.0 - 2.0 * fx)
        uy = fy * fy * (3.0 - 2.0 * fy)
        def h(a, b):
            s = np.sin(a * 127.1 + b * 311.7) * 43758.5453
            return s - np.floor(s)
        a = h(ix, iy)
        b = h(ix + 1, iy)
        c = h(ix, iy + 1)
        d = h(ix + 1, iy + 1)
        return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy

    n1 = vnoise(xx * 14, yy * 14) * 0.55 + vnoise(xx * 29, yy * 29) * 0.30 + vnoise(xx * 61, yy * 61) * 0.15
    n2 = vnoise(xx * 38 + 5.3, yy * 38 + 1.7) * 0.6 + vnoise(xx * 82 + 2.1, yy * 82 + 8.4) * 0.4
    crystal = np.power(np.clip(n2, 0.0, 1.0), 1.6)

    # Edge-only frost band (5-15% inward from frame edges, slightly deeper in corners)
    edge_band = 1.0 - np.clip((edge_dist - 0.010) / (0.075 + n1 * 0.075), 0.0, 1.0)
    corner_band = 1.0 - np.clip((corner_dist - 0.025) / (0.14 + n1 * 0.10), 0.0, 1.0)
    frost = np.maximum(edge_band * edge_band, corner_band * corner_band * 0.92)
    # Center stays crystal clear (0.0); edges reach ~0.85
    val = np.clip(frost * (0.55 + 0.45 * crystal), 0.0, 1.0)

    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[:, :, 0] = val
    rgba[:, :, 1] = val
    rgba[:, :, 2] = val

    img = bpy.data.images.new('CanopyEdgeFrost', width=size, height=size, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.colorspace_settings.name = 'Non-Color'
    return img


# ---------------------------------------------------------------------------
# BMesh geometry helpers (all accept Scene coords via S())
# ---------------------------------------------------------------------------

def bm_add_box(bm, center_s, size_s, rot_euler=(0.0, 0.0, 0.0), bevel=0.0):
    """Add a box at Scene center_s=(x,y,z) with Scene dimensions size_s=(wx,hy,dz)."""
    # In Blender: X=wx, Y=dz, Z=hy
    mat = Matrix.Translation(S(*center_s)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    scale_m = Matrix.Diagonal((size_s[0], size_s[2], size_s[1], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat @ scale_m)
    if bevel > 0.0:
        verts = ret['verts']
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect='EDGES', clamp_overlap=True)
    return ret['verts']


def bm_add_cyl(bm, p0_s, p1_s, r0, r1=None, segs=16, cap=True):
    """Add a cylinder / tapered tube between two Scene points p0_s and p1_s."""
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
    return ret['verts']


def bm_add_bar(bm, p0_s, p1_s, w=0.044, d=0.048, up_hint_s=(0, 1, 0), bevel=0.005):
    """Add a structural rectangular canopy frame bar from p0_s to p1_s."""
    a = S(*p0_s)
    b = S(*p1_s)
    vec = b - a
    length = vec.length
    if length < 1e-5:
        return
    z_axis = vec.normalized()
    hint = S(*up_hint_s).normalized()
    if abs(z_axis.dot(hint)) > 0.96:
        hint = Vector((1, 0, 0))
    x_axis = hint.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    rot = Matrix((x_axis, y_axis, z_axis)).transposed().to_4x4()
    mid = (a + b) * 0.5
    mat = Matrix.Translation(mid) @ rot @ Matrix.Diagonal((w, d, length + 0.025, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    if bevel > 0.0:
        edges = list({e for v in ret['verts'] for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect='EDGES', clamp_overlap=True)


def bm_add_swept_arch(bm, pts_s, w=0.042, d=0.046):
    """Sweep a bevelled rectangular profile along a sequence of Scene points (smooth curved canopy hoop)."""
    pts = [S(*p) for p in pts_s]
    n = len(pts)
    if n < 2:
        return
    hw, hd = w * 0.5, d * 0.5
    # 8-point chamfered rectangle profile
    c = min(w, d) * 0.16
    prof = [
        (-hw + c, -hd), (hw - c, -hd),
        (hw, -hd + c), (hw, hd - c),
        (hw - c, hd), (-hw + c, hd),
        (-hw, hd - c), (-hw, -hd + c),
    ]
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        # Local inward normal toward cockpit center (0, p.y, 1.04)
        to_center = Vector((0.0, p.y, 1.04)) - p
        if to_center.length < 1e-4:
            to_center = Vector((0, 0, -1))
        inward = (to_center - tang * to_center.dot(tang))
        if inward.length < 1e-4:
            inward = Vector((0, 1, 0)).cross(tang)
        inward.normalize()
        side = tang.cross(inward).normalized()
        ring = []
        for u, v in prof:
            pos = p + side * u + inward * v
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    m = len(prof)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(m):
            jn = (j + 1) % m
            try:
                bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            except ValueError:
                pass
    # End caps
    try:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    except ValueError:
        pass


def bm_add_ring(bm, center_s, normal_s, r_outer, r_inner, depth, segs=20):
    """Add a 3D bevelled instrument bezel ring facing normal_s."""
    c = S(*center_s)
    n = S(*normal_s).normalized()
    q = Vector((0, 0, 1)).rotation_difference(n)
    mat = Matrix.Translation(c) @ q.to_matrix().to_4x4()
    r_front = []
    r_back = []
    r_in_f = []
    r_in_b = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        r_back.append(bm.verts.new(mat @ Vector((ca * r_outer, sa * r_outer, 0.0))))
        r_front.append(bm.verts.new(mat @ Vector((ca * (r_outer - 0.003), sa * (r_outer - 0.003), depth))))
        r_in_f.append(bm.verts.new(mat @ Vector((ca * r_inner, sa * r_inner, depth))))
        r_in_b.append(bm.verts.new(mat @ Vector((ca * r_inner, sa * r_inner, 0.0))))
    for i in range(segs):
        j = (i + 1) % segs
        for quad in (
            (r_back[i], r_back[j], r_front[j], r_front[i]),
            (r_front[i], r_front[j], r_in_f[j], r_in_f[i]),
            (r_in_f[i], r_in_f[j], r_in_b[j], r_in_b[i]),
        ):
            try:
                bm.faces.new(quad)
            except ValueError:
                pass


def bm_add_dial_disc(bm_dials, uv_layer, center_s, normal_s, radius, cell_idx, segs=18):
    """Add a UV-mapped circular dial face into bm_dials pointing along normal_s."""
    c = S(*center_s)
    n = S(*normal_s).normalized()
    # Construct tangent basis so dial 'up' is world +Z (Scene +Y)
    up = Vector((0, 0, 1))
    if abs(n.dot(up)) > 0.95:
        up = Vector((0, 1, 0))
    right = up.cross(n).normalized()
    up_ortho = n.cross(right).normalized()

    col = cell_idx % 4
    row = cell_idx // 4
    u0, u1 = col * 0.25 + 0.008, (col + 1) * 0.25 - 0.008
    v0, v1 = row * 0.50 + 0.008, (row + 1) * 0.50 - 0.008
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    ru, rv = 0.5 * (u1 - u0), 0.5 * (v1 - v0)

    v_center = bm_dials.verts.new(c)
    ring = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        p = c + right * (ca * radius) + up_ortho * (sa * radius)
        ring.append((bm_dials.verts.new(p), uc + ca * ru, vc + sa * rv))

    for i in range(segs):
        j = (i + 1) % segs
        v1_v, u1_c, v1_c = ring[i]
        v2_v, u2_c, v2_c = ring[j]
        f = bm_dials.faces.new((v_center, v1_v, v2_v))
        f.loops[0][uv_layer].uv = (uc, vc)
        f.loops[1][uv_layer].uv = (u1_c, v1_c)
        f.loops[2][uv_layer].uv = (u2_c, v2_c)


def bm_add_glass_grid(bm_glass, uv_layer, grid_pts_s):
    """Add a curved/flat glass pane from a 2D array of Scene points with full [0,1]x[0,1] UVs."""
    rows = len(grid_pts_s)
    cols = len(grid_pts_s[0])
    verts = [[bm_glass.verts.new(S(*grid_pts_s[r][c])) for c in range(cols)] for r in range(rows)]
    for r in range(rows - 1):
        v0 = r / (rows - 1)
        v1 = (r + 1) / (rows - 1)
        for c in range(cols - 1):
            u0 = c / (cols - 1)
            u1 = (c + 1) / (cols - 1)
            f = bm_glass.faces.new((verts[r][c], verts[r][c + 1], verts[r + 1][c + 1], verts[r + 1][c]))
            f.smooth = True
            f.loops[0][uv_layer].uv = (u0, v0)
            f.loops[1][uv_layer].uv = (u1, v0)
            f.loops[2][uv_layer].uv = (u1, v1)
            f.loops[3][uv_layer].uv = (u0, v1)


# ---------------------------------------------------------------------------
# Canopy profile math (smooth real-Lancaster curved greenhouse arch)
# ---------------------------------------------------------------------------

def canopy_arch_point(u, z):
    """
    Smooth curved Lancaster canopy cross-section in Scene coords.
    u in [-1, +1]:
      u = -1.0 -> port sill  (-0.96, 1.04)
      u = -0.60 -> port cant (-0.76, 1.66)
      u =  0.00 -> crown     ( 0.00, 1.94)
      u = +0.60 -> stbd cant (+0.76, 1.66)
      u = +1.0 -> stbd sill  (+0.96, 1.04)
    """
    # Slight forward taper ahead of z = -2.42
    t_fwd = max(0.0, (-2.42 - z) / 0.85)
    au = abs(u)
    sgn = -1.0 if u < 0 else 1.0

    # Smooth side window tumblehome (au in 0.60..1.0) transitioning into rounded roof crown (au in 0..0.60)
    if au <= 0.60:
        s = au / 0.60  # 0 at crown, 1 at cant rail
        x = sgn * (0.76 * math.sin(s * math.pi * 0.5))
        # Smoothly domed roof: 1.94 at center -> 1.66 at cant rail
        y = 1.66 + 0.28 * math.cos(s * math.pi * 0.5) ** 0.85
    else:
        s = (au - 0.60) / 0.40  # 0 at cant rail, 1 at sill
        x = sgn * (0.76 + 0.20 * s)
        y = 1.66 - 0.62 * s

    # Gentle forward drop of crown toward windscreen header
    y -= t_fwd * 0.06 * (1.0 - au * au)
    x *= (1.0 - t_fwd * 0.025)
    return (x, y, z)


# ---------------------------------------------------------------------------
# Main cockpit builder
# ---------------------------------------------------------------------------

def build_cockpit():
    bm = bmesh.new()
    bm_dials = bmesh.new()
    dial_uv = bm_dials.loops.layers.uv.new('UVMap')
    bm_glass = bmesh.new()
    glass_uv = bm_glass.loops.layers.uv.new('UVMap')

    # 1. LOWER COCKPIT HULL, WALLS, SILLS, FLOOR & INTERNAL RIBS (x=-0.98..0.98, z=-3.60..-1.25)
    z_steps = [-3.60, -3.26, -2.85, -2.42, -1.98, -1.58, -1.25]
    theta_steps = 20  # -pi/2 (port sill) through 0 (bottom) to +pi/2 (stbd sill)
    hull_verts = []
    for z in z_steps:
        row = []
        for i in range(theta_steps + 1):
            ang = -math.pi * 0.5 + math.pi * (i / theta_steps)
            x = 0.98 * math.sin(ang)
            y = 1.04 - 1.04 * math.cos(ang)
            # Clamp below floor slightly so walls meet floor cleanly
            y = max(y, -0.06)
            row.append(bm.verts.new(S(x, y, z)))
        hull_verts.append(row)
    for r in range(len(hull_verts) - 1):
        for c in range(theta_steps):
            # Normals pointing INWARD toward cockpit center
            f = bm.faces.new((
                hull_verts[r][c], hull_verts[r + 1][c],
                hull_verts[r + 1][c + 1], hull_verts[r][c + 1]
            ))
            f.smooth = True

    # Internal circumferential fuselage ribs below sill (rich AO shadow pockets)
    for z_rib in (-3.26, -2.82, -2.42, -1.98, -1.58, -1.27):
        rib_pts = []
        for i in range(15):
            ang = -math.pi * 0.49 + math.pi * 0.98 * (i / 14)
            x = 0.955 * math.sin(ang)
            y = max(0.02, 1.04 - 1.015 * math.cos(ang))
            rib_pts.append((x, y, z_rib))
        bm_add_swept_arch(bm, rib_pts, w=0.036, d=0.042)

    # Longitudinal sidewall stringers (3 per side below sill)
    for side in (-1.0, 1.0):
        for ang_deg in (38, 58, 76):
            ang = math.radians(ang_deg) * side
            x = 0.945 * math.sin(ang)
            y = 1.04 - 1.00 * math.cos(ang)
            bm_add_bar(bm, (x, y, -3.55), (x, y, -1.26), w=0.024, d=0.026, bevel=0.003)

    # Window sill ledges (port & starboard at y = 1.04)
    for side in (-1.0, 1.0):
        bm_add_box(bm, (side * 0.91, 1.03, -2.26), (0.12, 0.048, 2.06), bevel=0.006)

    # Cockpit floor deck (y = 0.0) with raised anti-slip deck battens
    bm_add_box(bm, (0.0, -0.03, -2.42), (1.76, 0.06, 2.38), bevel=0.005)
    for bx in (-0.68, -0.44, -0.20, 0.04, 0.28, 0.52, 0.72):
        bm_add_box(bm, (bx, 0.008, -2.40), (0.04, 0.014, 2.18), bevel=0.002)

    # Forward bulkhead below instrument panel (leaves starboard passage down to bomb aimer nose)
    bm_add_box(bm, (-0.42, 0.42, -3.56), (1.02, 0.84, 0.06), bevel=0.005)
    bm_add_box(bm, (0.68, 0.82, -3.56), (0.58, 0.52, 0.06), bevel=0.005)

    # Aft cockpit curtain frame & partial blackout frame at z = -1.25 (blends cleanly with aft hull)
    bm_add_box(bm, (-0.52, 0.98, -1.26), (0.86, 1.62, 0.05), bevel=0.005)
    bm_add_box(bm, (0.78, 0.96, -1.26), (0.34, 1.54, 0.05), bevel=0.005)

    # 2. CURVED GREENHOUSE CANOPY FRAME & GLAZING
    # Key flat-panel windscreen vertices (real Lancaster shape)
    WS_L = (-0.96, 1.04, -3.26)
    WB_L = (-0.44, 1.24, -3.62)
    WB_C = ( 0.00, 1.25, -3.64)
    WB_R = ( 0.44, 1.24, -3.62)
    WS_R = ( 0.96, 1.04, -3.26)

    WC_L = canopy_arch_point(-0.60, -2.98)
    WH_L = (-0.42, 1.80, -3.12)
    WH_C = ( 0.00, 1.85, -3.14)
    WH_R = ( 0.42, 1.80, -3.12)
    WC_R = canopy_arch_point( 0.60, -2.98)

    # Windscreen sill frame bars
    bm_add_bar(bm, WS_L, WB_L, 0.052, 0.058, bevel=0.006)
    bm_add_bar(bm, WB_L, WB_C, 0.052, 0.058, bevel=0.006)
    bm_add_bar(bm, WB_C, WB_R, 0.052, 0.058, bevel=0.006)
    bm_add_bar(bm, WB_R, WS_R, 0.052, 0.058, bevel=0.006)

    # Windscreen A-pillars + center-right pillar (slim center-right bar like cockpit.jpg)
    bm_add_bar(bm, WS_L, WC_L, 0.048, 0.054, bevel=0.006)
    bm_add_bar(bm, WB_L, WH_L, 0.046, 0.054, bevel=0.006)
    bm_add_bar(bm, (0.14, 1.25, -3.63), (0.12, 1.84, -3.13), 0.036, 0.044, bevel=0.005)
    bm_add_bar(bm, WB_R, WH_R, 0.046, 0.054, bevel=0.006)
    bm_add_bar(bm, WS_R, WC_R, 0.048, 0.054, bevel=0.006)

    # Windscreen curved header bar
    header_pts = [WC_L, WH_L, WH_C, WH_R, WC_R]
    bm_add_swept_arch(bm, header_pts, w=0.048, d=0.054)

    # Pilot windscreen wiper blade (authentic Lancaster detail)
    bm_add_cyl(bm, (-0.18, 1.26, -3.60), (-0.34, 1.48, -3.42), 0.006, 0.005, segs=8)

    # Curved transverse roof hoops at z = -2.42, -1.84, -1.25 (smooth 24-segment arch)
    hoop_zs = (-2.42, -1.84, -1.25)
    for zh in hoop_zs:
        pts = [canopy_arch_point(-1.0 + 2.0 * (i / 24), zh) for i in range(25)]
        bm_add_swept_arch(bm, pts, w=0.044, d=0.050)

    # Longitudinal curved cant rails (u = +-0.60) and upper roof rails (u = +-0.26)
    for u_rail, w_r in ((-0.60, 0.046), (-0.26, 0.038), (0.26, 0.038), (0.60, 0.046)):
        z_list = [-2.98, -2.42, -1.84, -1.25]
        pts = [canopy_arch_point(u_rail, zr) for zr in z_list]
        if abs(u_rail) < 0.40:
            pts[0] = (WH_L if u_rail < 0 else WH_R)
        bm_add_swept_arch(bm, pts, w=w_r, d=w_r + 0.006)

    # Overhead center roof spine, switch box & escape hatch latch (matches cockpit.jpg top-center!)
    spine_pts = [WH_C, canopy_arch_point(0.0, -2.42), canopy_arch_point(0.0, -1.84), canopy_arch_point(0.0, -1.25)]
    bm_add_swept_arch(bm, spine_pts, w=0.054, d=0.046)
    # Overhead electrical/dimmer switch housing near forward roof header
    bm_add_box(bm, (0.0, 1.86, -2.74), (0.18, 0.072, 0.24), rot_euler=(-0.10, 0, 0), bevel=0.008)
    for sx in (-0.05, 0.0, 0.05):
        bm_add_cyl(bm, (sx, 1.82, -2.74), (sx, 1.79, -2.74), 0.012, 0.010, segs=10)
    # Small indicator box mounted on windscreen center-right pillar (visible in cockpit.jpg)
    bm_add_box(bm, (0.12, 1.66, -3.19), (0.082, 0.092, 0.072), bevel=0.006)

    # --- GLAZING PANELS (watertight, [0,1]x[0,1] UVs per pane for edge frost) ---
    def add_flat_pane(p00, p10, p11, p01, su=4, sv=4):
        grid = []
        for j in range(sv + 1):
            v = j / sv
            row = []
            for i in range(su + 1):
                u = i / su
                pt = tuple(
                    (1 - u) * (1 - v) * p00[k] + u * (1 - v) * p10[k] +
                    u * v * p11[k] + (1 - u) * v * p01[k]
                    for k in range(3)
                )
                row.append(pt)
            grid.append(row)
        bm_add_glass_grid(bm_glass, glass_uv, grid)

    # Windscreen panes: port quarter, pilot center-left, stbd center-right, stbd quarter
    WB_M = (0.14, 1.25, -3.63)
    WH_M = (0.12, 1.84, -3.13)
    add_flat_pane(WS_L, WB_L, WH_L, WC_L, 4, 4)
    add_flat_pane(WB_L, WB_M, WH_M, WH_L, 5, 4)
    add_flat_pane(WB_M, WB_R, WH_R, WH_M, 4, 4)
    add_flat_pane(WB_R, WS_R, WC_R, WH_R, 4, 4)

    # Curved roof glazing bays (smoothly curved along canopy_arch_point!)
    roof_u_bands = [(-0.60, -0.26), (-0.26, 0.0), (0.0, 0.26), (0.26, 0.60)]
    roof_z_bays = [(-2.98, -2.42), (-2.42, -1.84), (-1.84, -1.25)]
    for z0, z1 in roof_z_bays:
        for u0, u1 in roof_u_bands:
            grid = []
            for j in range(5):
                vz = z0 + (z1 - z0) * (j / 4)
                row = []
                for i in range(5):
                    vu = u0 + (u1 - u0) * (i / 4)
                    pt = canopy_arch_point(vu, vz)
                    if j == 0 and z0 == -2.98:
                        t_h = abs(vu) / 0.60
                        z_h = -3.14 + 0.16 * (t_h ** 1.4)
                        pt = (pt[0], pt[1], z_h)
                    row.append(pt)
                grid.append(row)
            bm_add_glass_grid(bm_glass, glass_uv, grid)

    # Side windows (port & starboard, 3 bays: forward with framed shallow perspex blister, mid, aft)
    side_z_bays = [(-3.26, -2.42), (-2.42, -1.84), (-1.84, -1.25)]
    for side in (-1.0, 1.0):
        for bay_idx, (z0, z1) in enumerate(side_z_bays):
            if bay_idx == 0:
                # Forward side window: solid shallow oval perspex bulge framed with connecting mullions
                # so the blister reads as an integral part of the side window, not a floating ring.
                su, sv = 10, 8
                grid = []
                for j in range(sv + 1):
                    fv = j / sv
                    u_val = side * (1.0 - 0.40 * fv)
                    row = []
                    for i in range(su + 1):
                        fu = i / su
                        z_front = z0 + 0.28 * fv
                        zv = z_front + (z1 - z_front) * fu
                        x, y, z = canopy_arch_point(u_val, zv)
                        # Smooth shallow perspex bulge across the forward side pane (~0.085 m max outward)
                        du = (fu - 0.50) / 0.46
                        dv = (fv - 0.48) / 0.44
                        d2 = du * du + dv * dv
                        if d2 < 1.0:
                            bulge = 0.085 * (math.cos(d2 * math.pi * 0.5) ** 1.15)
                            x += side * bulge
                        row.append((x, y, z))
                    grid.append(row)
                bm_add_glass_grid(bm_glass, glass_uv, grid)

                # Connecting vertical & horizontal blister mount bars tying the blister rim to the main frame
                p_top = canopy_arch_point(side * 0.60, -2.72)
                p_bot = canopy_arch_point(side * 1.00, -2.84)
                p_rim_t = canopy_arch_point(side * 0.68, -2.74)
                p_rim_b = canopy_arch_point(side * 0.92, -2.81)
                bm_add_bar(bm, p_top, p_rim_t, 0.022, 0.024, bevel=0.003)
                bm_add_bar(bm, p_bot, p_rim_b, 0.022, 0.024, bevel=0.003)

                # Slim riveted oval blister frame flange seated flush on the outer side window
                blister_pts = []
                for k in range(33):
                    a = 2.0 * math.pi * k / 32
                    fu = 0.50 + 0.42 * math.cos(a)
                    fv = 0.48 + 0.36 * math.sin(a)
                    u_val = side * (1.0 - 0.40 * fv)
                    z_front = -3.26 + 0.28 * fv
                    zv = z_front + (-2.42 - z_front) * fu
                    blister_pts.append(canopy_arch_point(u_val, zv))
                bm_add_swept_arch(bm, blister_pts, w=0.016, d=0.018)
            else:
                grid = []
                for j in range(5):
                    fv = j / 4
                    u_val = side * (1.0 - 0.40 * fv)
                    row = []
                    for i in range(5):
                        fu = i / 4
                        zv = z0 + (z1 - z0) * fu
                        row.append(canopy_arch_point(u_val, zv))
                    grid.append(row)
                bm_add_glass_grid(bm_glass, glass_uv, grid)

    # 3. MAIN INSTRUMENT PANEL, GLARE SHIELD, COMPASS & ~32 DIALS
    # Curved arched glare shield coaming (high enough to clear all 32 dials cleanly)
    coam_pts = []
    for i in range(19):
        t = -1.0 + 2.0 * (i / 18)
        x = t * 0.90
        y = 1.275 - 0.10 * (t * t)
        z = -3.37 + 0.11 * (t * t)
        coam_pts.append((x, y, z))
    bm_add_swept_arch(bm, coam_pts, w=0.068, d=0.26)

    # Main instrument panel body (vertical matt-black face at z = -3.35 so every dial sits proud & crisp)
    bm_add_box(bm, (0.0, 0.96, -3.45), (1.58, 0.52, 0.20), bevel=0.008)
    # Lower switch sub-panel
    bm_add_box(bm, (-0.08, 0.65, -3.39), (1.28, 0.13, 0.14), rot_euler=(-0.18, 0, 0), bevel=0.005)
    # Raised anti-vibration Blind Flying Panel plate (port side, 6 primary flight instruments)
    bm_add_box(bm, (-0.44, 1.01, -3.344), (0.38, 0.25, 0.016), bevel=0.004)

    # P8 Magnetic Compass / Repeater box mounted on top of glare shield (iconic cockpit.jpg feature!)
    bm_add_box(bm, (0.08, 1.33, -3.34), (0.115, 0.115, 0.11), bevel=0.008)
    bm_add_ring(bm, (0.08, 1.33, -3.285), (0.0, 0.0, 1.0), 0.044, 0.036, 0.014, segs=18)
    bm_add_dial_disc(bm_dials, dial_uv, (0.08, 1.33, -3.280), (0.0, 0.0, 1.0), 0.035, 3, segs=16)

    # Helper to place an instrument (3D bevelled bezel + recessed glowing dial face)
    def add_instrument(x, y, z, normal_s, radius, cell_idx):
        bm_add_ring(bm, (x, y, z), normal_s, radius + 0.008, radius - 0.002, 0.014, segs=18)
        n_v = Vector(normal_s).normalized()
        fx, fy, fz = x + n_v.x * 0.005, y + n_v.y * 0.005, z + n_v.z * 0.005
        bm_add_dial_disc(bm_dials, dial_uv, (fx, fy, fz), normal_s, radius - 0.002, cell_idx, segs=16)

    panel_n = (0.0, 0.0, 1.0)  # cleanly facing aft (+Z)

    # Blind Flying Panel — 6 iconic RAF instruments (2 rows x 3 cols)
    bfp = [
        (-0.56, 1.07, 1), (-0.44, 1.07, 0), (-0.32, 1.07, 4),
        (-0.56, 0.95, 2), (-0.44, 0.95, 3), (-0.32, 0.95, 5),
    ]
    for dx, dy, cell in bfp:
        add_instrument(dx, dy, -3.336, panel_n, 0.044, cell)

    # Port outer gauges (2)
    add_instrument(-0.70, 1.04, -3.348, panel_n, 0.034, 7)
    add_instrument(-0.70, 0.92, -3.348, panel_n, 0.034, 6)

    # Center 4-Merlin Engine Cluster (4 columns x 3 rows = 12 gauges)
    for row_i, (dy, cell_base) in enumerate([(1.10, 6), (0.99, 6), (0.88, 7)]):
        for col_i in range(4):
            dx = -0.16 + col_i * 0.105
            add_instrument(dx, dy, -3.348, panel_n, 0.036, cell_base)

    # Starboard main panel gauges (4)
    for dx, dy, cell in [(0.34, 1.07, 7), (0.46, 1.06, 2), (0.34, 0.93, 6), (0.46, 0.93, 7)]:
        add_instrument(dx, dy, -3.348, panel_n, 0.038, cell)

    # Lower panel toggle switches (small metallic bats)
    for i in range(12):
        sx = -0.58 + i * 0.095
        bm_add_cyl(bm, (sx, 0.65, -3.32), (sx, 0.66, -3.292), 0.006, 0.004, segs=6)

    # 4. FLIGHT ENGINEER'S PANEL (Starboard wall, x ≈ +0.86, z = -3.05..-2.05)
    bm_add_box(bm, (0.86, 0.92, -2.55), (0.14, 0.50, 0.98), rot_euler=(0, 0.14, 0), bevel=0.008)
    eng_n = (-0.99, 0.14, 0.0)  # facing port (-X) and slightly up
    # 8 Flight Engineer dials (2 rows x 4 cols)
    for r_i, dy in enumerate((1.05, 0.92)):
        for c_i in range(4):
            dz = -2.92 + c_i * 0.22
            dx = 0.782 - (dy - 0.95) * 0.14
            add_instrument(dx, dy, dz, eng_n, 0.036, 7 if (r_i + c_i) % 2 == 0 else 6)
    # Fuel cross-feed cock handles & switches below engineer dials
    for c_i in range(5):
        dz = -2.90 + c_i * 0.17
        bm_add_box(bm, (0.78, 0.78, dz), (0.04, 0.025, 0.06), bevel=0.003)

    # 5. CONTROL COLUMN, SPECTACLE YOKE & RUDDER PEDALS (Port side, x = -0.44)
    # Column shaft + dust boot
    bm_add_cyl(bm, (-0.44, 0.00, -3.08), (-0.44, 0.16, -3.06), 0.065, 0.040, segs=12)
    bm_add_cyl(bm, (-0.44, 0.14, -3.06), (-0.44, 0.84, -2.95), 0.028, 0.024, segs=12)
    # Central yoke boss
    bm_add_cyl(bm, (-0.44, 0.84, -2.99), (-0.44, 0.84, -2.90), 0.044, 0.040, segs=14)
    # Spectacle / open-top Lancaster control wheel
    yoke_pts = []
    for i in range(19):
        a = math.radians(-215 + 250 * (i / 18))
        yx = -0.44 + 0.175 * math.cos(a)
        yy = 0.88 + 0.155 * math.sin(a)
        yz = -2.92 + 0.015 * abs(math.cos(a))
        yoke_pts.append((yx, yy, yz))
    bm_add_swept_arch(bm, yoke_pts, w=0.028, d=0.028)
    # Twin horizontal spokes from central boss to grips
    bm_add_cyl(bm, (-0.44, 0.84, -2.93), (-0.60, 0.86, -2.91), 0.014, 0.014, segs=10)
    bm_add_cyl(bm, (-0.44, 0.84, -2.93), (-0.28, 0.86, -2.91), 0.014, 0.014, segs=10)
    # Rudder pedals
    for px in (-0.58, -0.30):
        bm_add_cyl(bm, (px, 0.02, -3.32), (px, 0.24, -3.24), 0.014, 0.014, segs=8)
        bm_add_box(bm, (px, 0.20, -3.22), (0.09, 0.14, 0.025), rot_euler=(-0.30, 0, 0), bevel=0.004)

    # 6. 4-ENGINE THROTTLE QUADRANT & CENTRAL PEDESTAL (x = -0.02, z = -2.84)
    bm_add_box(bm, (-0.02, 0.34, -2.86), (0.24, 0.68, 0.34), bevel=0.010)
    quad_pts = []
    for i in range(9):
        a = math.radians(150 - i * 15)
        quad_pts.append((-0.02, 0.66 + 0.10 * math.sin(a), -2.86 - 0.13 * math.cos(a)))
    bm_add_swept_arch(bm, quad_pts, w=0.22, d=0.036)
    for i in range(4):
        lx = -0.095 + i * 0.038
        ang = math.radians(68 + (i % 2) * 5)
        top = (lx, 0.68 + 0.19 * math.sin(ang), -2.84 - 0.19 * math.cos(ang))
        bm_add_cyl(bm, (lx, 0.66, -2.84), top, 0.006, 0.005, segs=8)
        bm_add_cyl(bm, (top[0] - 0.014, top[1], top[2]), (top[0] + 0.014, top[1], top[2]), 0.014, 0.014, segs=10)
    for i in range(4):
        lx = -0.085 + i * 0.038
        ang = math.radians(110 - (i % 2) * 4)
        top = (lx, 0.67 + 0.14 * math.sin(ang), -2.80 - 0.14 * math.cos(ang))
        bm_add_cyl(bm, (lx, 0.65, -2.80), top, 0.005, 0.004, segs=8)
        bm_add_cyl(bm, (top[0] - 0.010, top[1], top[2]), (top[0] + 0.010, top[1], top[2]), 0.011, 0.011, segs=8)
    bm_add_cyl(bm, (-0.155, 0.56, -2.86), (-0.185, 0.56, -2.86), 0.095, 0.095, segs=18)

    # 7. PILOT'S SEAT WITH ARMOUR PLATE (Port side, x = -0.44, z = -2.56)
    for sx in (-0.64, -0.24):
        bm_add_cyl(bm, (sx, 0.00, -2.74), (sx, 0.28, -2.74), 0.016, 0.016, segs=8)
        bm_add_cyl(bm, (sx, 0.00, -2.38), (sx, 0.28, -2.38), 0.016, 0.016, segs=8)
    bm_add_box(bm, (-0.44, 0.28, -2.58), (0.48, 0.09, 0.46), bevel=0.014)
    bm_add_box(bm, (-0.44, 0.68, -2.36), (0.46, 0.68, 0.09), rot_euler=(-0.12, 0, 0), bevel=0.016)
    for sx in (-0.69, -0.19):
        bm_add_box(bm, (sx, 0.48, -2.54), (0.06, 0.06, 0.42), bevel=0.008)
    bm_add_box(bm, (-0.44, 0.72, -2.29), (0.50, 0.80, 0.028), rot_euler=(-0.12, 0, 0), bevel=0.005)
    bm_add_box(bm, (-0.44, 1.18, -2.23), (0.34, 0.24, 0.028), rot_euler=(-0.12, 0, 0), bevel=0.005)

    # 8. FLIGHT ENGINEER'S FOLD-DOWN SEAT (Starboard, x = +0.46, z = -2.35)
    bm_add_cyl(bm, (0.32, 0.00, -2.36), (0.32, 0.26, -2.36), 0.015, 0.015, segs=8)
    bm_add_cyl(bm, (0.60, 0.00, -2.36), (0.60, 0.26, -2.36), 0.015, 0.015, segs=8)
    bm_add_box(bm, (0.46, 0.26, -2.38), (0.44, 0.08, 0.42), rot_euler=(0, 0, 0.14), bevel=0.012)
    bm_add_box(bm, (0.48, 0.62, -2.16), (0.42, 0.62, 0.08), rot_euler=(-0.10, 0, 0.14), bevel=0.014)

    # 9. PORT SIDEWALL BOXES (Oxygen regulator, intercom box, map pocket)
    bm_add_box(bm, (-0.86, 0.84, -2.76), (0.12, 0.22, 0.34), bevel=0.006)
    bm_add_box(bm, (-0.86, 0.88, -2.28), (0.10, 0.18, 0.26), bevel=0.006)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    def make_obj(name, bmesh_data):
        mesh = bpy.data.meshes.new(name)
        bmesh_data.to_mesh(mesh)
        bmesh_data.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj

    obj_interior = make_obj('CockpitInterior', bm)
    obj_dials = make_obj('CockpitDials', bm_dials)
    obj_glass = make_obj('CockpitGlass', bm_glass)

    mesh_int = obj_interior.data
    mesh_int.use_auto_smooth = True if hasattr(mesh_int, 'use_auto_smooth') else False
    if hasattr(mesh_int, 'auto_smooth_angle'):
        mesh_int.auto_smooth_angle = math.radians(38)

    tri_int = sum(len(p.vertices) - 2 for p in obj_interior.data.polygons)
    tri_dials = sum(len(p.vertices) - 2 for p in obj_dials.data.polygons)
    tri_glass = sum(len(p.vertices) - 2 for p in obj_glass.data.polygons)
    print(f'[cockpit] Built meshes: Interior={tri_int} tris, Dials={tri_dials} tris, Glass={tri_glass} tris (Total={tri_int+tri_dials+tri_glass})', flush=True)

    return obj_interior, obj_dials, obj_glass


# ---------------------------------------------------------------------------
# Materials & Cycles Baking (AO + worn metal edges + soft fill light)
# ---------------------------------------------------------------------------

def build_procedural_interior_material():
    """Matt black Lancaster interior with worn gunmetal edges and AO crevice darkening (for Cycles baking)."""
    mat = bpy.data.materials.new('CockpitInteriorBakeSrc')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.80
    bsdf.inputs['Metallic'].default_value = 0.14
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    # Geometry pointiness -> worn metal edges (dark gunmetal grey)
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    ramp_edge = nt.nodes.new('ShaderNodeValToRGB')
    ramp_edge.color_ramp.elements[0].position = 0.512
    ramp_edge.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_edge.color_ramp.elements[1].position = 0.575
    ramp_edge.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(geom.outputs['Pointiness'], ramp_edge.inputs['Fac'])

    # Fine painted-metal grain noise
    tex_coord = nt.nodes.new('ShaderNodeTexCoord')
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 38.0
    noise.inputs['Detail'].default_value = 6.0
    noise.inputs['Roughness'].default_value = 0.65
    nt.links.new(tex_coord.outputs['Object'], noise.inputs['Vector'])

    # In Blender 4.0 ShaderNodeMix (data_type='RGBA'):
    # inputs[0]=Factor, inputs[6]=A (Color), inputs[7]=B (Color), outputs[2]=Result (Color)
    mix_grain = nt.nodes.new('ShaderNodeMix')
    mix_grain.data_type = 'RGBA'
    # Near-black matt paint (~4-6% sRGB grey in linear)
    mix_grain.inputs[6].default_value = (0.0035, 0.0038, 0.0042, 1.0)
    mix_grain.inputs[7].default_value = (0.0065, 0.0070, 0.0078, 1.0)
    nt.links.new(noise.outputs['Fac'], mix_grain.inputs[0])

    # Blend worn dark-grey gunmetal onto bevelled edges (~12-14% sRGB)
    mix_wear = nt.nodes.new('ShaderNodeMix')
    mix_wear.data_type = 'RGBA'
    mix_wear.inputs[7].default_value = (0.018, 0.020, 0.023, 1.0)
    nt.links.new(ramp_edge.outputs['Color'], mix_wear.inputs[0])
    nt.links.new(mix_grain.outputs[2], mix_wear.inputs[6])

    # Strong Ambient Occlusion for deep panel seams, bezel crevices, rib pockets
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 16
    ao.inputs['Distance'].default_value = 0.52
    nt.links.new(mix_wear.outputs[2], ao.inputs['Color'])

    ao_pow = nt.nodes.new('ShaderNodeMath')
    ao_pow.operation = 'POWER'
    ao_pow.inputs[1].default_value = 2.0
    nt.links.new(ao.outputs['AO'], ao_pow.inputs[0])

    mix_ao = nt.nodes.new('ShaderNodeMix')
    mix_ao.data_type = 'RGBA'
    mix_ao.blend_type = 'MULTIPLY'
    mix_ao.inputs[0].default_value = 0.96
    nt.links.new(mix_wear.outputs[2], mix_ao.inputs[6])
    nt.links.new(ao_pow.outputs['Value'], mix_ao.inputs[7])

    nt.links.new(mix_ao.outputs[2], bsdf.inputs['Base Color'])

    # Subtle roughness variation
    map_r = nt.nodes.new('ShaderNodeMapRange')
    map_r.inputs['From Min'].default_value = 0.0
    map_r.inputs['From Max'].default_value = 1.0
    map_r.inputs['To Min'].default_value = 0.78
    map_r.inputs['To Max'].default_value = 0.95
    nt.links.new(noise.outputs['Fac'], map_r.inputs['Value'])
    nt.links.new(map_r.outputs['Result'], bsdf.inputs['Roughness'])

    return mat


def build_dials_material(dial_img):
    """Emissive green UV-lit instrument dials material."""
    mat = bpy.data.materials.new('CockpitDialsMat')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.35
    bsdf.inputs['Emission Strength'].default_value = 3.0

    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = dial_img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def build_glass_material(frost_img):
    """Clear glass in pane center (~0.04 opacity), crisp crystalline frost ONLY at pane edges/corners."""
    mat = bpy.data.materials.new('CockpitGlassMat')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix_sh = nt.nodes.new('ShaderNodeMixShader')
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    transp.inputs['Color'].default_value = (0.96, 0.98, 1.0, 1.0)

    frost_bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    frost_bsdf.inputs['Base Color'].default_value = (0.76, 0.88, 1.0, 1.0)
    frost_bsdf.inputs['Roughness'].default_value = 0.38
    frost_bsdf.inputs['IOR'].default_value = 1.48
    frost_bsdf.inputs['Emission Color'].default_value = (0.48, 0.66, 0.88, 1.0)
    frost_bsdf.inputs['Emission Strength'].default_value = 0.28

    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = frost_img
    tex.extension = 'EXTEND'

    map_a = nt.nodes.new('ShaderNodeMapRange')
    map_a.inputs['From Min'].default_value = 0.0
    map_a.inputs['From Max'].default_value = 1.0
    map_a.inputs['To Min'].default_value = 0.03
    map_a.inputs['To Max'].default_value = 0.82
    nt.links.new(tex.outputs['Color'], map_a.inputs['Value'])

    nt.links.new(map_a.outputs['Result'], mix_sh.inputs['Fac'])
    nt.links.new(transp.outputs['BSDF'], mix_sh.inputs[1])
    nt.links.new(frost_bsdf.outputs['BSDF'], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs['Shader'], out.inputs['Surface'])
    return mat


def setup_bake_lights():
    """Faint neutral AO fill + soft green UV dial spill baked onto panel face, yoke, throttle levers, and engineer panel."""
    lights = []

    # Faint neutral night-ambient fill (NOT dusk blue — scene lighting comes from dials, flak flash, searchlights)
    world = bpy.data.worlds.new('BakeWorld')
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.28, 0.30, 0.34, 1.0)
    bg.inputs['Strength'].default_value = 0.72

    def add_area(name, pos_s, target_s, energy, size, color):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = S(*pos_s)
        direction = S(*target_s) - lo.location
        lo.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        lights.append(lo)

    def add_point(name, pos_s, energy, radius, color):
        ld = bpy.data.lights.new(name, type='POINT')
        ld.energy = energy
        ld.shadow_soft_size = radius
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = S(*pos_s)
        lights.append(lo)

    # Very subtle neutral overhead & aft fill so crevices/edges have readable AO depth
    add_area('BakeSoftTop', (0.4, 2.8, -2.8), (0.0, 0.9, -2.5), 11.0, 2.4, (0.78, 0.82, 0.88))
    add_area('BakeSoftAft', (0.10, 1.48, -1.45), (0.0, 0.85, -2.90), 3.2, 1.3, (0.82, 0.80, 0.78))

    # Soft green UV dial spill baked directly onto the panel face, glare shield underside, yoke & throttle levers
    add_area('BakeUVPanel', (-0.12, 1.00, -3.14), (-0.12, 0.98, -3.45), 18.0, 0.85, (0.20, 1.0, 0.36))
    add_area('BakeUVYokeThrottle', (-0.22, 0.98, -3.28), (-0.22, 0.72, -2.82), 14.0, 0.70, (0.22, 1.0, 0.38))
    add_point('BakeUVEng', (0.62, 0.98, -2.58), 6.0, 0.25, (0.20, 1.0, 0.36))

    return lights


def bake_cockpit_atlas(obj_interior, obj_glass, bake_size=2048):
    """Smart-UV-unwrap CockpitInterior and bake AO + soft fill shading into a 2048x2048 atlas."""
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = False   # CRITICAL: Ubuntu Blender has no OIDN; True aborts bake!
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 2

    obj_glass.hide_render = True

    if not obj_interior.data.uv_layers:
        obj_interior.data.uv_layers.new(name='UVMap')
    obj_interior.data.uv_layers.active_index = 0

    bpy.ops.object.select_all(action='DESELECT')
    obj_interior.select_set(True)
    bpy.context.view_layer.objects.active = obj_interior
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')

    bake_img = bpy.data.images.new('CockpitBakedAtlas', width=bake_size, height=bake_size, alpha=False)
    bake_img.colorspace_settings.name = 'sRGB'

    mat = obj_interior.data.materials[0]
    nt = mat.node_tree
    img_node = nt.nodes.new('ShaderNodeTexImage')
    img_node.image = bake_img
    nt.nodes.active = img_node

    print(f'[cockpit] Baking {bake_size}x{bake_size} AO + soft fill atlas...', flush=True)
    scene.render.bake.use_pass_direct = True
    scene.render.bake.use_pass_indirect = True
    scene.render.bake.use_pass_diffuse = True
    scene.render.bake.use_pass_glossy = False
    scene.render.bake.use_pass_emit = False
    scene.render.bake.margin = 6
    bpy.ops.object.bake(type='COMBINED')

    px = np.array(bake_img.pixels[:], dtype=np.float32)
    print(f'[cockpit] Bake pixel stats: min={px.min():.3f}, mean={px.mean():.3f}, max={px.max():.3f}', flush=True)

    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 88
    bake_img.filepath_raw = BAKE_IMG_PATH
    bake_img.file_format = 'JPEG'
    bake_img.save_render(BAKE_IMG_PATH)

    bake_img_loaded = bpy.data.images.load(BAKE_IMG_PATH)
    bake_img_loaded.pack()

    obj_glass.hide_render = False
    print(f'[cockpit] Baked atlas saved: {BAKE_IMG_PATH} ({os.path.getsize(BAKE_IMG_PATH) // 1024} KB)', flush=True)
    return bake_img_loaded


def build_baked_interior_material(bake_img):
    """Final lightweight material for GLB export: baked colour+AO+fill texture, matt finish."""
    mat = bpy.data.materials.new('CockpitInteriorMat')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.88
    bsdf.inputs['Metallic'].default_value = 0.06

    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bake_img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def export_glb(objs):
    """Export CockpitInterior + CockpitDials + CockpitGlass to assets/models/cockpit.glb (Draco when available)."""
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
    print(f'[cockpit] Exported {GLB_PATH} ({sz / 1024:.1f} KB)', flush=True)


# ---------------------------------------------------------------------------
# Push 1 Mock-up Render Setup (night sky + 1 searchlight beam + 78-deg wide cam)
# ---------------------------------------------------------------------------

def add_night_backdrop_and_searchlight(obj_interior, bake_img):
    """Set dark night sky, one diagonal searchlight beam outside the canopy, and live rim lights."""
    for obj in list(bpy.data.objects):
        if obj.type == 'LIGHT':
            bpy.data.objects.remove(obj, do_unlink=True)

    # Deep wartime night sky world
    world = bpy.data.worlds.new('NightMockWorld')
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (0.004, 0.008, 0.018, 1.0)
    bg.inputs['Strength'].default_value = 1.0
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    # Render-only dark nose-tunnel enclosure ahead of z=-3.55 so night sky doesn't leak under the dash
    bm_nose = bmesh.new()
    bm_add_box(bm_nose, (0.0, 0.45, -4.35), (1.85, 1.35, 1.55))
    m_nose = bpy.data.meshes.new('MockNoseBackdrop')
    bm_nose.to_mesh(m_nose)
    bm_nose.free()
    o_nose = bpy.data.objects.new('MockNoseBackdrop', m_nose)
    bpy.context.collection.objects.link(o_nose)
    mat_nose = bpy.data.materials.new('MockNoseMat')
    mat_nose.use_nodes = True
    mat_nose.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.008, 0.010, 0.012, 1.0)
    mat_nose.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95
    o_nose.data.materials.append(mat_nose)

    # Show the baked AO + soft fill cleanly in the night render (matt black night cockpit + soft depth)
    mat_int = obj_interior.data.materials[0]
    nt_i = mat_int.node_tree
    bsdf_i = next(n for n in nt_i.nodes if n.type == 'BSDF_PRINCIPLED')
    tex_i = next(n for n in nt_i.nodes if n.type == 'TEX_IMAGE')
    nt_i.links.new(tex_i.outputs['Color'], bsdf_i.inputs['Emission Color'])
    bsdf_i.inputs['Emission Strength'].default_value = 0.36

    # Soft directional moonlight + faint green instrument light for rim highlights & glass frost glint
    moon_d = bpy.data.lights.new('MockMoon', type='SUN')
    moon_d.energy = 1.3
    moon_d.color = (0.64, 0.80, 1.0)
    moon_o = bpy.data.objects.new('MockMoon', moon_d)
    bpy.context.collection.objects.link(moon_o)
    moon_o.rotation_euler = (math.radians(52), math.radians(15), math.radians(-35))

    uv_d = bpy.data.lights.new('MockUV', type='POINT')
    uv_d.energy = 1.4
    uv_d.shadow_soft_size = 0.35
    uv_d.color = (0.28, 1.0, 0.44)
    uv_o = bpy.data.objects.new('MockUV', uv_d)
    bpy.context.collection.objects.link(uv_o)
    uv_o.location = S(-0.12, 0.98, -3.05)

    # ONE atmospheric diagonal searchlight beam extending far above & below the canopy
    bm_sl = bmesh.new()
    bm_add_cyl(bm_sl, (-45.0, -70.0, -55.0), (85.0, 260.0, -45.0), r0=0.8, r1=11.0, segs=28, cap=False)
    m_sl = bpy.data.meshes.new('SearchlightBeam')
    bm_sl.to_mesh(m_sl)
    bm_sl.free()
    for p in m_sl.polygons:
        p.use_smooth = True
    o_sl = bpy.data.objects.new('SearchlightBeam', m_sl)
    bpy.context.collection.objects.link(o_sl)

    mat_sl = bpy.data.materials.new('SearchlightMat')
    mat_sl.use_nodes = True
    nt_s = mat_sl.node_tree
    nt_s.nodes.clear()
    out_s = nt_s.nodes.new('ShaderNodeOutputMaterial')
    add_s = nt_s.nodes.new('ShaderNodeAddShader')
    transp_s = nt_s.nodes.new('ShaderNodeBsdfTransparent')
    emit_s = nt_s.nodes.new('ShaderNodeEmission')
    emit_s.inputs['Color'].default_value = (0.65, 0.82, 1.0, 1.0)

    # Soft atmospheric beam falloff (bright center core, smooth feathery haze edges)
    lw = nt_s.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.5
    inv = nt_s.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    nt_s.links.new(lw.outputs['Facing'], inv.inputs[1])
    pw = nt_s.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 3.2
    nt_s.links.new(inv.outputs['Value'], pw.inputs[0])
    mul = nt_s.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 1.45
    nt_s.links.new(pw.outputs['Value'], mul.inputs[0])
    nt_s.links.new(mul.outputs['Value'], emit_s.inputs['Strength'])

    nt_s.links.new(transp_s.outputs['BSDF'], add_s.inputs[0])
    nt_s.links.new(emit_s.outputs['Emission'], add_s.inputs[1])
    nt_s.links.new(add_s.outputs['Shader'], out_s.inputs['Surface'])
    o_sl.data.materials.append(mat_sl)


def render_mockup_stills():
    """Render mock-cockpit.jpg and mock-cockpit-up.jpg at 78-deg wide vertical FOV, 16:9."""
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 88

    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.20

    cam_d = bpy.data.cameras.new('CockpitCam')
    cam_d.sensor_fit = 'VERTICAL'
    cam_d.lens_unit = 'FOV'
    cam_d.angle = math.radians(78.0)
    cam_d.clip_start = 0.05
    cam_d.clip_end = 500.0
    cam_o = bpy.data.objects.new('CockpitCam', cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o

    # Matches VIEWS.cockpit = { x: 0.14, y: 1.28, z: -1.94, yaw: 0.06, pitch: 0.07 }
    cam_o.location = S(0.14, 1.28, -1.94)
    cam_o.rotation_mode = 'ZXY'

    # Still 1: cockpit seat view forward
    cam_o.rotation_euler = Euler((math.pi * 0.5 + 0.07, 0.0, 0.06), 'ZXY')
    scene.render.filepath = MOCK_MAIN_PATH
    print('[cockpit] Rendering mock-cockpit.jpg...', flush=True)
    bpy.ops.render.render(write_still=True)

    # Still 2: same cockpit seat looking up-left at the curved roof & port blister
    cam_o.rotation_euler = Euler((math.pi * 0.5 + 0.52, 0.0, 0.50), 'ZXY')
    scene.render.filepath = MOCK_UP_PATH
    print('[cockpit] Rendering mock-cockpit-up.jpg...', flush=True)
    bpy.ops.render.render(write_still=True)

    print(f'[cockpit] Stills saved: {MOCK_MAIN_PATH} ({os.path.getsize(MOCK_MAIN_PATH)//1024} KB), '
          f'{MOCK_UP_PATH} ({os.path.getsize(MOCK_UP_PATH)//1024} KB)', flush=True)


def main():
    import sys
    clear_scene()
    dial_img = generate_dial_atlas(1024)
    frost_img = generate_edge_frost_texture(512)

    obj_interior, obj_dials, obj_glass = build_cockpit()

    mat_proc = build_procedural_interior_material()
    mat_dials = build_dials_material(dial_img)
    mat_glass = build_glass_material(frost_img)

    obj_interior.data.materials.append(mat_proc)
    obj_dials.data.materials.append(mat_dials)
    obj_glass.data.materials.append(mat_glass)

    setup_bake_lights()
    bake_img = bake_cockpit_atlas(obj_interior, obj_glass, bake_size=2048)

    # Swap to lightweight baked material & export GLB
    mat_baked = build_baked_interior_material(bake_img)
    obj_interior.data.materials[0] = mat_baked
    export_glb([obj_interior, obj_dials, obj_glass])

    # Optional mock-up stills (pass -- --render when regenerating Push 1 stills)
    if '--render' in sys.argv:
        add_night_backdrop_and_searchlight(obj_interior, bake_img)
        render_mockup_stills()
    print('[cockpit] Done.', flush=True)


if __name__ == '__main__':
    main()

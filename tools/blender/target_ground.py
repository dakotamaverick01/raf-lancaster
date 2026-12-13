"""
Headless Blender 4.0 script to build a blacked-out WWII German industrial town
(target code name "Rudd") in 3D and bake two top-down 2048x2048 textures for
src/scene/bomb-ground.js:

  1. assets/textures/ground/ground-color.jpg
     Night base map: dark roofs, twisty old-town core (curving streets, market
     square, Gothic church with spire), dense terraces around it, newer
     straighter streets only at the edges, winding moonlit river with one
     bridge, rail yard with sidings into the 600x400 m Target Works (long
     saw-tooth factory sheds, power house with 4 tall chimneys, gasometers),
     and scorched black burned-out areas. Strict blackout: zero street lights
     or lit windows.

  2. assets/textures/ground/ground-glow.jpg
     Greyscale fire-light & emissive map: tight 3D-lit fire spill with crisp
     building shadows, dark blacked-out districts between bright burning
     patches, two major blazes (BLAZE_A / BLAZE_B) and the densest incendiary
     carpet on and just past the Target Works (creep-back along approach).

Also renders two review stills:
  - review/NEON-008/mock-ground.jpg  (nose camera: height 950.36, pitch -0.34,
    yaw 0.12, 50 deg vertical FOV, 2.16:1 aspect, baked ground plane, no smoke)
  - review/NEON-008/mock-maps.jpg    (ground-color.jpg and ground-glow.jpg side by side)

Coordinate mapping (Blender top-down -> Three.js bomb-ground.js):
  GROUND_SIZE = 3800.0 (X in [-1900, 1900], Y in [-1900, 1900])
  Blender +X  <->  Three.js +X  (u = 1)
  Blender +Y  <->  Three.js -Z  (v = 1, ahead of the Lancaster)
  Target Works center: (20, 920) in Blender <-> (20, -920) in Three.js
  BLAZE_A = (-160,  760) in Blender  <->  [-160,  -760] in Three.js
  BLAZE_B = ( 210, 1040) in Blender  <->  [ 210, -1040] in Three.js

Run from repo root:
  blender --background --python tools/blender/target_ground.py
"""

import math
import os
import random
import subprocess
import time

import bmesh
import bpy

# ---------------------------------------------------------------------------
# Paths & configuration
# ---------------------------------------------------------------------------
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_TEX_DIR = os.path.join(REPO_ROOT, "assets", "textures", "ground")
OUT_REVIEW_DIR = os.path.join(REPO_ROOT, "review", "NEON-008")
TMP_DIR = "/tmp/lanc_target_ground"

OUT_COLOR_JPG = os.path.join(OUT_TEX_DIR, "ground-color.jpg")
OUT_GLOW_JPG = os.path.join(OUT_TEX_DIR, "ground-glow.jpg")
OUT_MOCK_GROUND = os.path.join(OUT_REVIEW_DIR, "mock-ground.jpg")
OUT_MOCK_MAPS = os.path.join(OUT_REVIEW_DIR, "mock-maps.jpg")

TEX_RES = int(os.environ.get("TG_RES", "2048"))
SAMPLES_COLOR = int(os.environ.get("TG_SAMPLES_COLOR", "12"))
SAMPLES_GLOW = int(os.environ.get("TG_SAMPLES_GLOW", "12"))
SAMPLES_MOCK = int(os.environ.get("TG_SAMPLES_MOCK", "16"))

GROUND_SIZE = 3800.0
HALF = GROUND_SIZE * 0.5
SEED = 19440324

# Target Works (aiming point): ~600 x 400 m industrial plant on the south river bank
# Centered right under the bomb-markers.js cascade cluster (Three.js x=20, z=-920).
WORKS_CX, WORKS_CY = 20.0, 920.0
WORKS_HW, WORKS_HH = 300.0, 200.0  # 600 x 400 m footprint

# World-aligned major blazes (Blender XY <-> Three.js X, -Z)
# BLAZE_A sits on the SW/approach edge of the works (creep-back); BLAZE_B on the NE/far edge.
BLAZE_A = (-160.0, 760.0)
BLAZE_B = (210.0, 1040.0)

# Rail yard east of the Target Works with sidings branching directly into the plant
RAIL_CX, RAIL_CY = 620.0, 955.0
RAIL_ANG = math.radians(10.0)
RAIL_CA, RAIL_SA = math.cos(RAIL_ANG), math.sin(RAIL_ANG)

# Single river bridge connecting the Target Works / south bank to the Altstadt (north bank)
BRIDGE_X = -155.0

# Twisty Old-Town core (Altstadt) across the river on the north bank
OLDTOWN_CX, OLDTOWN_CY = -135.0, 1465.0
OLDTOWN_R = 295.0

# Nose seat camera (src/scene/lanc-inside.js: x=0.34, y=0.36, z=-4.82, yaw=0.12, pitch=-0.34)
NOSE_POS = (0.34, 4.82, 950.36)
NOSE_YAW = 0.12
NOSE_PITCH = -0.34
NOSE_VFOV_DEG = 50.0
MOCK_W = 1296
MOCK_H = 600  # 2.16 : 1

# Burning sites: BLAZE_A / BLAZE_B on and just past the Target Works, creep-back along approach (-Y),
# plus scattered fires in the old town and southern quarters with dark blackout gaps between them.
BURNING_SITES = [
    # Major blazes on the Target Works
    (BLAZE_A[0], BLAZE_A[1], 148.0, 1.00, True),
    (BLAZE_B[0], BLAZE_B[1], 144.0, 0.98, True),
    # Secondary fires on the works, rail yard, and north-bank Altstadt
    (40.0, 945.0, 105.0, 0.88, False),       # Center of Target Works
    (-260.0, 1020.0, 86.0, 0.76, False),     # West gasometer / wharf edge
    (520.0, 1010.0, 92.0, 0.78, False),      # Rail yard sidings
    (-240.0, 1410.0, 92.0, 0.80, False),     # Altstadt near market square & church
    (95.0, 1495.0, 84.0, 0.74, False),       # East Altstadt
    (-560.0, 1340.0, 82.0, 0.70, False),     # NW industrial terraces
    (590.0, 1390.0, 84.0, 0.72, False),      # NE rail district
    # Creep-back fires along the approach (south of the Target Works, visible in nose-wide & rear)
    (-90.0, 520.0, 96.0, 0.78, False),
    (165.0, 565.0, 88.0, 0.74, False),
    (-380.0, 440.0, 82.0, 0.68, False),
    (-40.0, 210.0, 90.0, 0.72, False),
    (260.0, 160.0, 80.0, 0.64, False),
    (-420.0, -140.0, 82.0, 0.64, False),
    (190.0, -280.0, 84.0, 0.66, False),
    (-160.0, -560.0, 78.0, 0.60, False),
]


# ---------------------------------------------------------------------------
# River & district spatial helpers
# ---------------------------------------------------------------------------
def river_center_y(x):
    """Winding river flowing W-E right along the northern edge of the Target Works."""
    t = x / HALF
    return (
        1185.0
        + 120.0 * math.sin(t * 2.4 + 0.35)
        - 55.0 * math.sin(t * 5.2 - 0.5)
        + 70.0 * t
    )


def river_half_width(x):
    t = x / HALF
    return 54.0 + 12.0 * math.sin(t * 3.1 + 0.6)


def dist_to_river(x, y):
    ry = river_center_y(x)
    eps = 18.0
    slope = (river_center_y(x + eps) - river_center_y(x - eps)) / (2.0 * eps)
    return abs(y - ry) / math.sqrt(1.0 + slope * slope)


def in_target_works(x, y, pad=0.0):
    return (
        abs(x - WORKS_CX) < (WORKS_HW + pad)
        and abs(y - WORKS_CY) < (WORKS_HH + pad)
    )


def in_rail_yard(x, y, pad=0.0):
    dx = x - RAIL_CX
    dy = y - RAIL_CY
    lx = dx * RAIL_CA + dy * RAIL_SA
    ly = -dx * RAIL_SA + dy * RAIL_CA
    return abs(lx) < (460.0 + pad) and abs(ly) < (110.0 + pad)


def in_old_town(x, y, pad=0.0):
    return math.hypot(x - OLDTOWN_CX, y - OLDTOWN_CY) < (OLDTOWN_R + pad)


def in_market_square(x, y, pad=0.0):
    dx = x - (OLDTOWN_CX + 10.0)
    dy = y - (OLDTOWN_CY - 8.0)
    return abs(dx) < (46.0 + pad) and abs(dy) < (38.0 + pad)


def fire_proximity(x, y):
    best = 0.0
    for fx, fy, rad, inten, _ in BURNING_SITES:
        d = math.hypot(x - fx, y - fy)
        if d < rad * 1.35:
            val = max(0.0, 1.0 - d / (rad * 1.35)) * inten
            if val > best:
                best = val
    return best


def town_density(x, y):
    dx = x * 0.90
    dy = (y - 480.0) * 0.74
    r = math.hypot(dx, dy)
    if r > 1580.0:
        return 0.0
    return max(0.0, min(1.0, (1580.0 - r) / 540.0))


# ---------------------------------------------------------------------------
# BMesh architectural primitives
# ---------------------------------------------------------------------------
def _rot(px, py, cx, cy, ca, sa):
    return cx + px * ca - py * sa, cy + px * sa + py * ca


def add_box(bm, cx, cy, z0, sx, sy, h, angle=0.0):
    ca, sa = math.cos(angle), math.sin(angle)
    hx, hy = sx * 0.5, sy * 0.5
    bot, top = [], []
    for px, py in [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]:
        wx, wy = _rot(px, py, cx, cy, ca, sa)
        bot.append(bm.verts.new((wx, wy, z0)))
        top.append(bm.verts.new((wx, wy, z0 + h)))
    bm.faces.new(top)
    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new([bot[i], bot[ni], top[ni], top[i]])


def add_pitched_block(bm, cx, cy, z0, sx, sy, wall_h, roof_h, angle=0.0):
    """Terraced house / warehouse with a pitched gable roof along the X axis."""
    ca, sa = math.cos(angle), math.sin(angle)
    hx, hy = sx * 0.5, sy * 0.5
    b, e = [], []
    for px, py in [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]:
        wx, wy = _rot(px, py, cx, cy, ca, sa)
        b.append(bm.verts.new((wx, wy, z0)))
        e.append(bm.verts.new((wx, wy, z0 + wall_h)))
    r0 = bm.verts.new((*_rot(-hx, 0.0, cx, cy, ca, sa), z0 + wall_h + roof_h))
    r1 = bm.verts.new((*_rot(hx, 0.0, cx, cy, ca, sa), z0 + wall_h + roof_h))

    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new([b[i], b[ni], e[ni], e[i]])
    bm.faces.new([e[0], e[1], r1, r0])
    bm.faces.new([e[2], e[3], r0, r1])
    bm.faces.new([e[3], e[0], r0])
    bm.faces.new([e[1], e[2], r1])


def add_sawtooth_shed(bm, cx, cy, z0, sx, sy, wall_h, tooth_h, bays, angle=0.0):
    """Factory shed with asymmetric saw-tooth roof ridges along sx."""
    ca, sa = math.cos(angle), math.sin(angle)
    hx, hy = sx * 0.5, sy * 0.5
    bay_w = sx / max(1, bays)
    add_box(bm, cx, cy, z0, sx, sy, wall_h, angle)
    for k in range(bays):
        x0 = -hx + k * bay_w
        x1 = x0 + bay_w
        x_peak = x0 + bay_w * 0.22
        v_s0 = bm.verts.new((*_rot(x0, -hy, cx, cy, ca, sa), z0 + wall_h))
        v_s1 = bm.verts.new((*_rot(x1, -hy, cx, cy, ca, sa), z0 + wall_h))
        v_sp = bm.verts.new((*_rot(x_peak, -hy, cx, cy, ca, sa), z0 + wall_h + tooth_h))
        v_n0 = bm.verts.new((*_rot(x0, hy, cx, cy, ca, sa), z0 + wall_h))
        v_n1 = bm.verts.new((*_rot(x1, hy, cx, cy, ca, sa), z0 + wall_h))
        v_np = bm.verts.new((*_rot(x_peak, hy, cx, cy, ca, sa), z0 + wall_h + tooth_h))
        bm.faces.new([v_s0, v_sp, v_np, v_n0])
        bm.faces.new([v_sp, v_s1, v_n1, v_np])
        bm.faces.new([v_s0, v_s1, v_sp])
        bm.faces.new([v_n1, v_n0, v_np])


def add_hollow_ruin(bm_walls, bm_core, cx, cy, z0, sx, sy, wall_h, angle=0.0):
    """Roofless burned-out shell with glowing ember interior floor."""
    t = max(2.2, min(sx, sy) * 0.14)
    ca, sa = math.cos(angle), math.sin(angle)
    hx, hy = sx * 0.5, sy * 0.5
    for ox, oy, wsx, wsy in [
        (0.0, -hy + t * 0.5, sx, t),
        (0.0, hy - t * 0.5, sx, t),
        (-hx + t * 0.5, 0.0, t, sy - 2 * t),
        (hx - t * 0.5, 0.0, t, sy - 2 * t),
    ]:
        wx, wy = _rot(ox, oy, cx, cy, ca, sa)
        add_box(bm_walls, wx, wy, z0, wsx, wsy, wall_h, angle)
    if bm_core is not None:
        add_box(bm_core, cx, cy, z0 + 0.5, max(2.0, sx - 2.1 * t), max(2.0, sy - 2.1 * t), 1.8, angle)


def add_cylinder(bm, cx, cy, z0, r_bot, r_top, h, segs=18, cap_top=True):
    bot, top = [], []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        ca, sa = math.cos(a), math.sin(a)
        bot.append(bm.verts.new((cx + ca * r_bot, cy + sa * r_bot, z0)))
        top.append(bm.verts.new((cx + ca * r_top, cy + sa * r_top, z0 + h)))
    if cap_top:
        bm.faces.new(top)
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new([bot[i], bot[ni], top[ni], top[i]])


def add_gasometer(bm, cx, cy, z0, radius=42.0, height=34.0):
    """Industrial cylindrical gas holder with outer guide frame standards & crown."""
    add_cylinder(bm, cx, cy, z0, radius, radius, height, segs=28, cap_top=True)
    add_cylinder(bm, cx, cy, z0 + height, radius * 0.90, radius * 0.84, 5.0, segs=28, cap_top=True)
    for i in range(12):
        a = (2.0 * math.pi * i) / 12.0
        px = cx + math.cos(a) * (radius + 3.0)
        py = cy + math.sin(a) * (radius + 3.0)
        add_box(bm, px, py, z0, 3.0, 3.0, height + 10.0, a)


def add_church(bm, cx, cy, z0, angle=0.0):
    """Gothic German town church: pitched nave, transept, and tall pointed spire."""
    ca, sa = math.cos(angle), math.sin(angle)
    # Nave & transept
    add_pitched_block(bm, cx, cy, z0, 54.0, 22.0, 16.0, 10.0, angle)
    tx, ty = _rot(6.0, 0.0, cx, cy, ca, sa)
    add_pitched_block(bm, tx, ty, z0, 36.0, 16.0, 15.0, 9.0, angle + math.pi * 0.5)
    # West tower + octagonal pointed spire
    wx, wy = _rot(-24.0, 0.0, cx, cy, ca, sa)
    add_box(bm, wx, wy, z0, 16.0, 16.0, 42.0, angle)
    add_cylinder(bm, wx, wy, z0 + 42.0, 7.2, 0.6, 36.0, segs=8, cap_top=True)


def add_polyline_road(bm, pts, width, z0=0.14, h=0.15):
    """Build a continuous curved street ribbon along a list of (x, y) points."""
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        seg_len = math.hypot(x1 - x0, y1 - y0) + width * 0.32
        ang = math.atan2(y1 - y0, x1 - x0)
        add_box(bm, xm, ym, z0, seg_len, width, h, ang)


def bm_to_object(bm, name, mat, collection):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    collection.objects.link(obj)
    return obj


def make_plane(name, size, z, mat, collection):
    bm = bmesh.new()
    h = size * 0.5
    v0 = bm.verts.new((-h, -h, z))
    v1 = bm.verts.new((h, -h, z))
    v2 = bm.verts.new((h, h, z))
    v3 = bm.verts.new((-h, h, z))
    f = bm.faces.new([v0, v1, v2, v3])
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv
    return bm_to_object(bm, name, mat, collection)


# ---------------------------------------------------------------------------
# Materials (color pass & glow pass)
# ---------------------------------------------------------------------------
def make_bsdf_mat(name, base_rgb, roughness=0.82, spec=0.25, noise_scale=0.0, noise_var=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec

    if noise_scale > 0.0 and noise_var > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 5.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        lo = tuple(max(0.0, c * (1.0 - noise_var)) for c in base_rgb)
        hi = tuple(min(1.0, c * (1.0 + noise_var)) for c in base_rgb)
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (*lo, 1.0)
        ramp.color_ramp.elements[1].position = 0.76
        ramp.color_ramp.elements[1].color = (*hi, 1.0)
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*base_rgb, 1.0)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_water_mat(for_glow=False):
    mat = bpy.data.materials.new("RiverWaterGlow" if for_glow else "RiverWater")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if for_glow:
        bsdf.inputs["Base Color"].default_value = (0.045, 0.045, 0.045, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.26
        spec = 0.35
    else:
        bsdf.inputs["Base Color"].default_value = (0.036, 0.062, 0.115, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.24
        spec = 0.65
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.09
    noise.inputs["Detail"].default_value = 4.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.5
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emission_mat(name, rgb=(1.0, 1.0, 1.0), strength=4.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Color"].default_value = (*rgb, 1.0)
    emis.inputs["Strength"].default_value = strength
    nt.links.new(emis.outputs["Emission"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Build the 3D German industrial town ("Rudd")
# ---------------------------------------------------------------------------
def build_town(col, glow_pass=False):
    rng = random.Random(SEED)

    if not glow_pass:
        m_ground = make_bsdf_mat("Ground", (0.016, 0.019, 0.025), roughness=0.94, spec=0.10, noise_scale=0.008, noise_var=0.45)
        m_scorch = make_bsdf_mat("Scorched", (0.002, 0.002, 0.003), roughness=0.98, spec=0.04)
        m_street = make_bsdf_mat("Streets", (0.028, 0.032, 0.040), roughness=0.72, spec=0.28)
        m_ballast = make_bsdf_mat("Ballast", (0.018, 0.017, 0.018), roughness=0.94, spec=0.12)
        m_rail = make_bsdf_mat("SteelRail", (0.125, 0.140, 0.165), roughness=0.30, spec=0.75)
        m_concrete = make_bsdf_mat("Concrete", (0.056, 0.062, 0.074), roughness=0.68, spec=0.36)
        m_factory = make_bsdf_mat("FactoryRoof", (0.050, 0.056, 0.070), roughness=0.62, spec=0.42)
        m_terrace = make_bsdf_mat("TerraceRoof", (0.040, 0.042, 0.052), roughness=0.76, spec=0.28)
        m_metal = make_bsdf_mat("IndustrialMetal", (0.074, 0.082, 0.098), roughness=0.44, spec=0.60)
        m_ruin = make_bsdf_mat("BurnedRuin", (0.005, 0.005, 0.006), roughness=0.96, spec=0.06)
        m_core = make_bsdf_mat("ScorchCore", (0.003, 0.002, 0.002), roughness=0.98, spec=0.04)
        m_water = make_water_mat(for_glow=False)
    else:
        m_ground = make_bsdf_mat("G_Ground", (0.18, 0.18, 0.18), roughness=0.92, spec=0.08)
        m_scorch = make_bsdf_mat("G_Scorch", (0.14, 0.14, 0.14), roughness=0.95, spec=0.06)
        m_street = make_bsdf_mat("G_Street", (0.28, 0.28, 0.28), roughness=0.72, spec=0.20)
        m_ballast = make_bsdf_mat("G_Ballast", (0.18, 0.18, 0.18), roughness=0.92, spec=0.08)
        m_rail = make_bsdf_mat("G_Rail", (0.64, 0.64, 0.64), roughness=0.32, spec=0.65)
        m_concrete = make_bsdf_mat("G_Concrete", (0.38, 0.38, 0.38), roughness=0.70, spec=0.28)
        m_factory = make_bsdf_mat("G_Factory", (0.42, 0.42, 0.42), roughness=0.62, spec=0.38)
        m_terrace = make_bsdf_mat("G_Terrace", (0.34, 0.34, 0.34), roughness=0.76, spec=0.22)
        m_metal = make_bsdf_mat("G_Metal", (0.54, 0.54, 0.54), roughness=0.42, spec=0.55)
        m_ruin = make_bsdf_mat("G_Ruin", (0.26, 0.26, 0.26), roughness=0.88, spec=0.12)
        m_core = make_emission_mat("G_FireCore", (1.0, 1.0, 1.0), strength=2.6)
        m_water = make_water_mat(for_glow=True)

    # 1. Ground plane
    make_plane("Ground", GROUND_SIZE, 0.0, m_ground, col)

    # 2. Scorched black burned patches around active blazes & earlier hits
    bm_scorch = bmesh.new()
    for fx, fy, rad, inten, is_major in BURNING_SITES:
        if dist_to_river(fx, fy) < river_half_width(fx) + 18.0:
            continue
        sr = rad * (1.35 if is_major else 1.02)
        add_cylinder(bm_scorch, fx, fy, 0.03, sr, sr, 0.08, segs=22, cap_top=True)
    bm_to_object(bm_scorch, "ScorchedAreas", m_scorch, col)

    # 3. Winding river + embankments + ONE bridge
    bm_riv = bmesh.new()
    bm_emb = bmesh.new()
    segs = 96
    prev_l = prev_r = None
    for i in range(segs + 1):
        x = -HALF - 60.0 + (GROUND_SIZE + 120.0) * (i / segs)
        ry = river_center_y(x)
        hw = river_half_width(x)
        vl = bm_riv.verts.new((x, ry + hw, 0.45))
        vr = bm_riv.verts.new((x, ry - hw, 0.45))
        if prev_l is not None:
            bm_riv.faces.new([prev_l, vl, vr, prev_r])
        prev_l, prev_r = vl, vr
    bm_to_object(bm_riv, "River", m_water, col)

    for i in range(segs):
        x0 = -HALF - 60.0 + (GROUND_SIZE + 120.0) * (i / segs)
        x1 = -HALF - 60.0 + (GROUND_SIZE + 120.0) * ((i + 1) / segs)
        xm = 0.5 * (x0 + x1)
        ym = river_center_y(xm)
        ang = math.atan2(river_center_y(x1) - river_center_y(x0), x1 - x0)
        seg_len = math.hypot(x1 - x0, river_center_y(x1) - river_center_y(x0)) + 2.0
        hw = river_half_width(xm)
        nx, ny = -math.sin(ang), math.cos(ang)
        for s in (-1.0, 1.0):
            add_box(bm_emb, xm + nx * (hw + 6.0) * s, ym + ny * (hw + 6.0) * s, 0.0, seg_len, 11.0, 4.2, ang)

    # Concrete wharf/quay along the Target Works river frontage
    add_box(bm_emb, WORKS_CX + 10.0, WORKS_CY + WORKS_HH + 18.0, 0.0, 560.0, 32.0, 3.4, math.radians(4.0))

    # ONE prominent bridge across the river at BRIDGE_X leading straight into the Altstadt
    by = river_center_y(BRIDGE_X)
    bhw = river_half_width(BRIDGE_X)
    span = bhw * 2.0 + 48.0
    add_box(bm_emb, BRIDGE_X, by, 5.0, 26.0, span, 3.2, 0.0)
    add_box(bm_emb, BRIDGE_X - 11.5, by, 8.2, 2.5, span, 3.8, 0.0)
    add_box(bm_emb, BRIDGE_X + 11.5, by, 8.2, 2.5, span, 3.8, 0.0)
    for py_off in (-bhw * 0.55, 0.0, bhw * 0.55):
        add_box(bm_emb, BRIDGE_X, by + py_off, 0.0, 32.0, 10.0, 6.0, 0.0)
    bm_to_object(bm_emb, "RiverBanksAndBridge", m_concrete, col)

    # 4. Rail yard + parallel tracks + sidings branching directly into the Target Works
    bm_yard = bmesh.new()
    # Target Works concrete/gravel industrial apron (600 x 400 m)
    add_box(bm_yard, WORKS_CX, WORKS_CY, 0.16, WORKS_HW * 2.0, WORKS_HH * 2.0, 0.20, 0.0)
    # Main rail yard ballast east of the works
    add_box(bm_yard, RAIL_CX, RAIL_CY, 0.22, 960.0, 210.0, 0.30, RAIL_ANG)
    for dist_m, ln in [(-820.0, 740.0), (840.0, 820.0)]:
        wx = RAIL_CX + dist_m * RAIL_CA
        wy = RAIL_CY + dist_m * RAIL_SA
        if wx > WORKS_CX + WORKS_HW - 40.0 or wy < WORKS_CY - WORKS_HH:
            add_box(bm_yard, wx, wy, 0.22, ln, 46.0, 0.30, RAIL_ANG)
    bm_to_object(bm_yard, "RailBallastAndWorksApron", m_ballast, col)

    bm_rails = bmesh.new()
    for i in range(-6, 7):
        ly = i * 15.0
        wx = RAIL_CX - ly * RAIL_SA
        wy = RAIL_CY + ly * RAIL_CA
        track_len = 920.0 - abs(i) * 38.0
        add_box(bm_rails, wx, wy, 0.55, track_len, 2.4, 0.65, RAIL_ANG)
    # Mainline double tracks running away to ENE & WSW south of the works
    for ly in (-10.0, 10.0):
        wx = RAIL_CX + 580.0 * RAIL_CA - ly * RAIL_SA
        wy = RAIL_CY + 580.0 * RAIL_SA + ly * RAIL_CA
        add_box(bm_rails, wx, wy, 0.55, 1650.0, 2.4, 0.65, RAIL_ANG)
    # 4 industrial sidings branching off the rail yard directly into the Target Works between sheds
    for s_idx, sy_target in enumerate([1055.0, 965.0, 875.0, 785.0]):
        pts = [
            (RAIL_CX - 260.0, RAIL_CY - 45.0 + (s_idx - 1.5) * 26.0),
            (WORKS_CX + WORKS_HW + 20.0, sy_target + (s_idx - 1.5) * 8.0),
            (WORKS_CX + 80.0, sy_target),
            (WORKS_CX - 180.0, sy_target),
        ]
        add_polyline_road(bm_rails, pts, 3.0, z0=0.52, h=0.60)
    bm_to_object(bm_rails, "RailTracksAndSidings", m_rail, col)

    # 5. Organic German street network (twisty Altstadt + radial/ring terraces + straighter outer edges)
    bm_st = bmesh.new()

    # Altstadt Market Square (Marktplatz)
    add_box(bm_st, OLDTOWN_CX + 10.0, OLDTOWN_CY - 8.0, 0.16, 86.0, 70.0, 0.16, math.radians(-8.0))

    # Medieval Wallring (curving ring boulevard around the Old Town)
    ring_pts = []
    for k in range(37):
        a = (math.tau * k) / 36.0
        r = OLDTOWN_R + 28.0 * math.sin(a * 2.0 + 0.5) + 16.0 * math.cos(a * 3.0 - 0.4)
        px = OLDTOWN_CX + math.cos(a) * r * 1.12
        py = OLDTOWN_CY + math.sin(a) * r * 0.88
        if dist_to_river(px, py) > river_half_width(px) + 12.0:
            ring_pts.append((px, py))
    if len(ring_pts) > 2:
        add_polyline_road(bm_st, ring_pts, 18.0)

    # Curving medieval streets radiating from the Market Square (Altstadt)
    old_streets = []
    for k in range(7):
        base_a = (math.tau * k) / 7.0 + 0.22
        pts = []
        for s_i in range(9):
            dist_s = 32.0 + s_i * 42.0
            wiggle = 0.24 * math.sin(s_i * 0.72 + k * 1.7)
            px = OLDTOWN_CX + 10.0 + math.cos(base_a + wiggle) * dist_s * 1.10
            py = OLDTOWN_CY - 8.0 + math.sin(base_a + wiggle) * dist_s * 0.90
            if dist_to_river(px, py) < river_half_width(px) + 10.0:
                break
            pts.append((px, py))
        if len(pts) >= 2:
            old_streets.append(pts)
            add_polyline_road(bm_st, pts, 11.5)

    # Bridge approach curving from Altstadt Market Square down across the single bridge and south
    bridge_road_n = [
        (OLDTOWN_CX + 10.0, OLDTOWN_CY - 12.0),
        (OLDTOWN_CX - 10.0, OLDTOWN_CY - 115.0),
        (BRIDGE_X + 6.0, river_center_y(BRIDGE_X) + river_half_width(BRIDGE_X) + 20.0),
    ]
    add_polyline_road(bm_st, bridge_road_n, 20.0)
    bridge_road_s = [
        (BRIDGE_X, river_center_y(BRIDGE_X) - river_half_width(BRIDGE_X) - 18.0),
        (BRIDGE_X - 18.0, 960.0),
        (-285.0, 740.0),
        (-240.0, 480.0),
        (-160.0, 180.0),
        (-210.0, -180.0),
        (-180.0, -640.0),
        (-140.0, -1100.0),
    ]
    add_polyline_road(bm_st, bridge_road_s, 20.0)

    # Curving radial & ring avenues across the mid-ring south and north of the river
    radial_roads = []
    # South-bank organic hub around (-90, 320)
    scx, scy = -90.0, 320.0
    for r_rad in (240.0, 460.0, 710.0):
        c_pts = []
        for k in range(33):
            a = math.radians(-170.0 + k * (340.0 / 32.0))
            rr = r_rad + 32.0 * math.sin(a * 2.0 + r_rad * 0.01)
            px = scx + math.cos(a) * rr * 1.18
            py = scy + math.sin(a) * rr * 0.92
            if py > river_center_y(px) - river_half_width(px) - 24.0:
                if len(c_pts) >= 2:
                    radial_roads.append(c_pts)
                    add_polyline_road(bm_st, c_pts, 14.5)
                c_pts = []
                continue
            if in_target_works(px, py, 14.0) or in_rail_yard(px, py, 14.0):
                if len(c_pts) >= 2:
                    radial_roads.append(c_pts)
                    add_polyline_road(bm_st, c_pts, 14.5)
                c_pts = []
                continue
            c_pts.append((px, py))
        if len(c_pts) >= 2:
            radial_roads.append(c_pts)
            add_polyline_road(bm_st, c_pts, 14.5)

    for k in range(8):
        ang = math.radians(-165.0 + k * 44.0)
        pts = []
        for s_i in range(13):
            d = 40.0 + s_i * 95.0
            curve = 0.14 * math.sin(s_i * 0.45 + k)
            px = scx + math.cos(ang + curve) * d * 1.15
            py = scy + math.sin(ang + curve) * d * 0.95
            if abs(px) > 1550.0 or py < -1120.0 or py > river_center_y(px) - river_half_width(px) - 22.0:
                break
            if in_target_works(px, py, 12.0) or in_rail_yard(px, py, 12.0):
                break
            pts.append((px, py))
        if len(pts) >= 2:
            radial_roads.append(pts)
            add_polyline_road(bm_st, pts, 14.0)

    # Outer newer straighter streets ONLY at the outer edges (west, east, far north, far south)
    outer_segments = [
        # West outer suburb
        [(-1450, 960), (-920, 960)], [(-1450, 780), (-900, 780)], [(-1450, 600), (-880, 600)],
        [(-1320, 420), (-1320, 1080)], [(-1120, 420), (-1120, 1080)], [(-940, 460), (-940, 1080)],
        # East outer suburb
        [(940, 1340), (1460, 1340)], [(940, 1520), (1460, 1520)],
        [(1060, 1240), (1060, 1680)], [(1260, 1240), (1260, 1680)],
        [(920, 420), (1420, 420)], [(920, 240), (1420, 240)], [(1080, 80), (1080, 640)], [(1280, 80), (1280, 640)],
        # Far north outer suburb
        [(-920, 1640), (-560, 1640)], [(360, 1660), (920, 1660)],
    ]
    for seg in outer_segments:
        add_polyline_road(bm_st, seg, 12.0)

    bm_to_object(bm_st, "Streets", m_street, col)

    # 6. Architecture meshes
    bm_factory = bmesh.new()
    bm_terrace = bmesh.new()
    bm_ruin = bmesh.new()
    bm_core = bmesh.new()
    bm_metal = bmesh.new()

    # -----------------------------------------------------------------------
    # 6A. THE TARGET WORKS (600 x 400 m industrial plant on the river bank)
    #     Long saw-tooth-roofed sheds, power house with 4 tall chimneys,
    #     two gasometers, storage tanks, and sidings off the rail yard.
    # -----------------------------------------------------------------------
    works_sheds = [
        # Long parallel saw-tooth factory halls (between the rail sidings!)
        (WORKS_CX + 55.0,  WORKS_CY + 145.0, 250.0, 56.0, 15.0, 7.5, 8, 0.0),  # North riverfront assembly hall
        (WORKS_CX - 155.0, WORKS_CY + 142.0, 150.0, 52.0, 14.0, 7.0, 5, 0.0),  # NW turbine shop
        (WORKS_CX + 60.0,  WORKS_CY + 55.0,  265.0, 58.0, 15.0, 7.5, 9, 0.0),  # Main central saw-tooth hall
        (WORKS_CX + 55.0,  WORKS_CY - 35.0,  255.0, 54.0, 15.0, 7.2, 8, 0.0),  # South machining hall
        (WORKS_CX + 45.0,  WORKS_CY - 125.0, 235.0, 52.0, 14.0, 6.8, 7, 0.0),  # Foundry & forge hall
        (WORKS_CX - 165.0, WORKS_CY - 115.0, 160.0, 56.0, 14.0, 7.0, 5, 0.0),  # SW warehouse (near BLAZE_A)
        (WORKS_CX + 235.0, WORKS_CY + 115.0, 115.0, 48.0, 14.0, 6.5, 4, 0.0),  # NE despatch shed (near BLAZE_B)
    ]
    for fx, fy, sx, sy, wh, th, bays, ang in works_sheds:
        fp = fire_proximity(fx, fy)
        # Keep most saw-tooth roofs intact so the plant's industrial silhouette is unmistakable;
        # burn out the roof on 1-2 hit bays near BLAZE_A / BLAZE_B.
        if fp > 0.78 and rng.random() < 0.45:
            add_hollow_ruin(bm_ruin, bm_core, fx, fy, 0.0, sx * 0.94, sy * 0.94, wh * 0.85, ang)
        else:
            add_sawtooth_shed(bm_factory, fx, fy, 0.0, sx, sy, wh, th, bays, ang)

    # Power house (tall pitched turbine/boiler hall + 4 tall tapered chimneys in a row)
    ph_x, ph_y = WORKS_CX - 145.0, WORKS_CY + 30.0
    add_pitched_block(bm_factory, ph_x, ph_y, 0.0, 125.0, 52.0, 22.0, 9.0, 0.0)
    add_box(bm_factory, ph_x, ph_y - 36.0, 0.0, 108.0, 22.0, 16.0, 0.0)  # Boiler house annex
    for ci in range(4):
        chx = ph_x - 42.0 + ci * 28.0
        chy = ph_y - 52.0
        add_cylinder(bm_metal, chx, chy, 0.0, 7.5, 3.8, 74.0 + (ci % 2) * 5.0, segs=16, cap_top=True)

    # Two prominent gasometers + companion tanks at the west end of the Target Works
    add_gasometer(bm_metal, WORKS_CX - 255.0, WORKS_CY + 60.0, 0.0, radius=44.0, height=34.0)
    add_gasometer(bm_metal, WORKS_CX - 258.0, WORKS_CY - 32.0, 0.0, radius=31.0, height=28.0)
    for ox, oy, tr in [(-210.0, 120.0, 16.0), (-268.0, 132.0, 14.0), (-195.0, -45.0, 15.0)]:
        add_cylinder(bm_metal, WORKS_CX + ox, WORKS_CY + oy, 0.0, tr, tr, 18.0, segs=18, cap_top=True)

    # Freight & locomotive sheds flanking the rail yard
    for lx in (-280.0, -40.0, 210.0):
        for ly in (-124.0, 124.0):
            wx = RAIL_CX + lx * RAIL_CA - ly * RAIL_SA
            wy = RAIL_CY + lx * RAIL_SA + ly * RAIL_CA
            if dist_to_river(wx, wy) < river_half_width(wx) + 28.0 or in_target_works(wx, wy, 10.0):
                continue
            if fire_proximity(wx, wy) > 0.62:
                add_hollow_ruin(bm_ruin, bm_core, wx, wy, 0.0, 145.0, 30.0, 11.0, RAIL_ANG)
            else:
                add_sawtooth_shed(bm_factory, wx, wy, 0.0, 152.0, 32.0, 11.0, 4.8, 5, RAIL_ANG)

    # -----------------------------------------------------------------------
    # 6B. TWISTY OLD-TOWN CORE (Altstadt): Market Square, Gothic Church with
    #     spire, and dense narrow pitched houses lining every curving street
    # -----------------------------------------------------------------------
    # Gothic church facing the Market Square
    add_church(bm_terrace, OLDTOWN_CX - 48.0, OLDTOWN_CY + 28.0, 0.0, angle=math.radians(12.0))
    # Town hall (Rathaus) on the opposite side of the Market Square
    add_pitched_block(bm_terrace, OLDTOWN_CX + 62.0, OLDTOWN_CY - 22.0, 0.0, 46.0, 24.0, 15.0, 8.0, math.radians(-8.0))

    def place_house(px, py, length, depth, ang, is_oldtown=False):
        if abs(px) > HALF - 160.0 or abs(py) > HALF - 160.0:
            return
        if dist_to_river(px, py) < river_half_width(px) + 24.0:
            return
        if in_target_works(px, py, 16.0) or in_rail_yard(px, py, 20.0):
            return
        if in_market_square(px, py, 10.0):
            return
        # Keep clear of the church footprint
        if math.hypot(px - (OLDTOWN_CX - 48.0), py - (OLDTOWN_CY + 28.0)) < 40.0:
            return
        wh = rng.uniform(10.0, 15.0) if is_oldtown else rng.uniform(9.0, 14.5)
        rh = rng.uniform(5.0, 7.8) if is_oldtown else rng.uniform(3.8, 5.8)
        fp = fire_proximity(px, py)
        if fp > 0.56 and rng.random() < (0.45 + 0.45 * fp):
            add_hollow_ruin(bm_ruin, bm_core, px, py, 0.0, length * 0.92, depth, wh * 0.80, ang)
        else:
            add_pitched_block(bm_terrace, px, py, 0.0, length, depth, wh, rh, ang)

    # Line both sides of every curving Altstadt street with tight narrow gable houses
    for pts in old_streets:
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            seg_len = math.hypot(x1 - x0, y1 - y0)
            ang = math.atan2(y1 - y0, x1 - x0)
            nx, ny = -math.sin(ang), math.cos(ang)
            n_houses = max(1, int(seg_len / 24.0))
            for h_i in range(n_houses):
                t = (h_i + 0.5) / n_houses
                bx = x0 + (x1 - x0) * t
                by = y0 + (y1 - y0) * t
                for side in (-1.0, 1.0):
                    dep = rng.uniform(14.0, 19.0)
                    off = 12.5 + dep * 0.5
                    place_house(
                        bx + nx * off * side,
                        by + ny * off * side,
                        rng.uniform(17.0, 26.0),
                        dep,
                        ang + rng.uniform(-0.10, 0.10),
                        is_oldtown=True,
                    )

    # Fill interior wedges of the Altstadt with clustered medieval roofs (organic, no grid)
    for _ in range(210):
        a = rng.uniform(0.0, math.tau)
        r = (rng.random() ** 0.62) * (OLDTOWN_R - 18.0)
        px = OLDTOWN_CX + math.cos(a) * r * 1.10
        py = OLDTOWN_CY + math.sin(a) * r * 0.88
        ang = a + math.pi * 0.5 + rng.uniform(-0.35, 0.35)
        place_house(px, py, rng.uniform(18.0, 34.0), rng.uniform(13.0, 19.0), ang, is_oldtown=True)

    # -----------------------------------------------------------------------
    # 6C. DENSE TERRACES AROUND THE OLD TOWN & SOUTH BANK (following curves)
    # -----------------------------------------------------------------------
    for pts in radial_roads:
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            seg_len = math.hypot(x1 - x0, y1 - y0)
            if seg_len < 18.0:
                continue
            ang = math.atan2(y1 - y0, x1 - x0)
            nx, ny = -math.sin(ang), math.cos(ang)
            n_t = max(1, int(seg_len / 44.0))
            for t_i in range(n_t):
                t = (t_i + 0.5) / n_t
                bx = x0 + (x1 - x0) * t
                by = y0 + (y1 - y0) * t
                if town_density(bx, by) < 0.15:
                    continue
                for side in (-1.0, 1.0):
                    if rng.random() < 0.15:
                        continue
                    dep = rng.uniform(16.0, 22.0)
                    off = 15.0 + dep * 0.5
                    place_house(
                        bx + nx * off * side,
                        by + ny * off * side,
                        rng.uniform(34.0, 56.0),
                        dep,
                        ang + rng.uniform(-0.04, 0.04),
                        is_oldtown=False,
                    )

    # Dense mid-ring terraced clusters north of the river (outside Altstadt) & south bank
    for _ in range(340):
        a = rng.uniform(0.0, math.tau)
        r = rng.uniform(220.0, 1180.0)
        # Center cluster around the town's organic core
        if rng.random() < 0.42:
            px = OLDTOWN_CX + math.cos(a) * (OLDTOWN_R + rng.uniform(35.0, 620.0)) * 1.15
            py = OLDTOWN_CY + math.sin(a) * (OLDTOWN_R + rng.uniform(35.0, 380.0)) * 0.72
            ang = a + math.pi * 0.5 + rng.uniform(-0.18, 0.18)
        else:
            px = scx + math.cos(a) * r * 1.12
            py = scy + math.sin(a) * r * 0.90
            ang = a + math.pi * 0.5 + rng.uniform(-0.16, 0.16)
        if town_density(px, py) < 0.18 or in_old_town(px, py, 16.0):
            continue
        # Occasional industrial workshop shed mixed into the working-class terrace belt
        if rng.random() < 0.14 and dist_to_river(px, py) > river_half_width(px) + 42.0 and not in_target_works(px, py, 30.0) and not in_rail_yard(px, py, 30.0):
            add_sawtooth_shed(bm_factory, px, py, 0.0, rng.uniform(68.0, 115.0), rng.uniform(30.0, 48.0), 11.0, 4.8, rng.randint(3, 5), ang)
        else:
            place_house(px, py, rng.uniform(36.0, 74.0), rng.uniform(16.0, 22.0), ang, is_oldtown=False)

    # -----------------------------------------------------------------------
    # 6D. NEWER STRAIGHTER STREETS ONLY AT THE OUTER EDGES
    # -----------------------------------------------------------------------
    for seg in outer_segments:
        (x0, y0), (x1, y1) = seg
        seg_len = math.hypot(x1 - x0, y1 - y0)
        ang = math.atan2(y1 - y0, x1 - x0)
        nx, ny = -math.sin(ang), math.cos(ang)
        n_b = max(2, int(seg_len / 68.0))
        for i in range(n_b):
            t = (i + 0.5) / n_b
            bx = x0 + (x1 - x0) * t
            by = y0 + (y1 - y0) * t
            for side in (-1.0, 1.0):
                if rng.random() < 0.25:
                    continue
                dep = rng.uniform(16.0, 20.0)
                place_house(bx + nx * (14.0 + dep * 0.5) * side, by + ny * (14.0 + dep * 0.5) * side, rng.uniform(42.0, 62.0), dep, ang)

    # Extra industrial chimneys outside the main power house
    for chx, chy, chh in [(-530.0, 1320.0, 62.0), (580.0, 1360.0, 64.0), (-390.0, 460.0, 58.0), (240.0, 520.0, 56.0)]:
        if dist_to_river(chx, chy) > river_half_width(chx) + 18.0:
            add_cylinder(bm_metal, chx, chy, 0.0, 6.8, 3.5, chh, segs=14, cap_top=True)

    bm_to_object(bm_factory, "FactorySheds", m_factory, col)
    bm_to_object(bm_terrace, "TerracedTownAndAltstadt", m_terrace, col)
    bm_to_object(bm_ruin, "BurnedRuins", m_ruin, col)
    bm_to_object(bm_core, "FireCores", m_core, col)
    bm_to_object(bm_metal, "GasometersAndChimneys", m_metal, col)

    # 7. Glow-pass-only fire lights, blaze pockets, and incendiary carpets
    if glow_pass:
        bm_blazes = bmesh.new()
        for idx, (fx, fy, rad, inten, is_major) in enumerate(BURNING_SITES):
            ld = bpy.data.lights.new(f"FireLight_{idx}", type="POINT")
            ld.color = (1.0, 1.0, 1.0)
            ld.energy = (2.0e6 if is_major else 4.8e5) * inten
            ld.shadow_soft_size = rad * 0.24
            lo = bpy.data.objects.new(f"FireLight_{idx}", ld)
            lo.location = (fx, fy, 25.0 if is_major else 17.0)
            col.objects.link(lo)

            n_pockets = 11 if is_major else 4
            for _ in range(n_pockets):
                ang = rng.uniform(0.0, math.tau)
                d = (rng.random() ** 0.78) * rad * (0.56 if is_major else 0.42)
                px = fx + math.cos(ang) * d
                py = fy + math.sin(ang) * d
                if dist_to_river(px, py) < river_half_width(px) + 6.0:
                    continue
                psx = rng.uniform(14.0, 38.0) if is_major else rng.uniform(10.0, 24.0)
                psy = rng.uniform(12.0, 30.0) if is_major else rng.uniform(9.0, 20.0)
                add_box(bm_blazes, px, py, 2.5, psx, psy, 2.0, rng.uniform(0.0, math.pi))
        bm_to_object(bm_blazes, "BlazeCores", make_emission_mat("BlazeCoreEmis", (1.0, 1.0, 1.0), strength=4.2), col)

        # Incendiary carpets: densest on & just past the Target Works, with creep-back along approach (-Y)
        bm_inc = bmesh.new()
        swaths = [
            # Densest carpet directly across the Target Works (BLAZE_A -> center -> BLAZE_B)
            (WORKS_CX, WORKS_CY + 20.0, 300.0, 150.0, math.radians(12.0), 620),
            (BLAZE_B[0] + 40.0, BLAZE_B[1] + 55.0, 240.0, 115.0, math.radians(14.0), 420),
            (BLAZE_A[0] - 20.0, BLAZE_A[1] - 40.0, 230.0, 120.0, math.radians(-10.0), 380),
            # Creep-back stick-drop swaths trailing back along the approach (-Y)
            (-60.0, 560.0, 240.0, 130.0, math.radians(-8.0), 320),
            (130.0, 490.0, 210.0, 115.0, math.radians(10.0), 240),
            (-110.0, 210.0, 220.0, 110.0, math.radians(-14.0), 200),
            # Overshoot / Altstadt edge across the river (clearly visible in nose view)
            (-210.0, 1390.0, 220.0, 100.0, math.radians(-12.0), 260),
            (140.0, 1450.0, 210.0, 95.0, math.radians(15.0), 220),
            (540.0, 1050.0, 190.0, 95.0, math.radians(10.0), 190),
            # Aft/southern tail of creep-back (visible from rear turret)
            (-140.0, -240.0, 210.0, 100.0, math.radians(-16.0), 160),
            (180.0, -340.0, 190.0, 90.0, math.radians(12.0), 140),
        ]
        for sx, sy, spread_u, spread_v, ang, count in swaths:
            ca, sa = math.cos(ang), math.sin(ang)
            for _ in range(count):
                u = rng.gauss(0.0, spread_u * 0.44)
                v = rng.gauss(0.0, spread_v * 0.44)
                px = sx + u * ca - v * sa
                py = sy + u * sa + v * ca
                if abs(px) > HALF - 120.0 or abs(py) > HALF - 120.0:
                    continue
                if dist_to_river(px, py) < river_half_width(px) + 5.0:
                    continue
                sz = rng.uniform(3.4, 7.2)
                add_box(bm_inc, px, py, 26.0, sz, sz, 0.8, rng.uniform(0.0, math.pi))
        bm_to_object(bm_inc, "IncendiaryCarpet", make_emission_mat("IncEmis", (1.0, 1.0, 1.0), strength=5.0), col)


# ---------------------------------------------------------------------------
# Camera & Cycles helpers
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_ortho_camera(col):
    cam_data = bpy.data.cameras.new("TopDownCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = GROUND_SIZE
    cam_data.clip_start = 10.0
    cam_data.clip_end = 2000.0
    cam_obj = bpy.data.objects.new("TopDownCam", cam_data)
    cam_obj.location = (0.0, 0.0, 900.0)
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj


def configure_cycles(res_x, res_y, samples, max_bounces, exposure, view_transform="Standard"):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = max_bounces
    scene.cycles.diffuse_bounces = max_bounces
    scene.cycles.glossy_bounces = max_bounces
    scene.cycles.transmission_bounces = 0
    scene.cycles.volume_bounces = 0
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.display_settings.display_device = "sRGB"
    try:
        scene.view_settings.view_transform = view_transform
        if view_transform == "AgX":
            scene.view_settings.look = "AgX - Medium High Contrast"
        else:
            scene.view_settings.look = "None"
    except Exception:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    scene.view_settings.exposure = exposure


# ---------------------------------------------------------------------------
# Pass 1: Bake ground-color.png (top-down night blackout town)
# ---------------------------------------------------------------------------
def render_color_pass(out_png):
    clear_scene()
    col = bpy.context.scene.collection
    setup_ortho_camera(col)
    build_town(col, glow_pass=False)

    sun_data = bpy.data.lights.new("MoonLight", type="SUN")
    sun_data.color = (0.60, 0.75, 1.0)
    sun_data.energy = 1.25
    sun_data.angle = math.radians(4.5)
    sun_obj = bpy.data.objects.new("MoonLight", sun_data)
    sun_obj.rotation_euler = (math.radians(44.0), math.radians(18.0), math.radians(-35.0))
    col.objects.link(sun_obj)

    world = bpy.data.worlds.new("NightWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.022, 0.032, 0.058, 1.0)
    bg.inputs["Strength"].default_value = 0.48

    configure_cycles(TEX_RES, TEX_RES, SAMPLES_COLOR, max_bounces=1, exposure=0.45, view_transform="AgX")
    bpy.context.scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Pass 2: Bake ground-glow.png (top-down 3D firelight + cores + incendiaries)
# ---------------------------------------------------------------------------
def render_glow_pass(out_png):
    clear_scene()
    col = bpy.context.scene.collection
    setup_ortho_camera(col)
    build_town(col, glow_pass=True)

    world = bpy.data.worlds.new("BlackWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    bg.inputs["Strength"].default_value = 0.0

    configure_cycles(TEX_RES, TEX_RES, SAMPLES_GLOW, max_bounces=1, exposure=-0.35, view_transform="Standard")
    bpy.context.scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Pass 3: Render nose-seat mock-up from baked maps on a flat ground plane
# ---------------------------------------------------------------------------
def render_mock_ground(color_jpg, glow_jpg, out_png):
    clear_scene()
    col = bpy.context.scene.collection

    cam_data = bpy.data.cameras.new("NoseCam")
    cam_data.type = "PERSP"
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24.0
    cam_data.lens = (cam_data.sensor_height * 0.5) / math.tan(math.radians(NOSE_VFOV_DEG * 0.5))
    cam_data.clip_start = 1.0
    cam_data.clip_end = 10000.0
    cam_obj = bpy.data.objects.new("NoseCam", cam_data)
    cam_obj.location = NOSE_POS
    cam_obj.rotation_mode = "ZXY"
    cam_obj.rotation_euler = (math.pi * 0.5 + NOSE_PITCH, 0.0, NOSE_YAW)
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    world = bpy.data.worlds.new("MockNightSky")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.006, 0.009, 0.015, 1.0)
    bg.inputs["Strength"].default_value = 1.0

    mat = bpy.data.materials.new("BakedGroundPreview")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Strength"].default_value = 1.0

    img_col = bpy.data.images.load(color_jpg)
    img_glow = bpy.data.images.load(glow_jpg)
    img_glow.colorspace_settings.name = "Non-Color"

    tex_col = nt.nodes.new("ShaderNodeTexImage")
    tex_col.image = img_col
    tex_glow = nt.nodes.new("ShaderNodeTexImage")
    tex_glow.image = img_glow

    base_dim = nt.nodes.new("ShaderNodeVectorMath")
    base_dim.operation = "SCALE"
    base_dim.inputs["Scale"].default_value = 0.55

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.03
    cr.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e1 = cr.elements.new(0.22)
    e1.color = (0.28, 0.035, 0.004, 1.0)
    e2 = cr.elements.new(0.54)
    e2.color = (0.95, 0.22, 0.018, 1.0)
    e3 = cr.elements.new(0.82)
    e3.color = (1.0, 0.58, 0.10, 1.0)
    cr.elements[-1].position = 0.97
    cr.elements[-1].color = (1.0, 0.92, 0.72, 1.0)

    mul_glow = nt.nodes.new("ShaderNodeVectorMath")
    mul_glow.operation = "SCALE"
    mul_glow.inputs["Scale"].default_value = 2.0

    add_col = nt.nodes.new("ShaderNodeVectorMath")
    add_col.operation = "ADD"

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vec_len = nt.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = "LENGTH"
    map_fade = nt.nodes.new("ShaderNodeMapRange")
    map_fade.interpolation_type = "SMOOTHSTEP"
    map_fade.inputs["From Min"].default_value = 1220.0
    map_fade.inputs["From Max"].default_value = 1875.0
    map_fade.inputs["To Min"].default_value = 0.0
    map_fade.inputs["To Max"].default_value = 1.0

    mix_haze = nt.nodes.new("ShaderNodeMix")
    mix_haze.data_type = "RGBA"
    mix_haze.inputs[7].default_value = (0.006, 0.009, 0.015, 1.0)

    nt.links.new(tex_col.outputs["Color"], base_dim.inputs[0])
    nt.links.new(tex_glow.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mul_glow.inputs[0])
    nt.links.new(base_dim.outputs["Vector"], add_col.inputs[0])
    nt.links.new(mul_glow.outputs["Vector"], add_col.inputs[1])

    nt.links.new(tc.outputs["Object"], vec_len.inputs[0])
    nt.links.new(vec_len.outputs["Value"], map_fade.inputs["Value"])
    nt.links.new(map_fade.outputs["Result"], mix_haze.inputs["Factor"])
    nt.links.new(add_col.outputs["Vector"], mix_haze.inputs[6])
    nt.links.new(mix_haze.outputs[2], emis.inputs["Color"])
    nt.links.new(emis.outputs["Emission"], out.inputs["Surface"])

    make_plane("TargetGroundPlane", GROUND_SIZE, 0.0, mat, col)

    configure_cycles(MOCK_W, MOCK_H, SAMPLES_MOCK, max_bounces=0, exposure=0.0, view_transform="AgX")
    bpy.context.scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Post-processing: PNG -> compressed JPGs & side-by-side mock-maps.jpg
# ---------------------------------------------------------------------------
def postprocess_images(color_png, glow_png, mock_png):
    """Convert PNGs to JPGs (<= 2 MB textures, <= 300 KB review shots) using system Python + Pillow."""
    py_code = f"""
import os
from PIL import Image, ImageDraw

col = Image.open({color_png!r}).convert("RGB")
col.save({OUT_COLOR_JPG!r}, "JPEG", quality=88, optimize=True)

glow = Image.open({glow_png!r}).convert("L")
glow.save({OUT_GLOW_JPG!r}, "JPEG", quality=88, optimize=True)

s = 800
c_sm = col.resize((s, s), Image.Resampling.LANCZOS)
g_sm = glow.convert("RGB").resize((s, s), Image.Resampling.LANCZOS)
sheet = Image.new("RGB", (s * 2 + 8, s), (18, 20, 26))
sheet.paste(c_sm, (0, 0))
sheet.paste(g_sm, (s + 8, 0))
draw = ImageDraw.Draw(sheet)
draw.rectangle([10, 10, 190, 34], fill=(0, 0, 0))
draw.text((18, 16), "ground-color.jpg", fill=(220, 225, 235))
draw.rectangle([s + 18, 10, s + 190, 34], fill=(0, 0, 0))
draw.text((s + 26, 16), "ground-glow.jpg", fill=(220, 225, 235))
for q in (84, 76, 68):
    sheet.save({OUT_MOCK_MAPS!r}, "JPEG", quality=q, optimize=True)
    if os.path.getsize({OUT_MOCK_MAPS!r}) <= 290 * 1024:
        break

if {mock_png!r}:
    mg = Image.open({mock_png!r}).convert("RGB")
    for q in (88, 80, 72):
        mg.save({OUT_MOCK_GROUND!r}, "JPEG", quality=q, optimize=True)
        if os.path.getsize({OUT_MOCK_GROUND!r}) <= 290 * 1024:
            break
"""
    subprocess.run(["python3", "-c", py_code], check=True)


def main():
    t0 = time.time()
    os.makedirs(OUT_TEX_DIR, exist_ok=True)
    os.makedirs(OUT_REVIEW_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)

    color_png = os.path.join(TMP_DIR, "ground-color.png")
    glow_png = os.path.join(TMP_DIR, "ground-glow.png")
    mock_png = os.path.join(TMP_DIR, "mock-ground.png")

    print(f"[target_ground] Pass 1/3: Baking top-down night color ({TEX_RES}x{TEX_RES}, {SAMPLES_COLOR} spp)...")
    render_color_pass(color_png)

    print(f"[target_ground] Pass 2/3: Baking top-down fire glow ({TEX_RES}x{TEX_RES}, {SAMPLES_GLOW} spp)...")
    render_glow_pass(glow_png)

    postprocess_images(color_png, glow_png, "")

    print(f"[target_ground] Pass 3/3: Rendering nose-camera mock-up ({MOCK_W}x{MOCK_H}, {SAMPLES_MOCK} spp)...")
    render_mock_ground(OUT_COLOR_JPG, OUT_GLOW_JPG, mock_png)

    postprocess_images(color_png, glow_png, mock_png)

    for p in (OUT_COLOR_JPG, OUT_GLOW_JPG, OUT_MOCK_GROUND, OUT_MOCK_MAPS):
        sz_kb = os.path.getsize(p) / 1024.0
        print(f"  wrote {os.path.relpath(p, REPO_ROOT)} ({sz_kb:.1f} KB)")
    print(f"[target_ground] Done in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()

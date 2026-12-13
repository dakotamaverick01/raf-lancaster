"""
Headless Blender 4.0 script to build a blacked-out WWII German industrial town
("Swordfish") in 3D and bake two top-down 2048x2048 textures for bomb-ground.js:

  1. assets/textures/ground/ground-color.jpg
     Night base map: dark roofs, terraced streets, saw-tooth factory sheds,
     rail yard with tracks, winding moonlit river with one bridge, gasometer,
     chimneys, and scorched black burned-out areas. Strict blackout: zero
     street lights or lit windows.

  2. assets/textures/ground/ground-glow.jpg
     Greyscale fire-light & emissive map: tight 3D-lit fire spill with crisp
     building shadows, dark blacked-out districts between bright burning
     patches, two major blazes at BLAZE_A / BLAZE_B, and speckled incendiary
     carpets.

Also renders two review stills for NEON-008 Push 1:
  - review/NEON-008/mock-ground.jpg  (nose camera: height 950.36, pitch -0.34,
    yaw 0.12, 50 deg vertical FOV, 2.16:1 aspect, baked ground plane, no smoke)
  - review/NEON-008/mock-maps.jpg    (ground-color.jpg and ground-glow.jpg side by side)

Coordinate mapping (Blender top-down -> Three.js bomb-ground.js):
  GROUND_SIZE = 3800.0 (X in [-1900, 1900], Y in [-1900, 1900])
  Blender +X  <->  Three.js +X  (u = 1)
  Blender +Y  <->  Three.js -Z  (v = 1, ahead of the Lancaster)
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
SEED = 19440319

# World-aligned major blazes (Blender XY <-> Three.js X, -Z)
BLAZE_A = (-160.0, 760.0)
BLAZE_B = (210.0, 1040.0)

# Rail yard center & angle (runs across BLAZE_B toward ENE)
RAIL_CX, RAIL_CY = 310.0, 1060.0
RAIL_ANG = math.radians(16.0)
RAIL_CA, RAIL_SA = math.cos(RAIL_ANG), math.sin(RAIL_ANG)

# Gasometer & single bridge coordinates
BRIDGE_X = -65.0
GASOMETER_XY = (-340.0, 1005.0)

# Nose seat camera (src/scene/lanc-inside.js: x=0.34, y=0.36, z=-4.82, yaw=0.12, pitch=-0.34)
NOSE_POS = (0.34, 4.82, 950.36)
NOSE_YAW = 0.12
NOSE_PITCH = -0.34
NOSE_VFOV_DEG = 50.0
MOCK_W = 1296
MOCK_H = 600  # 2.16 : 1

# Well-spaced burning sites leaving dark blacked-out districts in between:
# (x, y, radius, intensity, is_major)
BURNING_SITES = [
    # Two major blazes required by bomb-ground.js
    (BLAZE_A[0], BLAZE_A[1], 145.0, 1.00, True),
    (BLAZE_B[0], BLAZE_B[1], 140.0, 0.96, True),
    # Distinct burning factory & terrace blocks in nose view (y = 950..1600)
    (-520.0, 1290.0, 92.0, 0.82, False),
    (-130.0, 1460.0, 86.0, 0.78, False),
    (560.0, 1340.0, 96.0, 0.84, False),
    (-760.0, 1060.0, 82.0, 0.72, False),
    (810.0, 1180.0, 80.0, 0.68, False),
    (220.0, 1580.0, 76.0, 0.65, False),
    (-380.0, 1010.0, 72.0, 0.62, False),
    # Mid-town & southern/aft districts (visible from cockpit, nose-wide, and rear turret)
    (-460.0, 460.0, 88.0, 0.74, False),
    (260.0, 520.0, 82.0, 0.70, False),
    (-80.0, 180.0, 86.0, 0.72, False),
    (-520.0, -140.0, 82.0, 0.66, False),
    (320.0, -240.0, 86.0, 0.70, False),
    (-180.0, -540.0, 80.0, 0.64, False),
    (160.0, -760.0, 76.0, 0.60, False),
]


# ---------------------------------------------------------------------------
# River & district spatial helpers
# ---------------------------------------------------------------------------
def river_center_y(x):
    """Winding river running W-E across the industrial town (clearly visible in nose view)."""
    t = x / HALF
    return (
        1180.0
        + 155.0 * math.sin(t * 2.5 + 0.45)
        - 70.0 * math.sin(t * 5.0 - 0.6)
        + 80.0 * t
    )


def river_half_width(x):
    t = x / HALF
    return 54.0 + 13.0 * math.sin(t * 3.3 + 0.7)


def dist_to_river(x, y):
    ry = river_center_y(x)
    eps = 18.0
    slope = (river_center_y(x + eps) - river_center_y(x - eps)) / (2.0 * eps)
    return abs(y - ry) / math.sqrt(1.0 + slope * slope)


def in_rail_yard(x, y, pad=0.0):
    dx = x - RAIL_CX
    dy = y - RAIL_CY
    lx = dx * RAIL_CA + dy * RAIL_SA
    ly = -dx * RAIL_SA + dy * RAIL_CA
    return abs(lx) < (560.0 + pad) and abs(ly) < (108.0 + pad)


def near_gasometer(x, y, r=74.0):
    return math.hypot(x - GASOMETER_XY[0], y - GASOMETER_XY[1]) < r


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
    dy = (y - 460.0) * 0.74
    r = math.hypot(dx, dy)
    if r > 1560.0:
        return 0.0
    return max(0.0, min(1.0, (1560.0 - r) / 540.0))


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


def add_gasometer(bm, cx, cy, z0, radius=44.0, height=34.0):
    """Industrial cylindrical gas holder with outer guide frame standards & crown."""
    add_cylinder(bm, cx, cy, z0, radius, radius, height, segs=28, cap_top=True)
    add_cylinder(bm, cx, cy, z0 + height, radius * 0.90, radius * 0.84, 5.0, segs=28, cap_top=True)
    for i in range(12):
        a = (2.0 * math.pi * i) / 12.0
        px = cx + math.cos(a) * (radius + 3.0)
        py = cy + math.sin(a) * (radius + 3.0)
        add_box(bm, px, py, z0, 3.0, 3.0, height + 10.0, a)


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
        # Keep river dark; only subtle reflection right beside fires
        bsdf.inputs["Base Color"].default_value = (0.045, 0.045, 0.045, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.26
        spec = 0.35
    else:
        # Faint cool moonlit river sheen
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
# Build the 3D industrial town
# ---------------------------------------------------------------------------
def build_town(col, glow_pass=False):
    rng = random.Random(SEED)

    if not glow_pass:
        # Dark blackout night palette with readable tonal separation under moonlight
        m_ground = make_bsdf_mat("Ground", (0.016, 0.019, 0.025), roughness=0.94, spec=0.10, noise_scale=0.008, noise_var=0.45)
        m_scorch = make_bsdf_mat("Scorched", (0.002, 0.002, 0.003), roughness=0.98, spec=0.04)
        m_street = make_bsdf_mat("Streets", (0.026, 0.030, 0.038), roughness=0.72, spec=0.28)
        m_ballast = make_bsdf_mat("Ballast", (0.018, 0.017, 0.018), roughness=0.94, spec=0.12)
        m_rail = make_bsdf_mat("SteelRail", (0.125, 0.140, 0.165), roughness=0.30, spec=0.75)
        m_concrete = make_bsdf_mat("Concrete", (0.056, 0.062, 0.074), roughness=0.68, spec=0.36)
        m_factory = make_bsdf_mat("FactoryRoof", (0.048, 0.054, 0.068), roughness=0.64, spec=0.40)
        m_terrace = make_bsdf_mat("TerraceRoof", (0.040, 0.042, 0.052), roughness=0.76, spec=0.28)
        m_metal = make_bsdf_mat("IndustrialMetal", (0.072, 0.080, 0.096), roughness=0.44, spec=0.60)
        m_ruin = make_bsdf_mat("BurnedRuin", (0.005, 0.005, 0.006), roughness=0.96, spec=0.06)
        m_core = make_bsdf_mat("ScorchCore", (0.003, 0.002, 0.002), roughness=0.98, spec=0.04)
        m_water = make_water_mat(for_glow=False)
    else:
        # Neutral albedo for crisp 3D fire-light spill & shadows in greyscale
        m_ground = make_bsdf_mat("G_Ground", (0.18, 0.18, 0.18), roughness=0.92, spec=0.08)
        m_scorch = make_bsdf_mat("G_Scorch", (0.14, 0.14, 0.14), roughness=0.95, spec=0.06)
        m_street = make_bsdf_mat("G_Street", (0.28, 0.28, 0.28), roughness=0.72, spec=0.20)
        m_ballast = make_bsdf_mat("G_Ballast", (0.18, 0.18, 0.18), roughness=0.92, spec=0.08)
        m_rail = make_bsdf_mat("G_Rail", (0.62, 0.62, 0.62), roughness=0.32, spec=0.65)
        m_concrete = make_bsdf_mat("G_Concrete", (0.38, 0.38, 0.38), roughness=0.70, spec=0.28)
        m_factory = make_bsdf_mat("G_Factory", (0.40, 0.40, 0.40), roughness=0.64, spec=0.35)
        m_terrace = make_bsdf_mat("G_Terrace", (0.34, 0.34, 0.34), roughness=0.76, spec=0.22)
        m_metal = make_bsdf_mat("G_Metal", (0.52, 0.52, 0.52), roughness=0.42, spec=0.55)
        m_ruin = make_bsdf_mat("G_Ruin", (0.26, 0.26, 0.26), roughness=0.88, spec=0.12)
        m_core = make_emission_mat("G_FireCore", (1.0, 1.0, 1.0), strength=2.6)
        m_water = make_water_mat(for_glow=True)

    # 1. Ground plane
    make_plane("Ground", GROUND_SIZE, 0.0, m_ground, col)

    # 2. Scorched black burned patches around active & earlier bomb hits
    bm_scorch = bmesh.new()
    for fx, fy, rad, inten, is_major in BURNING_SITES:
        if dist_to_river(fx, fy) < river_half_width(fx) + 18.0:
            continue
        sr = rad * (1.35 if is_major else 1.05)
        add_cylinder(bm_scorch, fx, fy, 0.03, sr, sr, 0.08, segs=22, cap_top=True)
    # Extra burned-out craters/soot scars (dark in color, unlit in glow)
    for sx, sy, sr in [(-310.0, 1340.0, 88.0), (140.0, 1360.0, 76.0), (-640.0, 860.0, 82.0), (490.0, 760.0, 86.0)]:
        if dist_to_river(sx, sy) > river_half_width(sx) + 22.0:
            add_cylinder(bm_scorch, sx, sy, 0.03, sr, sr, 0.08, segs=18, cap_top=True)
    bm_to_object(bm_scorch, "ScorchedAreas", m_scorch, col)

    # 3. Organic European street network (arterials + varied district streets, zero lights)
    bm_st = bmesh.new()
    # Bridge north-south arterial road
    add_box(bm_st, BRIDGE_X, 460.0, 0.14, 24.0, 2900.0, 0.15, 0.0)
    # Diagonal industrial & ring avenues
    add_box(bm_st, -260.0, 840.0, 0.14, 2900.0, 20.0, 0.15, math.radians(-22.0))
    add_box(bm_st, 220.0, 620.0, 0.14, 2800.0, 20.0, 0.15, math.radians(24.0))
    add_box(bm_st, 0.0, 1480.0, 0.14, 2700.0, 18.0, 0.15, math.radians(-5.0))
    add_box(bm_st, 0.0, 640.0, 0.14, 2800.0, 18.0, 0.15, math.radians(4.0))
    # Secondary neighborhood streets (irregular spacing so it never looks like a uniform waffle)
    x_streets = [-1380, -1180, -960, -780, -590, -420, -250, 95, 275, 470, 660, 870, 1080, 1290]
    y_streets = [-940, -750, -570, -390, -210, -30, 155, 345, 515, 700, 875, 1340, 1520, 1690]
    for gx in x_streets:
        add_box(bm_st, gx, 380.0, 0.13, 12.0, 2850.0, 0.14, math.radians(rng.uniform(-1.5, 1.5)))
    for gy in y_streets:
        add_box(bm_st, 0.0, gy, 0.13, 3000.0, 12.0, 0.14, math.radians(rng.uniform(-1.5, 1.5)))
    bm_to_object(bm_st, "Streets", m_street, col)

    # 4. Rail yard with fan of parallel tracks
    bm_yard = bmesh.new()
    add_box(bm_yard, RAIL_CX, RAIL_CY, 0.22, 1140.0, 215.0, 0.30, RAIL_ANG)
    for dist_m, ln in [(-960.0, 860.0), (960.0, 860.0)]:
        wx = RAIL_CX + dist_m * RAIL_CA
        wy = RAIL_CY + dist_m * RAIL_SA
        add_box(bm_yard, wx, wy, 0.22, ln, 46.0, 0.30, RAIL_ANG)
    bm_to_object(bm_yard, "RailBallast", m_ballast, col)

    bm_rails = bmesh.new()
    for i in range(-6, 7):
        ly = i * 15.5
        wx = RAIL_CX - ly * RAIL_SA
        wy = RAIL_CY + ly * RAIL_CA
        track_len = 1080.0 - abs(i) * 44.0
        add_box(bm_rails, wx, wy, 0.55, track_len, 2.4, 0.65, RAIL_ANG)
    for ly in (-10.0, 10.0):
        wx = RAIL_CX - ly * RAIL_SA
        wy = RAIL_CY + ly * RAIL_CA
        add_box(bm_rails, wx, wy, 0.55, 2900.0, 2.4, 0.65, RAIL_ANG)
    bm_to_object(bm_rails, "RailTracks", m_rail, col)

    # 5. Winding river + embankments + ONE bridge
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

    # ONE prominent bridge across the river at BRIDGE_X
    by = river_center_y(BRIDGE_X)
    bhw = river_half_width(BRIDGE_X)
    span = bhw * 2.0 + 46.0
    add_box(bm_emb, BRIDGE_X, by, 5.0, 26.0, span, 3.2, 0.0)
    add_box(bm_emb, BRIDGE_X - 11.5, by, 8.2, 2.5, span, 3.8, 0.0)
    add_box(bm_emb, BRIDGE_X + 11.5, by, 8.2, 2.5, span, 3.8, 0.0)
    for py_off in (-bhw * 0.55, 0.0, bhw * 0.55):
        add_box(bm_emb, BRIDGE_X, by + py_off, 0.0, 32.0, 10.0, 6.0, 0.0)
    bm_to_object(bm_emb, "RiverBanksAndBridge", m_concrete, col)

    # 6. Factory sheds with saw-tooth roofs, varied terraced streets, burned ruins, gasometer, chimneys
    bm_factory = bmesh.new()
    bm_terrace = bmesh.new()
    bm_ruin = bmesh.new()
    bm_core = bmesh.new()
    bm_metal = bmesh.new()

    # Large industrial factory complexes with prominent saw-tooth roofs
    hero_factories = [
        # BLAZE_A heavy works
        (-190.0, 750.0, 185.0, 88.0, 14.0, 7.0, 6, math.radians(-4.0)),
        (-55.0, 855.0, 150.0, 72.0, 13.0, 6.5, 5, 0.0),
        (-335.0, 810.0, 160.0, 74.0, 13.0, 6.5, 5, math.radians(6.0)),
        # North-bank industrial works (clearly visible in nose view!)
        (-520.0, 1310.0, 200.0, 92.0, 15.0, 7.5, 7, math.radians(-8.0)),
        (-280.0, 1380.0, 175.0, 78.0, 14.0, 7.0, 6, math.radians(-4.0)),
        (-125.0, 1475.0, 165.0, 74.0, 14.0, 6.8, 5, 0.0),
        (560.0, 1350.0, 205.0, 88.0, 15.0, 7.2, 7, RAIL_ANG),
        (320.0, 1420.0, 165.0, 76.0, 14.0, 6.5, 5, RAIL_ANG),
        (110.0, 1400.0, 150.0, 70.0, 13.0, 6.2, 5, math.radians(5.0)),
        (-760.0, 1070.0, 175.0, 80.0, 14.0, 6.8, 6, math.radians(10.0)),
        (800.0, 1200.0, 170.0, 78.0, 14.0, 6.5, 5, RAIL_ANG),
        # Mid & south industrial works
        (-450.0, 480.0, 180.0, 82.0, 14.0, 6.8, 6, math.radians(-6.0)),
        (250.0, 530.0, 170.0, 76.0, 13.0, 6.5, 5, RAIL_ANG),
        (-95.0, 190.0, 165.0, 74.0, 13.0, 6.5, 5, 0.0),
        (330.0, -230.0, 175.0, 78.0, 14.0, 6.8, 6, math.radians(-12.0)),
    ]
    for fx, fy, sx, sy, wh, th, bays, ang in hero_factories:
        if dist_to_river(fx, fy) < river_half_width(fx) + 34.0 or in_rail_yard(fx, fy) or near_gasometer(fx, fy):
            continue
        fp = fire_proximity(fx, fy)
        if fp > 0.65 and rng.random() < 0.50:
            add_hollow_ruin(bm_ruin, bm_core, fx, fy, 0.0, sx * 0.90, sy * 0.90, wh * 0.80, ang)
        else:
            add_sawtooth_shed(bm_factory, fx, fy, 0.0, sx, sy, wh, th, bays, ang)

    # Freight & engine sheds flanking the rail yard
    for lx in (-390.0, -140.0, 135.0, 390.0):
        for ly in (-128.0, 128.0):
            wx = RAIL_CX + lx * RAIL_CA - ly * RAIL_SA
            wy = RAIL_CY + lx * RAIL_SA + ly * RAIL_CA
            if dist_to_river(wx, wy) < river_half_width(wx) + 30.0:
                continue
            fp = fire_proximity(wx, wy)
            if fp > 0.58:
                add_hollow_ruin(bm_ruin, bm_core, wx, wy, 0.0, 152.0, 32.0, 11.0, RAIL_ANG)
            else:
                add_sawtooth_shed(bm_factory, wx, wy, 0.0, 158.0, 34.0, 11.0, 4.8, 5, RAIL_ANG)

    # Secondary industrial sheds in yards
    for _ in range(90):
        cx = rng.uniform(-1450.0, 1450.0)
        cy = rng.uniform(-780.0, 1650.0)
        if town_density(cx, cy) < 0.22:
            continue
        if dist_to_river(cx, cy) < river_half_width(cx) + 42.0 or in_rail_yard(cx, cy, 35.0) or near_gasometer(cx, cy, 88.0):
            continue
        if abs(cx - BRIDGE_X) < 42.0:
            continue
        sx = rng.uniform(68.0, 136.0)
        sy = rng.uniform(32.0, 58.0)
        wh = rng.uniform(10.0, 15.0)
        bays = rng.randint(3, 6)
        ang = rng.choice([0.0, math.pi * 0.5, RAIL_ANG, math.radians(-18.0)])
        fp = fire_proximity(cx, cy)
        if fp > 0.62 and rng.random() < 0.55:
            add_hollow_ruin(bm_ruin, bm_core, cx, cy, 0.0, sx * 0.88, sy * 0.88, wh * 0.78, ang)
        else:
            add_sawtooth_shed(bm_factory, cx, cy, 0.0, sx, sy, wh, rng.uniform(4.2, 6.8), bays, ang)

    # Varied terraced street quarters (irregular parcels, varied angles, row-houses & inner sheds)
    for ix in range(len(x_streets) - 1):
        for iy in range(len(y_streets) - 1):
            x0, x1 = x_streets[ix], x_streets[ix + 1]
            y0, y1 = y_streets[iy], y_streets[iy + 1]
            cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            bw, bh = (x1 - x0) - 24.0, (y1 - y0) - 24.0
            if bw < 60.0 or bh < 60.0:
                continue
            dens = town_density(cx, cy)
            if dens < 0.14 or rng.random() > (0.25 + 0.75 * dens):
                continue
            if dist_to_river(cx, cy) < river_half_width(cx) + 62.0 or in_rail_yard(cx, cy, 50.0) or near_gasometer(cx, cy, 92.0):
                continue
            if abs(cx - BRIDGE_X) < 52.0:
                continue

            # Mix block archetypes: 0 = row-house terraces, 1 = L/U courtyard block, 2 = dense parallel rows
            archetype = rng.choices([0, 1, 2], weights=[0.42, 0.36, 0.22])[0]
            block_ang = math.radians(rng.uniform(-4.5, 4.5))
            if cy > river_center_y(cx):
                block_ang += math.radians(-6.0 if cx < 0 else 8.0)

            parts = []
            if archetype == 0:
                # 2 or 3 parallel terraced rows with varied lengths
                n_rows = 3 if bh > 130.0 else 2
                for r_i in range(n_rows):
                    ry_off = -bh * 0.36 + (bh * 0.72) * (r_i / max(1, n_rows - 1))
                    # Split row into 2 terraced segments with varied heights
                    split = rng.uniform(-0.15, 0.15) * bw
                    l1 = bw * 0.5 + split - 4.0
                    l2 = bw * 0.5 - split - 4.0
                    parts.append((-bw * 0.5 + l1 * 0.5, ry_off, l1, rng.uniform(16.0, 22.0), 0.0))
                    parts.append((bw * 0.5 - l2 * 0.5, ry_off, l2, rng.uniform(16.0, 22.0), 0.0))
            elif archetype == 1:
                # Partial perimeter block (2 or 3 wings + an inner workshop shed)
                dep = rng.uniform(18.0, 23.0)
                wings = [
                    (0.0, -bh * 0.5 + dep * 0.5, bw * rng.uniform(0.82, 0.98), dep, 0.0),
                    (0.0, bh * 0.5 - dep * 0.5, bw * rng.uniform(0.82, 0.98), dep, 0.0),
                    (-bw * 0.5 + dep * 0.5, 0.0, bh - 2 * dep, dep, math.pi * 0.5),
                    (bw * 0.5 - dep * 0.5, 0.0, bh - 2 * dep, dep, math.pi * 0.5),
                ]
                for w_spec in wings:
                    if rng.random() > 0.24:
                        parts.append(w_spec)
                # Inner courtyard shed
                if rng.random() < 0.65:
                    parts.append((rng.uniform(-16, 16), rng.uniform(-14, 14), bw * 0.36, bh * 0.24, 0.0))
            else:
                # Vertical terraced rows along N-S street
                n_cols = 3 if bw > 135.0 else 2
                for c_i in range(n_cols):
                    rx_off = -bw * 0.36 + (bw * 0.72) * (c_i / max(1, n_cols - 1))
                    parts.append((rx_off, 0.0, bh * rng.uniform(0.76, 0.94), rng.uniform(17.0, 22.0), math.pi * 0.5))

            ca_b, sa_b = math.cos(block_ang), math.sin(block_ang)
            for ox, oy, slen, sdep, sang in parts:
                wx, wy = _rot(ox, oy, cx, cy, ca_b, sa_b)
                if dist_to_river(wx, wy) < river_half_width(wx) + 26.0:
                    continue
                wh = rng.uniform(9.0, 15.5)
                rh = rng.uniform(3.8, 6.2)
                fp = fire_proximity(wx, wy)
                if fp > 0.54 and rng.random() < (0.45 + 0.45 * fp):
                    add_hollow_ruin(bm_ruin, bm_core, wx, wy, 0.0, slen * 0.94, sdep, wh * 0.80, block_ang + sang)
                else:
                    add_pitched_block(bm_terrace, wx, wy, 0.0, slen * 0.96, sdep, wh, rh, block_ang + sang)

    # Prominent gasometer + companion storage tanks
    add_gasometer(bm_metal, GASOMETER_XY[0], GASOMETER_XY[1], 0.0, radius=44.0, height=34.0)
    for ox, oy, tr in [(-70.0, -48.0, 18.0), (-22.0, -68.0, 16.0), (58.0, -46.0, 20.0)]:
        tx, ty = GASOMETER_XY[0] + ox, GASOMETER_XY[1] + oy
        if dist_to_river(tx, ty) > river_half_width(tx) + 22.0:
            add_cylinder(bm_metal, tx, ty, 0.0, tr, tr, 18.0, segs=20, cap_top=True)

    # Tall tapered industrial chimneys
    chimneys = [
        (-255.0, 775.0, 68.0),
        (-95.0, 820.0, 62.0),
        (-470.0, 1270.0, 74.0),
        (-310.0, 1340.0, 64.0),
        (135.0, 1355.0, 66.0),
        (520.0, 1300.0, 72.0),
        (640.0, 1210.0, 60.0),
        (-710.0, 1060.0, 66.0),
        (360.0, 910.0, 58.0),
        (-420.0, 510.0, 64.0),
        (210.0, 505.0, 60.0),
        (-135.0, 175.0, 58.0),
    ]
    for chx, chy, chh in chimneys:
        if dist_to_river(chx, chy) > river_half_width(chx) + 18.0:
            add_cylinder(bm_metal, chx, chy, 0.0, 7.2, 3.8, chh, segs=14, cap_top=True)

    bm_to_object(bm_factory, "FactorySheds", m_factory, col)
    bm_to_object(bm_terrace, "TerracedStreets", m_terrace, col)
    bm_to_object(bm_ruin, "BurnedRuins", m_ruin, col)
    bm_to_object(bm_core, "FireCores", m_core, col)
    bm_to_object(bm_metal, "GasometerAndChimneys", m_metal, col)

    # 7. Glow-pass-only lights, blaze cores, and incendiary carpets
    if glow_pass:
        bm_blazes = bmesh.new()
        for idx, (fx, fy, rad, inten, is_major) in enumerate(BURNING_SITES):
            # Tight, low fire point light: lights immediate blocks & casts long dark shadows
            # while leaving unburned districts dark.
            ld = bpy.data.lights.new(f"FireLight_{idx}", type="POINT")
            ld.color = (1.0, 1.0, 1.0)
            ld.energy = (1.9e6 if is_major else 4.8e5) * inten
            ld.shadow_soft_size = rad * 0.24
            lo = bpy.data.objects.new(f"FireLight_{idx}", ld)
            lo.location = (fx, fy, 24.0 if is_major else 17.0)
            col.objects.link(lo)

            # Irregular burning building pockets inside the blaze
            n_pockets = 10 if is_major else 4
            for _ in range(n_pockets):
                ang = rng.uniform(0.0, math.tau)
                d = (rng.random() ** 0.78) * rad * (0.55 if is_major else 0.42)
                px = fx + math.cos(ang) * d
                py = fy + math.sin(ang) * d
                if dist_to_river(px, py) < river_half_width(px) + 6.0:
                    continue
                psx = rng.uniform(14.0, 36.0) if is_major else rng.uniform(10.0, 24.0)
                psy = rng.uniform(12.0, 30.0) if is_major else rng.uniform(9.0, 20.0)
                add_box(bm_blazes, px, py, 2.5, psx, psy, 2.0, rng.uniform(0.0, math.pi))
        bm_to_object(bm_blazes, "BlazeCores", make_emission_mat("BlazeCoreEmis", (1.0, 1.0, 1.0), strength=4.0), col)

        # Incendiary carpet: dense speckled sheets of crisp white-orange dots in stick-drop swaths
        bm_inc = bmesh.new()
        swaths = [
            # Prominent carpets in the nose view (like reference/target-frames/nose.jpg)
            (-260.0, 1080.0, 220.0, 95.0, math.radians(-14.0), 420),
            (360.0, 1260.0, 240.0, 105.0, math.radians(16.0), 440),
            (-150.0, 770.0, 200.0, 95.0, math.radians(-10.0), 310),
            (220.0, 1040.0, 200.0, 95.0, math.radians(18.0), 300),
            (-580.0, 1290.0, 180.0, 85.0, math.radians(-18.0), 210),
            (620.0, 1340.0, 180.0, 85.0, math.radians(14.0), 210),
            (-100.0, 1470.0, 190.0, 85.0, math.radians(-8.0), 190),
            # Mid & aft town carpets (for rear turret & wide views)
            (-360.0, 480.0, 210.0, 95.0, math.radians(-15.0), 200),
            (240.0, 460.0, 190.0, 90.0, math.radians(12.0), 170),
            (-180.0, -240.0, 210.0, 95.0, math.radians(-20.0), 160),
            (220.0, -320.0, 190.0, 90.0, math.radians(15.0), 150),
        ]
        for sx, sy, spread_u, spread_v, ang, count in swaths:
            ca, sa = math.cos(ang), math.sin(ang)
            for _ in range(count):
                u = rng.gauss(0.0, spread_u * 0.42)
                v = rng.gauss(0.0, spread_v * 0.42)
                px = sx + u * ca - v * sa
                py = sy + u * sa + v * ca
                if abs(px) > HALF - 120.0 or abs(py) > HALF - 120.0:
                    continue
                if dist_to_river(px, py) < river_half_width(px) + 5.0:
                    continue
                sz = rng.uniform(3.4, 7.2)
                add_box(bm_inc, px, py, 24.0, sz, sz, 0.8, rng.uniform(0.0, math.pi))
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

    # Cool directional moonlight so dark roofs, saw-tooth ridges, rail tracks,
    # gasometer, bridge, scorched black scars, and the faint moonlit river read clearly.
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

    # Shader matching bomb-ground.js Push 2: dark blackout base + rich fire glow + horizon fade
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

    # Keep base night color dark so unlit districts stay blacked-out
    base_dim = nt.nodes.new("ShaderNodeVectorMath")
    base_dim.operation = "SCALE"
    base_dim.inputs["Scale"].default_value = 0.55

    # Map greyscale glow [0..1] to deep crimson -> fire orange -> hot gold-white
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

    # Intensity scale so bright cores and incendiary dots pop sharply against dark blocks
    mul_glow = nt.nodes.new("ShaderNodeVectorMath")
    mul_glow.operation = "SCALE"
    mul_glow.inputs["Scale"].default_value = 2.0

    add_col = nt.nodes.new("ShaderNodeVectorMath")
    add_col.operation = "ADD"

    # Radial horizon fade near plane edge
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

# 1. ground-color.jpg (RGB, <= 2 MB)
col = Image.open({color_png!r}).convert("RGB")
col.save({OUT_COLOR_JPG!r}, "JPEG", quality=88, optimize=True)

# 2. ground-glow.jpg (Greyscale L, <= 2 MB)
glow = Image.open({glow_png!r}).convert("L")
glow.save({OUT_GLOW_JPG!r}, "JPEG", quality=88, optimize=True)

# 3. mock-maps.jpg (side-by-side 1608x800, <= 300 KB)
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

# 4. mock-ground.jpg (<= 300 KB)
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

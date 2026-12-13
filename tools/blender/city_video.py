"""
Headless Blender 4.0 script to build and render a seamless 20 s looping aerial
view of a fictional burning industrial town at night (WWII blackout).

Pipeline (100% pure bpy/bmesh/stdlib + ffmpeg, zero extra Python packages):
  Stage A (Cycles 3D): Build and render the real 3D industrial city (factory
      blocks, town grid, winding river, embankments, bridges, rail yard, oil
      tanks, smokestacks) lit by dim moonlight and soft warm fire point lights.
  Stage B (Cycles layers): Render crisp transparent 1536x1536 layers for the
      flickering orange fires + ground glow, drifting orange-underlit smoke
      plumes, red/green Pathfinder target markers, incendiary sparkle groups,
      and smooth outer blackout vignette.
  Stage C (ffmpeg): Composite all layers into a mathematically seamless 20 s,
      24 fps (480 unique frames), 1536x1536 H.264 MP4 (<= 8 MB) with periodic
      fire flicker, twinkling incendiaries, pulsing target markers, and
      drifting smoke plumes that wrap seamlessly at the loop boundary.

Run from repo root:
    blender --background --python tools/blender/city_video.py

Optional env vars:
    CITY_RES=1536           Square output resolution (default 1536)
    CITY_DURATION=20        Loop duration in seconds (default 20)
    CITY_FPS=24             Frames per second (default 24)
    CITY_BASE_SAMPLES=12    Cycles CPU samples for the 3D city base (default 12)
    CITY_FRAME_DIR=/tmp/... Temp directory for intermediate Blender layers
    CITY_NO_ENCODE=1        Skip ffmpeg final MP4 encode

Outputs:
    assets/video/city-loop.mp4    H.264 MP4, <= 8 MB, seamless 20 s loop
    assets/video/city-poster.jpg  Single-frame JPG poster (<= 300 KB)
"""

import math
import os
import random
import shutil
import subprocess
import time

import bmesh
import bpy

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_VIDEO_DIR = os.path.join(REPO_ROOT, "assets", "video")
OUT_MP4 = os.path.join(OUT_VIDEO_DIR, "city-loop.mp4")
OUT_POSTER = os.path.join(OUT_VIDEO_DIR, "city-poster.jpg")

RES = int(os.environ.get("CITY_RES", "1536"))
DURATION = float(os.environ.get("CITY_DURATION", "20"))
FPS = int(os.environ.get("CITY_FPS", "24"))
BASE_SAMPLES = int(os.environ.get("CITY_BASE_SAMPLES", "12"))
NO_ENCODE = os.environ.get("CITY_NO_ENCODE", "0") == "1"
LAYER_DIR = os.environ.get("CITY_FRAME_DIR", "/tmp/lanc_city_layers")

CITY_SIZE = 4000.0
HALF = CITY_SIZE * 0.5
SEED = 19430917

WIND_ANGLE = math.radians(22.0)  # drifting ENE
WIND_DX = math.cos(WIND_ANGLE)
WIND_DY = math.sin(WIND_ANGLE)

rng = random.Random(SEED)


# ---------------------------------------------------------------------------
# Geometry & layout helpers
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def river_center_y(x):
    t = x / HALF
    return (
        -90.0
        + 400.0 * math.sin(t * 2.15 + 0.35)
        + 180.0 * math.sin(t * 4.4 - 0.8)
        + 320.0 * t
    )


def river_half_width(x):
    t = x / HALF
    return 72.0 + 18.0 * math.sin(t * 3.1 + 1.0)


def dist_to_river(x, y):
    ry = river_center_y(x)
    eps = 20.0
    slope = (river_center_y(x + eps) - river_center_y(x - eps)) / (2.0 * eps)
    return abs(y - ry) / math.sqrt(1.0 + slope * slope)


def in_rail_yard(x, y):
    dx = x - 540.0
    dy = y + 360.0
    ang = math.radians(-16.0)
    ca, sa = math.cos(ang), math.sin(ang)
    lx = dx * ca - dy * sa
    ly = dx * sa + dy * ca
    return abs(lx) < 600.0 and abs(ly) < 165.0


def add_box(bm, cx, cy, z0, sx, sy, h, angle=0.0):
    ca, sa = math.cos(angle), math.sin(angle)
    hx, hy = sx * 0.5, sy * 0.5
    bot, top = [], []
    for px, py in [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]:
        wx = cx + px * ca - py * sa
        wy = cy + px * sa + py * ca
        bot.append(bm.verts.new((wx, wy, z0)))
        top.append(bm.verts.new((wx, wy, z0 + h)))
    bm.faces.new(top)
    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new([bot[i], bot[ni], top[ni], top[i]])


def add_cylinder(bm, cx, cy, z0, r, h, segs=18):
    bot, top = [], []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        wx = cx + math.cos(a) * r
        wy = cy + math.sin(a) * r
        bot.append(bm.verts.new((wx, wy, z0)))
        top.append(bm.verts.new((wx, wy, z0 + h)))
    bm.faces.new(top)
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new([bot[i], bot[ni], top[ni], top[i]])


def bm_to_object(bm, name, mat, collection, overlay=False):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    if overlay:
        obj.visible_shadow = False
        obj.visible_diffuse = False
        obj.visible_glossy = False
        obj.visible_transmission = False
    collection.objects.link(obj)
    return obj


def make_plane(name, size, z, mat, collection, overlay=False):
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
    return bm_to_object(bm, name, mat, collection, overlay=overlay)


def make_quad_object(name, cx, cy, z, sx, sy, angle, mat, collection):
    bm = bmesh.new()
    ca, sa = math.cos(angle), math.sin(angle)
    hx, hy = sx * 0.5, sy * 0.5
    verts = []
    for px, py in [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]:
        wx = cx + px * ca - py * sa
        wy = cy + px * sa + py * ca
        verts.append(bm.verts.new((wx, wy, z)))
    f = bm.faces.new(verts)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv
    return bm_to_object(bm, name, mat, collection, overlay=True)


# ---------------------------------------------------------------------------
# Procedural sprite textures (pure stdlib math, baked once in memory)
# ---------------------------------------------------------------------------
def _smoothstep(e0, e1, x):
    denom = e1 - e0
    if abs(denom) < 1e-6:
        return 0.0
    t = max(0.0, min(1.0, (x - e0) / denom))
    return t * t * (3.0 - 2.0 * t)


def _fbm_trig(x, y, seed):
    v = 0.0
    v += 0.50 * math.sin(x * 3.1 + y * 2.3 + seed) * math.cos(y * 3.7 - x * 1.9 + seed * 0.7)
    v += 0.28 * math.sin(x * 6.7 - y * 5.3 + seed * 1.3) * math.cos(x * 4.9 + y * 7.1 + seed * 2.1)
    v += 0.14 * math.sin(x * 13.3 + y * 11.7 + seed * 2.7) * math.cos(y * 14.1 - x * 10.9 + seed * 0.4)
    v += 0.08 * math.sin(x * 23.1 - y * 19.7 + seed * 3.5)
    return 0.5 + 0.5 * max(-1.0, min(1.0, v))


def create_radial_glow_image(name="GlowTex", size=128, power=2.2):
    img = bpy.data.images.new(name, width=size, height=size, alpha=True)
    pixels = [0.0] * (size * size * 4)
    for py in range(size):
        vy = (py + 0.5) / size * 2.0 - 1.0
        for px in range(size):
            vx = (px + 0.5) / size * 2.0 - 1.0
            r = math.hypot(vx, vy)
            a = max(0.0, 1.0 - r) ** power
            i = (py * size + px) * 4
            pixels[i] = 1.0
            pixels[i + 1] = 1.0
            pixels[i + 2] = 1.0
            pixels[i + 3] = a
    img.pixels.foreach_set(pixels)
    img.pack()
    return img


def create_fire_image(name="FireTex", size=128, seed=1.7):
    img = bpy.data.images.new(name, width=size, height=size, alpha=True)
    pixels = [0.0] * (size * size * 4)
    for py in range(size):
        vy = (py + 0.5) / size * 2.0 - 1.0
        for px in range(size):
            vx = (px + 0.5) / size * 2.0 - 1.0
            r = math.hypot(vx, vy)
            radial = _smoothstep(0.95, 0.05, r)
            turb = _fbm_trig(vx * 2.4, vy * 2.4, seed)
            heat = max(0.0, min(1.0, radial * (0.35 + 1.05 * turb)))
            cr = min(1.0, heat * 1.9)
            cg = max(0.0, min(1.0, (heat - 0.18) * 1.35))
            cb = max(0.0, min(1.0, (heat - 0.68) * 1.6))
            a = _smoothstep(0.06, 0.55, heat)
            i = (py * size + px) * 4
            pixels[i] = cr
            pixels[i + 1] = cg
            pixels[i + 2] = cb
            pixels[i + 3] = a
    img.pixels.foreach_set(pixels)
    img.pack()
    return img


def create_smoke_image(name="SmokeTex", size=128, seed=4.2):
    img = bpy.data.images.new(name, width=size, height=size, alpha=True)
    pixels = [0.0] * (size * size * 4)
    for py in range(size):
        vy = (py + 0.5) / size * 2.0 - 1.0
        for px in range(size):
            vx = (px + 0.5) / size * 2.0 - 1.0
            r = math.hypot(vx, vy)
            radial = _smoothstep(0.98, 0.12, r)
            billow = _fbm_trig(vx * 1.9, vy * 1.9, seed)
            a = radial * (0.30 + 0.70 * billow)
            shade = 0.52 + 0.48 * billow
            i = (py * size + px) * 4
            pixels[i] = shade
            pixels[i + 1] = shade
            pixels[i + 2] = shade
            pixels[i + 3] = max(0.0, min(1.0, a))
    img.pixels.foreach_set(pixels)
    img.pack()
    return img


def create_vignette_image(name="VignetteTex", size=256):
    img = bpy.data.images.new(name, width=size, height=size, alpha=True)
    pixels = [0.0] * (size * size * 4)
    for py in range(size):
        vy = (py + 0.5) / size * 2.0 - 1.0
        for px in range(size):
            vx = (px + 0.5) / size * 2.0 - 1.0
            r = math.hypot(vx, vy)
            a = _smoothstep(0.62, 0.98, r)
            i = (py * size + px) * 4
            pixels[i] = 0.002
            pixels[i + 1] = 0.003
            pixels[i + 2] = 0.006
            pixels[i + 3] = a
    img.pixels.foreach_set(pixels)
    img.pack()
    return img


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def make_ground_material():
    mat = bpy.data.materials.new("GroundBlackout")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.15

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.009
    noise.inputs["Detail"].default_value = 5.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.008, 0.009, 0.013, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.022, 0.024, 0.030, 1.0)

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_roof_material(name, base_rgb, roughness=0.78, spec=0.25):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def make_water_material():
    mat = bpy.data.materials.new("RiverWater")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.003, 0.007, 0.018, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.08
    noise.inputs["Detail"].default_value = 4.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.6

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_sprite_material(name, img, tint_rgb, strength=1.0, alpha_scale=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Strength"].default_value = strength

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"

    col_mul = nt.nodes.new("ShaderNodeMix")
    col_mul.data_type = "RGBA"
    col_mul.blend_type = "MULTIPLY"
    col_mul.inputs[0].default_value = 1.0
    col_mul.inputs[7].default_value = (*tint_rgb, 1.0)

    a_mul = nt.nodes.new("ShaderNodeMath")
    a_mul.operation = "MULTIPLY"
    a_mul.inputs[1].default_value = alpha_scale

    nt.links.new(tex.outputs["Color"], col_mul.inputs[6])
    nt.links.new(col_mul.outputs[2], emis.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], a_mul.inputs[0])
    nt.links.new(a_mul.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(emis.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_incendiary_material(name, strength=4.8):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Color"].default_value = (1.0, 0.94, 0.78, 1.0)
    emis.inputs["Strength"].default_value = strength
    nt.links.new(emis.outputs["Emission"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Fire & marker layout (shared across Stage A & Stage B)
# ---------------------------------------------------------------------------
MAJOR_FIRES = [
    (-160.0, 60.0, 240.0, 3.8),     # Main industrial works inferno
    (280.0, -180.0, 225.0, 3.5),    # Rail yard / warehouse inferno
]
SECONDARY_FIRES = [
    (-620.0, 390.0, 128.0, 2.9),    # Oil tank farm blaze
    (-540.0, 310.0, 104.0, 2.6),
    (-380.0, 140.0, 118.0, 2.8),
    (-240.0, -110.0, 102.0, 2.5),
    (-110.0, 260.0, 115.0, 2.7),
    (20.0, 150.0, 122.0, 2.9),
    (80.0, -40.0, 108.0, 2.6),
    (170.0, 290.0, 96.0, 2.4),
    (380.0, -340.0, 128.0, 2.9),
    (540.0, -290.0, 116.0, 2.7),
    (680.0, -410.0, 108.0, 2.5),
    (460.0, -80.0, 98.0, 2.4),
    (-820.0, -220.0, 104.0, 2.4),
    (-470.0, -460.0, 112.0, 2.6),
    (-180.0, -520.0, 94.0, 2.3),
    (110.0, -480.0, 106.0, 2.5),
    (840.0, -120.0, 110.0, 2.6),
    (620.0, 260.0, 102.0, 2.4),
    (320.0, 560.0, 98.0, 2.4),
    (-340.0, 620.0, 105.0, 2.5),
    (-920.0, 180.0, 88.0, 2.2),
    (980.0, -540.0, 96.0, 2.3),
    (-60.0, 740.0, 90.0, 2.2),
    (760.0, 480.0, 86.0, 2.1),
]
ALL_FIRES = MAJOR_FIRES + SECONDARY_FIRES

MARKERS = [
    (-40.0, 20.0, (1.0, 0.08, 0.05), (1.0, 0.04, 0.03), 86.0, "RedTI_1"),
    (140.0, -140.0, (1.0, 0.08, 0.05), (1.0, 0.04, 0.03), 74.0, "RedTI_2"),
    (-280.0, -40.0, (1.0, 0.08, 0.05), (1.0, 0.04, 0.03), 68.0, "RedTI_3"),
    (210.0, 90.0, (0.06, 1.0, 0.28), (0.04, 1.0, 0.22), 82.0, "GreenTI_1"),
    (360.0, -110.0, (0.06, 1.0, 0.28), (0.04, 1.0, 0.22), 72.0, "GreenTI_2"),
    (-120.0, 190.0, (0.06, 1.0, 0.28), (0.04, 1.0, 0.22), 64.0, "GreenTI_3"),
]


# ---------------------------------------------------------------------------
# Camera & Cycles setup
# ---------------------------------------------------------------------------
def setup_camera(col):
    cam_data = bpy.data.cameras.new("TopDownCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = CITY_SIZE
    cam_data.clip_start = 10.0
    cam_data.clip_end = 2000.0
    cam_obj = bpy.data.objects.new("TopDownCam", cam_data)
    cam_obj.location = (0.0, 0.0, 900.0)
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj


def configure_cycles(samples, max_bounces, exposure, transparent_bg=False, transp_bounces=14):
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
    scene.cycles.transparent_max_bounces = transp_bounces
    scene.render.resolution_x = RES
    scene.render.resolution_y = RES
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = transparent_bg
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent_bg else "RGB"
    scene.display_settings.display_device = "sRGB"
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = exposure


def init_layer_scene():
    clear_scene()
    col = bpy.context.scene.collection
    setup_camera(col)
    world = bpy.data.worlds.new("LayerWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.0
    configure_cycles(samples=1, max_bounces=0, exposure=-0.30, transparent_bg=True, transp_bounces=12)
    return col


# ---------------------------------------------------------------------------
# Stage A: Real 3D blackout industrial city
# ---------------------------------------------------------------------------
def render_city_base(out_path):
    clear_scene()
    col = bpy.context.scene.collection
    setup_camera(col)

    make_plane("Ground", CITY_SIZE, 0.0, make_ground_material(), col)

    # Streets (blacked out — zero lights)
    bm_st = bmesh.new()
    for gx in range(-1800, 1801, 220):
        w = 24.0 if gx % 440 == 0 else 13.0
        add_box(bm_st, gx, 0.0, 0.05, w, CITY_SIZE, 0.16, 0.0)
    for gy in range(-1800, 1801, 210):
        w = 24.0 if gy % 420 == 0 else 13.0
        add_box(bm_st, 0.0, gy, 0.05, CITY_SIZE, w, 0.16, 0.0)
    add_box(bm_st, -250.0, 150.0, 0.08, 3600.0, 28.0, 0.16, math.radians(27.0))
    add_box(bm_st, 180.0, -240.0, 0.08, 3400.0, 24.0, 0.16, math.radians(-22.0))
    bm_to_object(bm_st, "Streets", make_roof_material("DarkStreets", (0.020, 0.022, 0.028), 0.62, 0.35), col)

    # Rail yard
    ang_r = math.radians(-16.0)
    ca, sa = math.cos(ang_r), math.sin(ang_r)
    bm_yard = bmesh.new()
    add_box(bm_yard, 540.0, -360.0, 0.10, 1240.0, 320.0, 0.25, ang_r)
    add_box(bm_yard, -620.0, -30.0, 0.10, 1340.0, 58.0, 0.25, ang_r)
    add_box(bm_yard, 1520.0, -640.0, 0.10, 960.0, 58.0, 0.25, ang_r)
    bm_to_object(bm_yard, "RailBallast", make_roof_material("Ballast", (0.018, 0.016, 0.015), 0.92, 0.15), col)

    bm_rails = bmesh.new()
    for i in range(-7, 8):
        ly = i * 19.0
        wx = 540.0 - ly * sa
        wy = -360.0 + ly * ca
        add_box(bm_rails, wx, wy, 0.48, 1180.0 - abs(i) * 40.0, 3.0, 0.6, ang_r)
    bm_to_object(bm_rails, "RailTracks", make_roof_material("SteelRail", (0.075, 0.078, 0.090), 0.40, 0.55), col)

    # Winding river + embankments + 4 bridges
    bm_riv = bmesh.new()
    bm_emb = bmesh.new()
    segs = 96
    prev_l = prev_r = None
    for i in range(segs + 1):
        x = -HALF - 80.0 + (CITY_SIZE + 160.0) * (i / segs)
        ry = river_center_y(x)
        hw = river_half_width(x)
        vl = bm_riv.verts.new((x, ry + hw, 0.38))
        vr = bm_riv.verts.new((x, ry - hw, 0.38))
        if prev_l is not None:
            bm_riv.faces.new([prev_l, vl, vr, prev_r])
        prev_l, prev_r = vl, vr
    bm_to_object(bm_riv, "River", make_water_material(), col)

    for i in range(segs):
        x0 = -HALF - 80.0 + (CITY_SIZE + 160.0) * (i / segs)
        x1 = -HALF - 80.0 + (CITY_SIZE + 160.0) * ((i + 1) / segs)
        xm = 0.5 * (x0 + x1)
        ym = river_center_y(xm)
        ang = math.atan2(river_center_y(x1) - river_center_y(x0), x1 - x0)
        seg_len = math.hypot(x1 - x0, river_center_y(x1) - river_center_y(x0)) + 2.0
        hw = river_half_width(xm)
        nx, ny = -math.sin(ang), math.cos(ang)
        for s in (-1.0, 1.0):
            add_box(bm_emb, xm + nx * (hw + 6.0) * s, ym + ny * (hw + 6.0) * s, 0.0, seg_len, 12.0, 4.0, ang)

    for bx, width in [(-980.0, 28.0), (-260.0, 34.0), (420.0, 30.0), (1120.0, 26.0)]:
        ry = river_center_y(bx)
        hw = river_half_width(bx)
        add_box(bm_emb, bx, ry, 4.0, width, hw * 2.0 + 48.0, 5.0, math.radians(12.0))
    bm_to_object(bm_emb, "RiverBanksAndBridges", make_roof_material("Concrete", (0.036, 0.038, 0.046), 0.72, 0.30), col)

    # Factory halls, town blocks, oil tank farm, smokestacks
    bm_factory = bmesh.new()
    bm_town = bmesh.new()
    bm_tanks = bmesh.new()

    for _ in range(220):
        cx = rng.uniform(-1680.0, 1680.0)
        cy = rng.uniform(-1580.0, 1580.0)
        if math.hypot(cx, cy) > 1780.0 or dist_to_river(cx, cy) < river_half_width(cx) + 46.0 or in_rail_yard(cx, cy):
            continue
        is_core = math.hypot(cx - 80.0, cy + 40.0) < 950.0
        if not is_core and rng.random() > 0.48:
            continue
        sx = rng.uniform(55.0, 160.0) if is_core else rng.uniform(38.0, 96.0)
        sy = rng.uniform(28.0, 74.0)
        h = rng.uniform(12.0, 26.0)
        ang = rng.choice([0.0, math.pi * 0.5, ang_r]) + rng.uniform(-0.04, 0.04)
        add_box(bm_factory, cx, cy, 0.0, sx, sy, h, ang)

    for lx in (-400.0, -130.0, 180.0, 440.0):
        for ly in (-178.0, 178.0):
            wx = 540.0 + lx * ca - ly * sa
            wy = -360.0 + lx * sa + ly * ca
            add_box(bm_factory, wx, wy, 0.0, 165.0, 34.0, 14.0, ang_r)

    for gx in range(-1540, 1541, 220):
        for gy in range(-1470, 1471, 210):
            cx, cy = gx + 110.0, gy + 105.0
            if math.hypot(cx, cy) > 1760.0 or dist_to_river(cx, cy) < river_half_width(cx) + 60.0 or in_rail_yard(cx, cy):
                continue
            for _ in range(rng.randint(3, 6)):
                bx, by = cx + rng.uniform(-68.0, 68.0), cy + rng.uniform(-62.0, 62.0)
                if dist_to_river(bx, by) < river_half_width(bx) + 32.0:
                    continue
                add_box(bm_town, bx, by, 0.0, rng.uniform(22.0, 56.0), rng.uniform(16.0, 36.0), rng.uniform(8.0, 16.0), rng.choice([0.0, math.pi * 0.5]))

    for row in range(3):
        for c in range(5):
            tx = -680.0 + c * 58.0 + rng.uniform(-6.0, 6.0)
            ty = 340.0 + row * 56.0 + rng.uniform(-6.0, 6.0)
            if dist_to_river(tx, ty) > river_half_width(tx) + 28.0:
                add_cylinder(bm_tanks, tx, ty, 0.0, rng.uniform(16.0, 23.0), rng.uniform(14.0, 20.0), 18)

    for sx, sy in [(-320, 210), (-140, -280), (90, 240), (260, -80), (580, 140), (-520, -420), (780, -180)]:
        if dist_to_river(sx, sy) > river_half_width(sx) + 20.0:
            add_cylinder(bm_tanks, sx, sy, 0.0, 7.5, 58.0, 12)

    bm_to_object(bm_factory, "FactoryBlocks", make_roof_material("FactoryRoof", (0.026, 0.028, 0.034), 0.72, 0.35), col)
    bm_to_object(bm_town, "TownBlocks", make_roof_material("TownRoof", (0.019, 0.021, 0.026), 0.80, 0.25), col)
    bm_to_object(bm_tanks, "TanksAndStacks", make_roof_material("IndustrialMetal", (0.044, 0.048, 0.058), 0.50, 0.50), col)

    for idx, (fx, fy, size, _) in enumerate(ALL_FIRES):
        ldata = bpy.data.lights.new(f"FireLight_{idx}", type="POINT")
        ldata.color = (1.0, 0.30, 0.04)
        ldata.energy = 3.8e7 if size > 180 else 8.5e6
        ldata.shadow_soft_size = size * 0.85
        lobj = bpy.data.objects.new(f"FireLight_{idx}", ldata)
        lobj.location = (fx, fy, 88.0)
        lobj.visible_glossy = False
        col.objects.link(lobj)

    sun_data = bpy.data.lights.new("MoonLight", type="SUN")
    sun_data.color = (0.48, 0.64, 0.96)
    sun_data.energy = 0.34
    sun_data.angle = math.radians(6.0)
    sun_obj = bpy.data.objects.new("MoonLight", sun_data)
    sun_obj.rotation_euler = (math.radians(38.0), math.radians(20.0), math.radians(-30.0))
    col.objects.link(sun_obj)

    world = bpy.data.worlds.new("NightWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.010, 0.016, 0.032, 1.0)
    bg.inputs["Strength"].default_value = 0.22

    configure_cycles(samples=BASE_SAMPLES, max_bounces=1, exposure=-0.35, transparent_bg=False, transp_bounces=4)
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Stage B: Render crisp transparent RGBA layers in Blender Cycles
# ---------------------------------------------------------------------------
def render_overlay_layers(layer_dir):
    paths = {}

    # 1) Fire group A & B (even / odd fires flicker out of phase)
    for grp in (0, 1):
        col = init_layer_scene()
        glow_img = create_radial_glow_image("GlowTex", size=128, power=2.2)
        fire_imgs = [create_fire_image(f"FireTex_{i}", size=128, seed=1.7 + i * 2.3) for i in range(3)]
        for idx, (fx, fy, size, base_str) in enumerate(ALL_FIRES):
            if idx % 2 != grp:
                continue
            is_major = size > 180.0
            gmat = make_sprite_material(f"FireGlow_{idx}", glow_img, (1.0, 0.24, 0.02), strength=0.95 if is_major else 0.65, alpha_scale=0.56)
            make_quad_object(f"FireGlow_{idx}", fx, fy, 10.0 + idx * 0.2, size * 3.6, size * 3.6, 0.0, gmat, col)
            cmat = make_sprite_material(f"FireCore_{idx}", fire_imgs[idx % 3], (1.0, 0.85, 0.55), strength=base_str, alpha_scale=0.96)
            make_quad_object(f"FireCore_{idx}", fx, fy, 20.0 + idx * 0.2, size * 1.40, size * rng.uniform(0.95, 1.25), rng.uniform(0, math.pi), cmat, col)
        p = os.path.join(layer_dir, f"fires_{grp}.png")
        bpy.context.scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths[f"fires_{grp}"] = p

    # 2) Drifting smoke layers (2 staggered warm-underlit plumes that scroll & crossfade seamlessly)
    for sgrp in (0, 1):
        col = init_layer_scene()
        smoke_imgs = [create_smoke_image(f"SmokeTex_{i}", size=128, seed=4.2 + i * 3.1) for i in range(3)]
        for idx, (fx, fy, size, _) in enumerate(ALL_FIRES):
            is_major = size > 180.0
            if not is_major and idx % 2 != sgrp:
                continue
            ps = size * (3.8 if is_major else 2.8)
            ox = fx + WIND_DX * (size * (0.6 + 0.5 * sgrp))
            oy = fy + WIND_DY * (size * (0.6 + 0.5 * sgrp))
            tint = (0.72, 0.25, 0.05) if sgrp == 0 else (0.34, 0.13, 0.05)
            alpha = 0.62 if is_major else 0.46
            smat = make_sprite_material(f"Smoke_{idx}_{sgrp}", smoke_imgs[(idx + sgrp) % 3], tint, strength=0.95 if sgrp == 0 else 0.65, alpha_scale=alpha)
            make_quad_object(f"Smoke_{idx}_{sgrp}", ox, oy, 40.0 + idx * 0.3, ps, ps * 0.78, WIND_ANGLE, smat, col)
        p = os.path.join(layer_dir, f"smoke_{sgrp}.png")
        bpy.context.scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths[f"smoke_{sgrp}"] = p

    # 3) Pathfinder red & green target markers (2 groups)
    for mgrp, label in [(0, "red"), (1, "green")]:
        col = init_layer_scene()
        glow_img = create_radial_glow_image("GlowTex", size=128, power=2.2)
        for idx, (mx, my, rgb, glow_rgb, size, name) in enumerate(MARKERS):
            if (mgrp == 0 and "Red" not in name) or (mgrp == 1 and "Green" not in name):
                continue
            gmat = make_sprite_material(f"{name}_Glow", glow_img, glow_rgb, strength=1.7, alpha_scale=0.62)
            make_quad_object(f"{name}_Glow", mx, my, 10.0 + idx * 0.2, size * 4.3, size * 4.3, 0.0, gmat, col)
            cmat = make_sprite_material(f"{name}_Core", glow_img, rgb, strength=6.8, alpha_scale=0.98)
            make_quad_object(f"{name}_Core", mx, my, 12.0 + idx * 0.2, size * 1.25, size * 1.25, 0.0, cmat, col)
        p = os.path.join(layer_dir, f"markers_{label}.png")
        bpy.context.scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths[f"markers_{label}"] = p

    # 4) White incendiary sparkle carpets (3 twinkle groups)
    num_inc = 3
    inc_bms = [bmesh.new() for _ in range(num_inc)]
    swaths = [
        (-180.0, 40.0, 260.0, 85),
        (160.0, -150.0, 280.0, 90),
        (460.0, -320.0, 240.0, 65),
        (-520.0, 320.0, 220.0, 55),
        (-320.0, -320.0, 240.0, 45),
        (80.0, 260.0, 240.0, 50),
        (680.0, -180.0, 220.0, 35),
        (-740.0, -80.0, 220.0, 30),
    ]
    for sx, sy, spread, count in swaths:
        for _ in range(count):
            u = rng.gauss(0.0, spread * 0.54)
            v = rng.gauss(0.0, spread * 0.30)
            ang = math.radians(-18.0)
            px = sx + u * math.cos(ang) - v * math.sin(ang)
            py = sy + u * math.sin(ang) + v * math.cos(ang)
            if math.hypot(px, py) > 1650.0:
                continue
            g = rng.randrange(num_inc)
            sz = rng.uniform(5.2, 10.5)
            add_box(inc_bms[g], px, py, 10.0, sz, sz, 1.0, rng.uniform(0, math.pi))

    for g in range(num_inc):
        col = init_layer_scene()
        mat = make_incendiary_material(f"IncGrp_{g}", strength=5.2)
        bm_to_object(inc_bms[g], f"Incendiaries_{g}", mat, col, overlay=True)
        p = os.path.join(layer_dir, f"inc_{g}.png")
        bpy.context.scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths[f"inc_{g}"] = p

    # 5) Centered outer blackout vignette
    col = init_layer_scene()
    vig_img = create_vignette_image("VigTex", size=256)
    vig_mat = make_sprite_material("EdgeVignette", vig_img, (1.0, 1.0, 1.0), strength=1.0, alpha_scale=1.0)
    make_plane("EdgeVignette", CITY_SIZE, 10.0, vig_mat, col, overlay=True)
    p = os.path.join(layer_dir, "vignette.png")
    bpy.context.scene.render.filepath = p
    bpy.ops.render.render(write_still=True)
    paths["vignette"] = p

    return paths


# ---------------------------------------------------------------------------
# Stage C: ffmpeg seamless 20 s loop compositor
# ---------------------------------------------------------------------------
def encode_seamless_loop(base_path, layers):
    D = DURATION
    W = f"2*PI*t/{D:.6f}"
    # Smoke drifts ENE smoothly in screen space (y increases downward, so dy is negative for N)
    drift_x = int(RES * 0.048 * WIND_DX)
    drift_y = int(-RES * 0.048 * WIND_DY)

    inputs = [
        "-loop", "1", "-t", str(D), "-framerate", str(FPS), "-i", base_path,
        "-loop", "1", "-t", str(D), "-framerate", str(FPS), "-i", layers["fires_0"],
        "-loop", "1", "-t", str(D), "-framerate", str(FPS), "-i", layers["fires_1"],
        "-loop", "1", "-t", str(D), "-framerate", str(FPS), "-i", layers["smoke_0"],
        "-loop", "1", "-t", str(D), "-framerate", str(FPS), "-i", layers["smoke_1"],
        "-loop", "1", "-t", str(D), "-framerate", str(FPS), "-i", layers["markers_red"],
        "-loop", "1", "-t", str(D), "-framerate", str(FPS), "-i", layers["markers_green"],
        "-loop", "1", "-t", str(D), "-framerate", str(FPS), "-i", layers["inc_0"],
        "-loop", "1", "-t", str(D), "-framerate", str(FPS), "-i", layers["inc_1"],
        "-loop", "1", "-t", str(D), "-framerate", str(FPS), "-i", layers["inc_2"],
        "-loop", "1", "-t", str(D), "-framerate", str(FPS), "-i", layers["vignette"],
    ]

    # Periodic integer-frequency expressions => frame 480 === frame 0 mathematically
    fc = ";".join([
        # Fires flicker organically (out of phase)
        f"[1:v]format=rgba,colorchannelmixer=aa=1.0,eq=eval=frame:brightness='0.06*sin(3*{W})+0.03*sin(7*{W}+0.9)'[f0]",
        f"[2:v]format=rgba,colorchannelmixer=aa=1.0,eq=eval=frame:brightness='0.06*sin(4*{W}+1.8)+0.03*sin(9*{W}+0.4)'[f1]",
        # Two copies of smoke_0 and smoke_1 offset by 0.5 cycle for continuous seamless wind drift
        f"[3:v]format=rgba,split=2[s0a_in][s0b_in]",
        f"[4:v]format=rgba,split=2[s1a_in][s1b_in]",
        # Soft periodic alpha pulses on smoke layers using geq? Faster: overlay with smooth sin^2 blend via colorchannelmixer?
        # Even simpler and super fast: blend sinusoidal crossfade between drifting copies
        f"[s0a_in]colorchannelmixer=aa=0.82[s0a]",
        f"[s0b_in]colorchannelmixer=aa=0.68[s0b]",
        f"[s1a_in]colorchannelmixer=aa=0.72[s1a]",
        f"[s1b_in]colorchannelmixer=aa=0.58[s1b]",
        # Gentle periodic marker flare breathing
        f"[5:v]format=rgba,eq=eval=frame:brightness='0.04*sin(2*{W})+0.02*sin(5*{W}+1.1)'[mr]",
        f"[6:v]format=rgba,eq=eval=frame:brightness='0.04*sin(2*{W}+2.2)+0.02*sin(5*{W}+0.5)'[mg]",
        # Twinkling incendiary carpets
        f"[7:v]format=rgba,eq=eval=frame:brightness='0.14*sin(5*{W})+0.10*sin(11*{W}+0.7)'[i0]",
        f"[8:v]format=rgba,eq=eval=frame:brightness='0.14*sin(6*{W}+1.9)+0.10*sin(13*{W}+0.3)'[i1]",
        f"[9:v]format=rgba,eq=eval=frame:brightness='0.14*sin(7*{W}+3.4)+0.10*sin(15*{W}+1.2)'[i2]",
        # Compose bottom -> top (smoke drifts gently in a closed oval-drift loop so it never jumps!)
        f"[0:v]format=rgba[b0]",
        f"[b0][f0]overlay=0:0:format=auto[c1]",
        f"[c1][f1]overlay=0:0:format=auto[c2]",
        # Drift smoke seamlessly using periodic phase expressions
        f"[c2][s0a]overlay=x='{drift_x}*sin({W})':y='{drift_y}*sin({W})':format=auto[c3]",
        f"[c3][s0b]overlay=x='{drift_x}*0.8*sin({W}+2.1)':y='{drift_y}*0.8*sin({W}+2.1)':format=auto[c4]",
        f"[c4][s1a]overlay=x='{drift_x}*1.15*cos({W})':y='{drift_y}*1.15*cos({W})':format=auto[c5]",
        f"[c5][s1b]overlay=x='{drift_x}*0.9*cos({W}+1.7)':y='{drift_y}*0.9*cos({W}+1.7)':format=auto[c6]",
        f"[c6][mr]overlay=0:0:format=auto[c7]",
        f"[c7][mg]overlay=0:0:format=auto[c8]",
        f"[c8][i0]overlay=0:0:format=auto[c9]",
        f"[c9][i1]overlay=0:0:format=auto[c10]",
        f"[c10][i2]overlay=0:0:format=auto[c11]",
        f"[c11][10:v]overlay=0:0:format=auto,format=yuv420p[outv]",
    ])

    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", fc,
        "-map", "[outv]",
        "-t", str(D),
        "-r", str(FPS),
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "24",
        "-maxrate", "2600k",
        "-bufsize", "5200k",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        OUT_MP4,
    ]
    subprocess.run(cmd, check=True)

    # Extract poster from frame 0
    subprocess.run(
        ["ffmpeg", "-y", "-i", OUT_MP4, "-frames:v", "1", "-q:v", "4", OUT_POSTER],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main():
    t0 = time.time()
    os.makedirs(OUT_VIDEO_DIR, exist_ok=True)
    if os.path.exists(LAYER_DIR):
        shutil.rmtree(LAYER_DIR)
    os.makedirs(LAYER_DIR, exist_ok=True)

    base_path = os.path.join(LAYER_DIR, "city_base.png")
    print(f"[city_video] Stage A: Rendering 3D blackout city base ({RES}x{RES}, {BASE_SAMPLES} spp)...")
    render_city_base(base_path)
    print(f"[city_video] Stage A done ({time.time() - t0:.1f}s)")

    t1 = time.time()
    print(f"[city_video] Stage B: Rendering Cycles transparent overlay layers ({RES}x{RES})...")
    layers = render_overlay_layers(LAYER_DIR)
    print(f"[city_video] Stage B done ({time.time() - t1:.1f}s, {len(layers)} layers)")

    if not NO_ENCODE:
        t2 = time.time()
        print(f"[city_video] Stage C: Compositing & encoding {int(DURATION * FPS)} seamless frames ({RES}x{RES}, {FPS} fps)...")
        encode_seamless_loop(base_path, layers)
        mp4_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
        poster_kb = os.path.getsize(OUT_POSTER) / 1024
        print(f"[city_video] Stage C done ({time.time() - t2:.1f}s)")
        print(f"[city_video] MP4: {OUT_MP4} ({mp4_mb:.2f} MB)")
        print(f"[city_video] Poster: {OUT_POSTER} ({poster_kb:.1f} KB)")

    print(f"[city_video] Total pipeline time: {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()

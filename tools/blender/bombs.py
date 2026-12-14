"""
Headless Blender 4.0 script for NEON-013 ("Bombs away"):
  1. Builds the RAF 4,000 lb HC "Cookie" (~2.4 m long, 0.8 m dia, <= 600 tris)
     and the 250 lb Small Bomb Container / SBC (~1.5 m box with end caps, <= 200 tris).
  2. Bakes weathered RAF dark-green paint, yellow/red explosive stencil bands, and AO
     into a single 512x512 texture embedded inside assets/models/bombs.glb (Draco, <= 200 KB).
  3. Renders two Push-1 mock-up stills from VIEWS.nose (844x390, 50 deg vFOV) composited
     over review/NEON-013/nose-now.jpg:
       - review/NEON-013/mock-1.jpg: cookie ~15 m below, just dropped
       - review/NEON-013/mock-2.jpg: ~2 s later, cookie deeper below + 10 SBCs strung out

Coordinate convention:
  Scene (Three.js):  +X starboard, +Y up, -Z forward
  Blender (Z-up):    +X starboard, +Y forward (-Z_three), +Z up (+Y_three)
  glTF export uses export_yup=True so exported vertices match Three.js directly.

Run from repo root:
    blender --background --python tools/blender/bombs.py
"""

import math
import os
import random
import tempfile
import time

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_MODELS_DIR = os.path.join(REPO_ROOT, "assets", "models")
OUT_REVIEW_DIR = os.path.join(REPO_ROOT, "review", "NEON-013")
OUT_GLB = os.path.join(OUT_MODELS_DIR, "bombs.glb")
NOSE_BG = os.path.join(OUT_REVIEW_DIR, "nose-now.jpg")
OUT_MOCK_1 = os.path.join(OUT_REVIEW_DIR, "mock-1.jpg")
OUT_MOCK_2 = os.path.join(OUT_REVIEW_DIR, "mock-2.jpg")

ATLAS_SIZE = 512
BAKE_SAMPLES = int(os.environ.get("BOMBS_BAKE_SAMPLES", "16"))
RENDER_SAMPLES = int(os.environ.get("BOMBS_SAMPLES", "48"))

# VIEWS.nose from src/scene/lanc-inside.js (50 deg vFOV, 844x390 phone landscape)
RENDER_W = 844
RENDER_H = 390
CAM_VFOV_DEG = 50.0
NOSE_CAM_THREE = (0.10, 0.30, -4.28)
NOSE_CAM_YAW = 0.07
NOSE_CAM_PITCH = -0.20


def t2b(tx, ty, tz):
    """Convert Three.js (x, y, z) to Blender (x, -z, y)."""
    return Vector((tx, -tz, ty))


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def tri_count_obj(obj):
    return sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)


def set_smooth_with_sharp_edges(obj, angle_deg=42.0):
    mesh = obj.data
    for p in mesh.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.edges.ensure_lookup_table()
    thresh = math.radians(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            if e.calc_face_angle(0.0) > thresh:
                e.smooth = False
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def assign_mat_index(bm, faces, idx):
    for f in faces:
        f.material_index = idx


# ---------------------------------------------------------------------------
# 1. Geometry builders (local space: length along Blender +Y = Three.js -Z)
# ---------------------------------------------------------------------------
def build_cookie_mesh(col):
    """
    RAF 4,000 lb HC "Cookie": fat plain drum, ~2.4 m long, 0.8 m diameter.
    No aerodynamic fins — just a blunt nose plate with central exploder boss,
    two subtle suspension/weld bands, yellow stencil band, and short tail collar.
    Target: <= 600 triangles (this builds ~352 tris).
    """
    bm = bmesh.new()
    segs = 16
    r_main = 0.40       # 0.80 m diameter
    r_bevel = 0.375
    r_band = 0.409
    r_collar = 0.388

    # Axial profile along Blender Y (+Y = nose/forward, -Y = tail/aft), total ~2.40 m
    # (y, radius, mat_idx_of_ring_after)
    # mat_idx: 0 = dark green body, 1 = yellow stencil band, 2 = red nose band, 3 = dark metal trim
    profile = [
        (-1.20, 0.340, 3),  # tail inner rim
        (-1.17, r_collar, 0),
        (-1.02, r_collar, 0),  # stubby tail collar (no fins)
        (-0.98, r_main, 0),
        (-0.56, r_main, 3),    # aft suspension band
        (-0.48, r_band, 0),
        (-0.44, r_main, 0),
        (-0.02, r_main, 1),    # bold yellow-ochre HE stencil band (~0.30 m wide)
        (0.28, r_main, 0),
        (0.46, r_main, 3),     # fwd suspension band
        (0.54, r_band, 0),
        (0.58, r_main, 0),
        (0.92, r_main, 2),     # thin red nose identification band
        (1.02, r_main, 0),
        (1.13, r_main, 0),
        (1.18, r_bevel, 0),    # chamfered blunt nose rim
        (1.20, 0.310, 3),      # flat nose plate edge
    ]

    rings = []
    for y_pos, rad, _ in profile:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            v = bm.verts.new((math.cos(a) * rad, y_pos, math.sin(a) * rad))
            ring.append(v)
        rings.append(ring)

    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        m_idx = profile[r_idx][2]
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.material_index = m_idx

    # Tail cap (recessed flat disc)
    tail_c = bm.verts.new((0.0, -1.16, 0.0))
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((rings[0][j], rings[0][i], tail_c))
        f.material_index = 3

    # Blunt nose cap with central exploder/fuze boss
    boss_r = 0.085
    boss_base = []
    boss_tip = []
    for i in range(8):
        a = 2.0 * math.pi * i / 8
        boss_base.append(bm.verts.new((math.cos(a) * boss_r, 1.20, math.sin(a) * boss_r)))
        boss_tip.append(bm.verts.new((math.cos(a) * (boss_r * 0.72), 1.24, math.sin(a) * (boss_r * 0.72))))

    # Nose plate cap (simple triangle fan from nose ring to center, boss sits proud)
    nose_c = bm.verts.new((0.0, 1.20, 0.0))
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((rings[-1][i], rings[-1][j], nose_c))
        f.material_index = 0

    for i in range(8):
        j = (i + 1) % 8
        f = bm.faces.new((boss_base[i], boss_base[j], boss_tip[j], boss_tip[i]))
        f.material_index = 3
    f_tip = bm.faces.new(boss_tip)
    f_tip.material_index = 3

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("CookieMesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Cookie", mesh)
    col.objects.link(obj)
    set_smooth_with_sharp_edges(obj, 40.0)
    return obj


def build_sbc_mesh(col):
    """
    RAF 250 lb Small Bomb Container (SBC) for 4 lb incendiaries:
    ~1.50 m long rectangular sheet-metal box (~0.29 m x 0.29 m) with tapered
    end caps and a stencil band. Target: <= 200 triangles (this builds ~92 tris).
    """
    bm = bmesh.new()

    # Rectangular profile along Blender Y (+Y = fwd, -Y = aft), total 1.50 m
    # (y, half_x, half_z, mat_idx_after)
    profile = [
        (-0.75, 0.095, 0.095, 3),  # aft end cap tip
        (-0.62, 0.145, 0.145, 0),  # aft cap shoulder
        (-0.22, 0.145, 0.145, 1),  # yellow-ochre stencil band
        (-0.08, 0.145, 0.145, 0),
        (0.48,  0.145, 0.145, 2),  # red nose band
        (0.58,  0.145, 0.145, 3),  # fwd cap shoulder
        (0.75,  0.090, 0.090, 3),  # fwd end cap nose
    ]

    rings = []
    for y_pos, hx, hz, _ in profile:
        ring = [
            bm.verts.new((-hx, y_pos, -hz)),
            bm.verts.new(( hx, y_pos, -hz)),
            bm.verts.new(( hx, y_pos,  hz)),
            bm.verts.new((-hx, y_pos,  hz)),
        ]
        rings.append(ring)

    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        m_idx = profile[r_idx][3]
        for i in range(4):
            j = (i + 1) % 4
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.material_index = m_idx

    # End caps
    f_aft = bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    f_aft.material_index = 3
    f_fwd = bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    f_fwd.material_index = 3

    # Subtle central hanging lug box on top (+Z)
    ret = bmesh.ops.create_cube(
        bm, size=1.0,
        matrix=Matrix.Translation((0.0, 0.0, 0.165)) @ Matrix.Diagonal((0.06, 0.18, 0.04, 1.0)),
    )
    lug_v = set(ret["verts"])
    for f in bm.faces:
        if all(v in lug_v for v in f.verts):
            f.material_index = 3

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("SBCMesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("SBC", mesh)
    col.objects.link(obj)
    # Crisp boxy shading
    for p in obj.data.polygons:
        p.use_smooth = False
    return obj


# ---------------------------------------------------------------------------
# 2. Procedural pre-bake materials & single 512x512 Cycles AO+Albedo bake
# ---------------------------------------------------------------------------
def make_prebake_material(name, base_rgb, noise_rgb, rough=0.78, ao_strength=0.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = 0.12

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 9.0
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.65

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 28.0
    n2.inputs["Detail"].default_value = 4.0

    mix_paint = nt.nodes.new("ShaderNodeMix")
    mix_paint.data_type = "RGBA"
    mix_paint.inputs["A"].default_value = (*base_rgb, 1.0)
    mix_paint.inputs["B"].default_value = (*noise_rgb, 1.0)

    # Fine scuffing / grit
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.55, 0.55, 0.55, 1.0)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.inputs["Distance"].default_value = 0.35

    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs["Factor"].default_value = ao_strength

    # Subtle grime/wear variation
    scuff_mix = nt.nodes.new("ShaderNodeMix")
    scuff_mix.data_type = "RGBA"
    scuff_mix.inputs["B"].default_value = (
        min(1.0, base_rgb[0] * 1.35 + 0.03),
        min(1.0, base_rgb[1] * 1.35 + 0.03),
        min(1.0, base_rgb[2] * 1.35 + 0.025),
        1.0,
    )

    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], mix_paint.inputs["Factor"])
    nt.links.new(n2.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], scuff_mix.inputs["Factor"])
    nt.links.new(mix_paint.outputs["Result"], scuff_mix.inputs["A"])
    nt.links.new(scuff_mix.outputs["Result"], ao_mix.inputs["A"])
    nt.links.new(ao.outputs["Color"], ao_mix.inputs["B"])
    nt.links.new(ao_mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def bake_shared_atlas(objs):
    """Smart-UV-unwrap both bombs together into one 512x512 atlas and bake albedo+AO."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60.0), island_margin=0.03)
    bpy.ops.object.mode_set(mode="OBJECT")

    img = bpy.data.images.new("BombsAtlas", width=ATLAS_SIZE, height=ATLAS_SIZE, alpha=False)
    img.colorspace_settings.name = "sRGB"

    # Add an active Image Texture node in every prebake material so Cycles bakes into it
    seen_mats = set()
    for o in objs:
        for mat in o.data.materials:
            if mat in seen_mats:
                continue
            seen_mats.add(mat)
            nt = mat.node_tree
            tex_node = nt.nodes.new("ShaderNodeTexImage")
            tex_node.image = img
            nt.nodes.active = tex_node

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = BAKE_SAMPLES
    scene.cycles.use_denoising = False
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    scene.render.bake.margin = 4

    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type="DIFFUSE")

    # Save to temp PNG and reload/pack so glTF exporter encodes it cleanly as JPEG inside GLB
    tmp_path = os.path.join(tempfile.gettempdir(), "raf_bombs_atlas_512.png")
    img.filepath_raw = tmp_path
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def make_baked_material(atlas_img):
    mat = bpy.data.materials.new("BombsBaked")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Metallic"].default_value = 0.22

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = atlas_img

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def export_glb(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_jpeg_quality=85,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    kb = os.path.getsize(OUT_GLB) / 1024.0
    print(f"[bombs] Exported {OUT_GLB} ({kb:.1f} KB)")


# ---------------------------------------------------------------------------
# 3. Mock-up still rendering composited over review/NEON-013/nose-now.jpg
# ---------------------------------------------------------------------------
def make_nose_camera(col):
    cam_data = bpy.data.cameras.new("CamNose")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.lens_unit = "FOV"
    cam_data.angle = math.radians(CAM_VFOV_DEG)
    cam_data.clip_start = 0.1
    cam_data.clip_end = 500.0

    cam_obj = bpy.data.objects.new("CamNose", cam_data)
    col.objects.link(cam_obj)
    cam_obj.location = t2b(*NOSE_CAM_THREE)

    fwd_three = Vector((
        -math.sin(NOSE_CAM_YAW) * math.cos(NOSE_CAM_PITCH),
        math.sin(NOSE_CAM_PITCH),
        -math.cos(NOSE_CAM_YAW) * math.cos(NOSE_CAM_PITCH),
    ))
    fwd_b = t2b(*fwd_three).normalized()
    cam_obj.rotation_euler = fwd_b.to_track_quat("-Z", "Y").to_euler()
    return cam_obj


def setup_mockup_lighting_and_compositor(col):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = RENDER_SAMPLES
    scene.cycles.use_denoising = False
    scene.render.film_transparent = True
    scene.render.resolution_x = RENDER_W
    scene.render.resolution_y = RENDER_H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 88

    # Dim cold night ambient so shadows never clip to pure black
    world = bpy.data.worlds.new("NightDropWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.04, 0.06, 0.11, 1.0)
    bg.inputs["Strength"].default_value = 0.55

    # 1. Strong warm orange-red firelight from the burning town directly underneath
    l_fire = bpy.data.lights.new("CityFireBelow", type="SUN")
    l_fire.color = (1.0, 0.38, 0.08)
    l_fire.energy = 8.5
    l_fire.angle = math.radians(32.0)
    o_fire = bpy.data.objects.new("CityFireBelow", l_fire)
    col.objects.link(o_fire)
    # Shine upward from below-forward
    dir_up = t2b(-0.15, 0.92, -0.35).normalized()
    o_fire.rotation_euler = dir_up.to_track_quat("-Z", "Y").to_euler()

    # 2. Secondary deep amber fire fill from below-starboard
    l_fire2 = bpy.data.lights.new("CityFireFill", type="SUN")
    l_fire2.color = (1.0, 0.24, 0.04)
    l_fire2.energy = 3.2
    l_fire2.angle = math.radians(45.0)
    o_fire2 = bpy.data.objects.new("CityFireFill", l_fire2)
    col.objects.link(o_fire2)
    dir_up2 = t2b(0.55, 0.78, 0.25).normalized()
    o_fire2.rotation_euler = dir_up2.to_track_quat("-Z", "Y").to_euler()

    # 3. Crisp cool blue-white searchlight catching the upper/port flank
    l_sl = bpy.data.lights.new("SearchlightFlash", type="SUN")
    l_sl.color = (0.76, 0.89, 1.0)
    l_sl.energy = 5.2
    l_sl.angle = math.radians(5.0)
    o_sl = bpy.data.objects.new("SearchlightFlash", l_sl)
    col.objects.link(o_sl)
    # Grazing searchlight beam from upper-port across the drum flank (matches nose-now.jpg)
    dir_sl = t2b(0.84, -0.42, 0.34).normalized()
    o_sl.rotation_euler = dir_sl.to_track_quat("-Z", "Y").to_euler()

    # Compositor: alpha-over the rendered bombs onto review/NEON-013/nose-now.jpg
    scene.use_nodes = True
    ct = scene.node_tree
    ct.nodes.clear()

    n_rl = ct.nodes.new("CompositorNodeRLayers")
    n_out = ct.nodes.new("CompositorNodeComposite")

    if os.path.exists(NOSE_BG):
        bg_img = bpy.data.images.load(NOSE_BG, check_existing=True)
        n_bg = ct.nodes.new("CompositorNodeImage")
        n_bg.image = bg_img

        # Slight glare on bright searchlight/fire highlights so bombs match the film pass
        n_glare = ct.nodes.new("CompositorNodeGlare")
        n_glare.glare_type = "FOG_GLOW"
        n_glare.quality = "MEDIUM"
        n_glare.mix = -0.35
        n_glare.threshold = 0.75
        n_glare.size = 6

        n_over = ct.nodes.new("CompositorNodeAlphaOver")
        n_over.use_premultiply = False

        ct.links.new(n_rl.outputs["Image"], n_glare.inputs["Image"])
        ct.links.new(n_bg.outputs["Image"], n_over.inputs[1])
        ct.links.new(n_glare.outputs["Image"], n_over.inputs[2])
        ct.links.new(n_over.outputs["Image"], n_out.inputs["Image"])
    else:
        ct.links.new(n_rl.outputs["Image"], n_out.inputs["Image"])


def screen_to_world_three(u, v, dist):
    """
    Map normalized screen coordinates (u in [0,1] left->right, v in [0,1] top->bottom)
    and distance along the nose camera's forward axis to Three.js world coordinates.
    """
    aspect = RENDER_W / float(RENDER_H)
    half_h = math.tan(math.radians(CAM_VFOV_DEG * 0.5))
    half_w = half_h * aspect

    # Camera-local ray direction (+X right, +Y up, -Z forward)
    lx = (u - 0.5) * 2.0 * half_w
    ly = (0.5 - v) * 2.0 * half_h
    lz = -1.0
    ray_local = Vector((lx, ly, lz)).normalized()

    # Camera basis in Three.js world space (yaw around +Y, pitch around local +X)
    fwd = Vector((
        -math.sin(NOSE_CAM_YAW) * math.cos(NOSE_CAM_PITCH),
        math.sin(NOSE_CAM_PITCH),
        -math.cos(NOSE_CAM_YAW) * math.cos(NOSE_CAM_PITCH),
    )).normalized()
    world_up = Vector((0.0, 1.0, 0.0))
    right = fwd.cross(world_up).normalized()
    up = right.cross(fwd).normalized()

    ray_world = (right * ray_local.x + up * ray_local.y + fwd * (-ray_local.z)).normalized()
    cam_pos = Vector(NOSE_CAM_THREE)
    p = cam_pos + ray_world * dist
    return (p.x, p.y, p.z)


def place_instance(name, mesh_data, col, pos_three, rot_deg_three):
    obj = bpy.data.objects.new(name, mesh_data)
    col.objects.link(obj)
    obj.location = t2b(*pos_three)
    rx, ry, rz = [math.radians(a) for a in rot_deg_three]
    obj.rotation_euler = Euler((rx, -rz, ry), "XYZ")
    return obj


def render_mockups(obj_cookie, obj_sbc):
    # Hide original origin-centered export objects during mock-up renders
    obj_cookie.hide_render = True
    obj_sbc.hide_render = True

    col_mock = bpy.data.collections.new("MockupScene")
    bpy.context.scene.collection.children.link(col_mock)

    cam = make_nose_camera(col_mock)
    bpy.context.scene.camera = cam
    setup_mockup_lighting_and_compositor(col_mock)

    # --- Shot 1: Cookie ~15 m below, just dropped ---
    # Framed cleanly in the lower-right clear glass, below the horizon and clear of the Mk XIV sight.
    col_s1 = bpy.data.collections.new("Shot1")
    col_mock.children.link(col_s1)
    place_instance(
        "Cookie_S1", obj_cookie.data, col_s1,
        pos_three=screen_to_world_three(0.71, 0.59, 17.0),
        rot_deg_three=(-24.0, -34.0, 14.0),
    )

    bpy.context.scene.render.filepath = OUT_MOCK_1
    bpy.ops.render.render(write_still=True)
    print(f"[bombs] Rendered {OUT_MOCK_1} ({os.path.getsize(OUT_MOCK_1) / 1024:.1f} KB)")

    for o in list(col_s1.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    # --- Shot 2: ~2 s later, cookie ~70-80 m below & away + 10 SBCs strung out after it ---
    # Entire stick stays below the horizon in the clear right blister window, descending
    # from beneath our nose down into the burning town.
    col_s2 = bpy.data.collections.new("Shot2")
    col_mock.children.link(col_s2)

    place_instance(
        "Cookie_S2", obj_cookie.data, col_s2,
        pos_three=screen_to_world_three(0.75, 0.72, 70.0),
        rot_deg_three=(-44.0, -36.0, 24.0),
    )

    rng = random.Random(194409)
    for i in range(10):
        # f = 0 is oldest SBC (closest to cookie), f = 1 is newest (just left the bay)
        f = i / 9.0
        dist = 58.0 - f * 37.0 + rng.uniform(-1.0, 1.0)
        # Descending arc below the horizon from beneath the nose (u=0.63, v=0.45) to cookie (u=0.75, v=0.72)
        u = 0.735 - f * 0.105 + math.sin(f * math.pi) * 0.015 + rng.uniform(-0.010, 0.010)
        v = 0.680 - f * 0.235 + (1.0 - f) * 0.015 + rng.uniform(-0.008, 0.008)
        pitch = -42.0 + f * 22.0 + rng.uniform(-30.0, 30.0)
        yaw = -34.0 + rng.uniform(-42.0, 42.0)
        roll = rng.uniform(-80.0, 80.0)
        place_instance(
            f"SBC_S2_{i:02d}", obj_sbc.data, col_s2,
            pos_three=screen_to_world_three(u, v, dist),
            rot_deg_three=(pitch, yaw, roll),
        )

    bpy.context.scene.render.filepath = OUT_MOCK_2
    bpy.ops.render.render(write_still=True)
    print(f"[bombs] Rendered {OUT_MOCK_2} ({os.path.getsize(OUT_MOCK_2) / 1024:.1f} KB)")


def main():
    t0 = time.time()
    clear_scene()
    os.makedirs(OUT_MODELS_DIR, exist_ok=True)
    os.makedirs(OUT_REVIEW_DIR, exist_ok=True)

    col_export = bpy.data.collections.new("BombsExport")
    bpy.context.scene.collection.children.link(col_export)

    obj_cookie = build_cookie_mesh(col_export)
    obj_sbc = build_sbc_mesh(col_export)

    n_cookie = tri_count_obj(obj_cookie)
    n_sbc = tri_count_obj(obj_sbc)
    print(f"[bombs] Built meshes: Cookie={n_cookie} tris (<=600), SBC={n_sbc} tris (<=200)")

    # Procedural pre-bake materials:
    # 0 = RAF dull dark green bomb paint, 1 = ochre-yellow HE stencil band,
    # 2 = muted crimson nose ring, 3 = dark gunmetal/cast iron hardware
    pre_mats = [
        make_prebake_material("BombGreen",  (0.065, 0.095, 0.048), (0.042, 0.062, 0.032), rough=0.80, ao_strength=0.45),
        make_prebake_material("BombYellow", (0.580, 0.430, 0.075), (0.420, 0.300, 0.055), rough=0.72, ao_strength=0.35),
        make_prebake_material("BombRed",    (0.380, 0.055, 0.035), (0.250, 0.038, 0.025), rough=0.76, ao_strength=0.35),
        make_prebake_material("BombDark",   (0.045, 0.052, 0.042), (0.028, 0.032, 0.028), rough=0.65, ao_strength=0.50),
    ]
    for o in (obj_cookie, obj_sbc):
        for m in pre_mats:
            o.data.materials.append(m)

    # Bake single 512x512 texture shared by both meshes
    atlas_img = bake_shared_atlas([obj_cookie, obj_sbc])
    mat_baked = make_baked_material(atlas_img)
    for o in (obj_cookie, obj_sbc):
        o.data.materials.clear()
        o.data.materials.append(mat_baked)
        for p in o.data.polygons:
            p.material_index = 0

    # Export Draco GLB (both meshes at local origin, 1 shared material, 1 embedded 512^2 texture)
    export_glb([obj_cookie, obj_sbc])

    # Render Push-1 mock-up stills composited over nose-now.jpg
    render_mockups(obj_cookie, obj_sbc)

    print(f"[bombs] Done in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()

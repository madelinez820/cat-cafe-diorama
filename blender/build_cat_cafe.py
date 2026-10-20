import os
import sys
import math
import shutil
import bpy
from mathutils import Vector

SCRIPT_DIR = "/Users/maddyz/.gemini/antigravity/scratch/cat-cafe-diorama/blender"
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from materials import init_material_library, make_pbr_material, hex_to_rgba, create_box, enable_cycles_bump_nodes
from architecture import build_architecture
from barista_zone import build_barista_zone
from lounge_and_decor import build_lounge_and_decor
from cats import build_all_cats

WORKSPACE_ROOT = "/Users/maddyz/.gemini/antigravity/scratch/cat-cafe-diorama"
GLB_PATH = os.path.join(WORKSPACE_ROOT, "public", "models", "cat_cafe.glb")
RENDERS_DIR = os.path.join(WORKSPACE_ROOT, "renders")


def parse_iter_num():
    argv = sys.argv
    if "--" in argv:
        extra = argv[argv.index("--") + 1:]
        for i, arg in enumerate(extra):
            if arg == "--iter" and i + 1 < len(extra):
                return int(extra[i + 1])
    return 5


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_camera_view(cam_obj, cam_loc, target_loc, lens=38.5, dof_focus_dist=None, dof_fstop=2.8):
    cam_data = cam_obj.data
    cam_data.lens = lens
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 100.0

    direction = Vector(target_loc) - Vector(cam_loc)
    rot_quat = direction.to_track_quat('-Z', 'Y')
    cam_obj.location = Vector(cam_loc)
    cam_obj.rotation_euler = rot_quat.to_euler()

    if dof_focus_dist is not None:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_distance = dof_focus_dist
        cam_data.dof.aperture_fstop = dof_fstop
    else:
        cam_data.dof.use_dof = False


def setup_camera():
    cam_data = bpy.data.cameras.new(name="MasterCamera")
    cam_obj = bpy.data.objects.new("MasterCamera", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    set_camera_view(
        cam_obj,
        cam_loc=(1.25, -13.60, 7.65),
        target_loc=(0.38, 0.25, 1.38),
        lens=38.5,
        dof_focus_dist=15.2,
        dof_fstop=5.6,
    )
    return cam_obj


def setup_studio_and_lighting():
    # 1. Neutral-warm architectural gallery ground plane (render-only, added after GLB export)
    studio_mat = make_pbr_material(
        'Mat_StudioBackdrop',
        base_color=hex_to_rgba('#BEB1A2'),
        roughness=0.86,
        specular=0.14,
    )
    create_box(
        'Studio_FloorPlane',
        location=(0.5, 10.0, -0.20),
        dimensions=(140.0, 140.0, 0.10),
        material=studio_mat,
        bevel_width=0.0,
    )

    # 2. Physical Nishita Sky World Environment (Warm Golden Horizon + Cool 6800K Zenith Sky GI Bounce)
    world = bpy.data.worlds.new("CatCafeWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    wnodes = world.node_tree.nodes
    wlinks = world.node_tree.links
    wnodes.clear()

    sky_tex = wnodes.new(type='ShaderNodeTexSky')
    sky_tex.location = (-450, 140)
    sky_tex.sky_type = 'NISHITA'
    sky_tex.sun_disc = False
    sky_tex.sun_elevation = math.radians(19.0)
    sky_tex.sun_rotation = math.radians(-72.0)
    sky_tex.air_density = 1.35
    sky_tex.dust_density = 1.75
    sky_tex.ozone_density = 1.30

    bg_gi = wnodes.new(type='ShaderNodeBackground')
    bg_gi.location = (-160, 140)
    bg_gi.inputs['Strength'].default_value = 0.16
    wlinks.new(sky_tex.outputs['Color'], bg_gi.inputs['Color'])

    bg_cam = wnodes.new(type='ShaderNodeBackground')
    bg_cam.location = (-160, -60)
    bg_cam.inputs['Color'].default_value = hex_to_rgba('#BAAEA0')
    bg_cam.inputs['Strength'].default_value = 0.24

    lp = wnodes.new(type='ShaderNodeLightPath')
    lp.location = (-400, -140)

    mix_shader = wnodes.new(type='ShaderNodeMixShader')
    mix_shader.location = (90, 60)
    wlinks.new(lp.outputs['Is Camera Ray'], mix_shader.inputs['Fac'])
    wlinks.new(bg_gi.outputs['Background'], mix_shader.inputs[1])
    wlinks.new(bg_cam.outputs['Background'], mix_shader.inputs[2])

    wout = wnodes.new(type='ShaderNodeOutputWorld')
    wout.location = (300, 60)
    wlinks.new(mix_shader.outputs['Shader'], wout.inputs['Surface'])

    # 3. Primary Physical Golden-Hour Sun Light (~3200K) streaming through Right 3-Bay Window, Pergola & Patio Trees
    sun_data = bpy.data.lights.new(name="Sun_GoldenHour", type='SUN')
    sun_data.color = hex_to_rgba('#FFBC6E')[:3]
    sun_data.energy = 6.2
    sun_data.angle = math.radians(2.1)
    sun_data.use_shadow = True

    sun_obj = bpy.data.objects.new(name="Sun_GoldenHour", object_data=sun_data)
    bpy.context.scene.collection.objects.link(sun_obj)
    sun_loc = Vector((13.0, -3.1, 4.8))
    sun_target = Vector((0.0, 0.7, 0.7))
    sun_obj.location = sun_loc
    sun_obj.rotation_euler = (sun_target - sun_loc).to_track_quat('-Z', 'Y').to_euler()

    # 4. Warm Golden Window Sunbeam Spot Light streaming into the Lounge
    beam_data = bpy.data.lights.new(name="Spot_WindowSunbeam", type='SPOT')
    beam_data.color = hex_to_rgba('#FFA84C')[:3]
    beam_data.energy = 3100.0
    beam_data.spot_size = math.radians(68.0)
    beam_data.spot_blend = 0.45
    beam_data.shadow_soft_size = 0.14
    beam_data.use_shadow = True

    beam_obj = bpy.data.objects.new(name="Spot_WindowSunbeam", object_data=beam_data)
    bpy.context.scene.collection.objects.link(beam_obj)
    beam_loc = Vector((7.4, -0.8, 2.30))
    beam_target = Vector((0.6, 0.6, 0.55))
    beam_obj.location = beam_loc
    beam_obj.rotation_euler = (beam_target - beam_loc).to_track_quat('-Z', 'Y').to_euler()

    # 5. Subtle Cool-Neutral Sky Bounce Top Fill (Shadowless so pergola rafters cast only a single crisp sun shadow!)
    fill_data = bpy.data.lights.new(name="Area_StudioTopFill", type='AREA')
    fill_data.color = hex_to_rgba('#D8E5F6')[:3]
    fill_data.energy = 42.0
    fill_data.shape = 'RECTANGLE'
    fill_data.size = 13.5
    fill_data.size_y = 8.0
    fill_data.use_shadow = False

    fill_obj = bpy.data.objects.new(name="Area_StudioTopFill", object_data=fill_data)
    bpy.context.scene.collection.objects.link(fill_obj)
    fill_obj.location = (0.2, -2.5, 9.2)
    fill_obj.rotation_euler = (math.radians(16.0), 0.0, 0.0)

    # 6. Front-Left Soft Eye Catchlight Fill (Shadowless specular catchlight for cat eyes)
    eye_fill_data = bpy.data.lights.new(name="Area_FrontEyeCatchlight", type='AREA')
    eye_fill_data.color = hex_to_rgba('#FFF7ED')[:3]
    eye_fill_data.energy = 38.0
    eye_fill_data.shape = 'RECTANGLE'
    eye_fill_data.size = 6.0
    eye_fill_data.size_y = 4.0
    eye_fill_data.use_shadow = False

    ef_obj = bpy.data.objects.new(name="Area_FrontEyeCatchlight", object_data=eye_fill_data)
    bpy.context.scene.collection.objects.link(ef_obj)
    ef_loc = Vector((-4.5, -9.5, 4.2))
    ef_target = Vector((0.5, 0.5, 0.8))
    ef_obj.location = ef_loc
    ef_obj.rotation_euler = (ef_target - ef_loc).to_track_quat('-Z', 'Y').to_euler()

    # 7. Warm Interior Barista Zone & Rattan Pendant Fill Lights (with real soft shadow falloff)
    for p_idx, px_l in enumerate([-4.55, -3.55, -2.65]):
        bar_light = bpy.data.lights.new(name=f"Point_RattanPendant_{p_idx}", type='POINT')
        bar_light.color = hex_to_rgba('#FFC878')[:3]
        bar_light.energy = 58.0
        bar_light.shadow_soft_size = 0.35
        bar_light.use_shadow = True
        bar_obj = bpy.data.objects.new(name=f"Point_RattanPendant_{p_idx}", object_data=bar_light)
        bpy.context.scene.collection.objects.link(bar_obj)
        bar_obj.location = (px_l, -0.35, 2.38)

    # Apothecary Hutch Warm Uplight
    hutch_light = bpy.data.lights.new(name="Area_ApothecaryGlow", type='AREA')
    hutch_light.color = hex_to_rgba('#FFD89A')[:3]
    hutch_light.energy = 55.0
    hutch_light.shape = 'RECTANGLE'
    hutch_light.size = 3.0
    hutch_light.size_y = 1.5
    hutch_light.use_shadow = False
    hl_obj = bpy.data.objects.new(name="Area_ApothecaryGlow", object_data=hutch_light)
    bpy.context.scene.collection.objects.link(hl_obj)
    hl_obj.location = (-4.0, 1.8, 2.3)
    hl_obj.rotation_euler = (math.radians(75.0), 0.0, 0.0)

    # 8. Warm Fairy String Light Glow Points along Top of Back Wall
    for idx, fx in enumerate([-1.10, -0.20, 0.70, 1.60, 2.30]):
        fl = bpy.data.lights.new(name=f"Point_FairyGlow_{idx}", type='POINT')
        fl.color = hex_to_rgba('#FFBF58')[:3]
        fl.energy = 20.0
        fl.shadow_soft_size = 0.28
        fl.use_shadow = False
        f_obj = bpy.data.objects.new(name=f"Point_FairyGlow_{idx}", object_data=fl)
        bpy.context.scene.collection.objects.link(f_obj)
        f_obj.location = (fx, 3.32, 3.25)

    # 9. Physical 3D Anisotropic Volume Scatter Domain inside the Right Window Lounge
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(3.2, -0.1, 1.55))
    vol_obj = bpy.context.active_object
    vol_obj.name = "Volume_CafeAtmosphere"
    vol_obj.scale = (5.4, 6.4, 2.85)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    vol_mat = bpy.data.materials.new(name="Mat_CafeVolumeScatter")
    vol_mat.use_nodes = True
    vnodes = vol_mat.node_tree.nodes
    vlinks = vol_mat.node_tree.links
    vnodes.clear()
    vout = vnodes.new(type='ShaderNodeOutputMaterial')
    vscatter = vnodes.new(type='ShaderNodeVolumeScatter')
    vscatter.inputs['Color'].default_value = hex_to_rgba('#FFD69C')
    vscatter.inputs['Density'].default_value = 0.015
    vscatter.inputs['Anisotropy'].default_value = 0.68
    vlinks.new(vscatter.outputs['Volume'], vout.inputs['Volume'])
    vol_obj.data.materials.append(vol_mat)
    if hasattr(vol_obj, 'cycles_visibility'):
        vol_obj.cycles_visibility.shadow = False


def configure_cycles_render(samples=56):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.022
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 6
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.volume_bounces = 2
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_indirect = 8.0

    # Enable OpenImageDenoise compositor pipeline with Denoising Normal & Albedo
    view_layer = bpy.context.view_layer
    view_layer.cycles.denoising_store_passes = True

    scene.use_nodes = True
    tree = scene.node_tree
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    rl = nodes.new(type='CompositorNodeRLayers')
    rl.location = (-300, 0)

    denoise = nodes.new(type='CompositorNodeDenoise')
    denoise.location = (50, 0)

    comp = nodes.new(type='CompositorNodeComposite')
    comp.location = (350, 0)

    links.new(rl.outputs['Image'], denoise.inputs['Image'])
    if 'Denoising Normal' in rl.outputs:
        links.new(rl.outputs['Denoising Normal'], denoise.inputs['Normal'])
    if 'Denoising Albedo' in rl.outputs:
        links.new(rl.outputs['Denoising Albedo'], denoise.inputs['Albedo'])
    links.new(denoise.outputs['Image'], comp.inputs['Image'])

    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'Medium High Contrast'
    scene.view_settings.exposure = -0.08


def main():
    iter_num = parse_iter_num()
    os.makedirs(os.path.dirname(GLB_PATH), exist_ok=True)
    os.makedirs(RENDERS_DIR, exist_ok=True)

    clear_scene()
    mats = init_material_library()

    print("--- Building Cat Cafe Architecture ---")
    build_architecture(mats)

    print("--- Building Left Barista Zone ---")
    build_barista_zone(mats)

    print("--- Building Lounge Furniture, Cat Trees & Decor ---")
    build_lounge_and_decor(mats)

    print("--- Building All 7 High-Poly Sculpted & Fur-Textured Cats ---")
    build_all_cats(mats)

    # Export clean diorama GLB before adding studio floor plane & lights
    print(f"--- Exporting GLB to {GLB_PATH} ---")
    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        export_format='GLB',
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
        export_colors=True,
        export_cameras=False,
        export_lights=False,
    )

    if "--export-only" in sys.argv:
        print(f"--- Finished fast GLB export to {GLB_PATH} (--export-only) ---")
        return

    # Setup camera, studio backdrop, and golden-hour lighting for verification renders
    enable_cycles_bump_nodes()
    cam_obj = setup_camera()
    setup_studio_and_lighting()
    configure_cycles_render(samples=42)

    scene = bpy.context.scene
    scene.render.image_settings.file_format = 'PNG'

    # 1. Render Close-Up Cat Verification Shot (`renders/blender_cats_closeup.png`)
    closeup_path = os.path.join(RENDERS_DIR, "blender_cats_closeup.png")
    set_camera_view(
        cam_obj,
        cam_loc=(0.65, -7.10, 3.25),
        target_loc=(1.35, 0.65, 0.82),
        lens=34.0,
        dof_focus_dist=7.8,
        dof_fstop=4.8,
    )
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.filepath = closeup_path
    print(f"--- Rendering Close-Up Cat Verification Image to {closeup_path} ---")
    bpy.ops.render.render(write_still=True)

    # 2. Render Master Diorama Verification Shot (`renders/blender_iter_N.png` & `renders/blender_final.png`)
    render_path = os.path.join(RENDERS_DIR, f"blender_iter_{iter_num}.png")
    set_camera_view(
        cam_obj,
        cam_loc=(1.25, -13.60, 7.65),
        target_loc=(0.38, 0.25, 1.38),
        lens=38.5,
        dof_focus_dist=15.2,
        dof_fstop=5.6,
    )
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.filepath = render_path
    print(f"--- Rendering Master Verification Image to {render_path} ---")
    bpy.ops.render.render(write_still=True)

    final_path = os.path.join(RENDERS_DIR, "blender_final.png")
    shutil.copyfile(render_path, final_path)
    print(f"--- Finished Renders: {closeup_path} and {render_path} (copied to {final_path}) ---")


if __name__ == "__main__":
    main()

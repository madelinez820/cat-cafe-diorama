import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

TEXTURES_DIR = "/Users/maddyz/.gemini/antigravity/scratch/cat-cafe-diorama/textures"


def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip('#')
    r = srgb_to_linear(int(h[0:2], 16) / 255.0)
    g = srgb_to_linear(int(h[2:4], 16) / 255.0)
    b = srgb_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b, alpha)


def load_image(filename):
    path = os.path.join(TEXTURES_DIR, filename)
    if not os.path.exists(path):
        print(f"WARNING: Texture not found: {path}")
        return None
    for img in bpy.data.images:
        if img.filepath == path:
            return img
    return bpy.data.images.load(path)


def make_pbr_material(
    name,
    base_color=(0.8, 0.8, 0.8, 1.0),
    texture_file=None,
    roughness=0.65,
    specular=0.35,
    metallic=0.0,
    transmission=0.0,
    alpha=1.0,
    emission=None,
    emission_strength=1.0,
    bump_strength=0.0,
    color_tint=None,
    subsurface=0.0,
    subsurface_color=None,
    normal_map_file=None,
    normal_strength=0.35,
    sheen=0.0,
    sheen_tint=0.5,
    clearcoat=0.0,
    clearcoat_roughness=0.22,
):
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new(type='ShaderNodeOutputMaterial')
    out.location = (400, 0)

    bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
    bsdf.location = (100, 0)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    bsdf.inputs['Base Color'].default_value = base_color
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Specular'].default_value = specular
    bsdf.inputs['Metallic'].default_value = metallic

    if clearcoat > 0.0 and 'Clearcoat' in bsdf.inputs:
        bsdf.inputs['Clearcoat'].default_value = clearcoat
        if 'Clearcoat Roughness' in bsdf.inputs:
            bsdf.inputs['Clearcoat Roughness'].default_value = clearcoat_roughness

    if sheen > 0.0 and 'Sheen' in bsdf.inputs:
        bsdf.inputs['Sheen'].default_value = sheen
        if 'Sheen Tint' in bsdf.inputs:
            bsdf.inputs['Sheen Tint'].default_value = sheen_tint

    if subsurface > 0.0:
        bsdf.inputs['Subsurface'].default_value = subsurface
        if subsurface_color:
            bsdf.inputs['Subsurface Color'].default_value = subsurface_color
        else:
            bsdf.inputs['Subsurface Color'].default_value = base_color

    if transmission > 0.0:
        bsdf.inputs['Transmission'].default_value = transmission
        bsdf.inputs['Transmission Roughness'].default_value = max(0.0, roughness * 0.5)

    if alpha < 1.0:
        bsdf.inputs['Alpha'].default_value = alpha
        mat.blend_method = 'BLEND'
        mat.shadow_method = 'NONE' if transmission > 0.5 else 'HASHED'

    if emission is not None and emission != 'TEXTURE':
        bsdf.inputs['Emission'].default_value = emission
        bsdf.inputs['Emission Strength'].default_value = emission_strength

    if texture_file:
        img = load_image(texture_file)
        if img:
            tex_node = nodes.new(type='ShaderNodeTexImage')
            tex_node.image = img
            tex_node.location = (-450, 100)

            if color_tint is not None:
                mix_node = nodes.new(type='ShaderNodeMixRGB')
                mix_node.blend_type = 'MULTIPLY'
                mix_node.inputs['Fac'].default_value = color_tint[3] if len(color_tint) > 3 else 0.35
                mix_node.inputs['Color2'].default_value = color_tint
                mix_node.location = (-180, 150)
                links.new(tex_node.outputs['Color'], mix_node.inputs['Color1'])
                links.new(mix_node.outputs['Color'], bsdf.inputs['Base Color'])
            else:
                links.new(tex_node.outputs['Color'], bsdf.inputs['Base Color'])

            if emission == 'TEXTURE':
                links.new(tex_node.outputs['Color'], bsdf.inputs['Emission'])
                bsdf.inputs['Emission Strength'].default_value = emission_strength

            if bump_strength > 0.0 and not normal_map_file:
                mat['cycles_bump_strength'] = float(bump_strength)
                mat['cycles_base_roughness'] = float(roughness)

    if normal_map_file:
        n_img = load_image(normal_map_file)
        if n_img:
            n_img.colorspace_settings.name = 'Non-Color'
            n_tex = nodes.new(type='ShaderNodeTexImage')
            n_tex.image = n_img
            n_tex.location = (-480, -220)
            nmap = nodes.new(type='ShaderNodeNormalMap')
            nmap.inputs['Strength'].default_value = normal_strength
            nmap.location = (-180, -220)
            links.new(n_tex.outputs['Color'], nmap.inputs['Color'])
            links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])

    return mat


def enable_cycles_bump_nodes():
    """
    Attaches `RGBToBW -> Bump -> Normal` and `RGBToBW -> ColorRamp -> Roughness` nodes for Cycles
    rendering AFTER `export_scene.gltf` has completed, giving wood planks, plaster, bouclé weaves,
    and jute rugs physically accurate micro-surface bump and specular roughness variation.
    """
    for mat in bpy.data.materials:
        b_str = mat.get('cycles_bump_strength', 0.0)
        if b_str and b_str > 0.0 and mat.use_nodes:
            nodes = mat.node_tree.nodes
            links = mat.node_tree.links
            bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
            tex_node = next((n for n in nodes if n.type == 'TEX_IMAGE'), None)
            if bsdf and tex_node and not bsdf.inputs['Normal'].is_linked:
                bw = nodes.new(type='ShaderNodeRGBToBW')
                bw.location = (-320, -160)
                bump = nodes.new(type='ShaderNodeBump')
                bump.inputs['Strength'].default_value = float(b_str)
                bump.inputs['Distance'].default_value = 0.020
                bump.location = (-80, -200)
                links.new(tex_node.outputs['Color'], bw.inputs['Color'])
                links.new(bw.outputs['Val'], bump.inputs['Height'])
                links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

                # Micro-roughness variation driven by texture grain
                base_r = float(mat.get('cycles_base_roughness', bsdf.inputs['Roughness'].default_value))
                ramp = nodes.new(type='ShaderNodeValToRGB')
                ramp.location = (-140, -20)
                r_low = max(0.08, base_r - 0.14)
                r_high = min(0.98, base_r + 0.14)
                # Darker wood grain pores are slightly rougher; lighter polished grain is smoother
                ramp.color_ramp.elements[0].position = 0.18
                ramp.color_ramp.elements[0].color = (r_high, r_high, r_high, 1.0)
                ramp.color_ramp.elements[1].position = 0.82
                ramp.color_ramp.elements[1].color = (r_low, r_low, r_low, 1.0)
                links.new(bw.outputs['Val'], ramp.inputs['Fac'])
                links.new(ramp.outputs['Color'], bsdf.inputs['Roughness'])


def init_material_library():
    lib = {}

    # 1. Architectural & Wood Materials
    lib['cream_plaster'] = make_pbr_material(
        'Mat_CreamPlaster',
        base_color=hex_to_rgba('#F4EAD8'),
        texture_file='cream_plaster.png',
        roughness=0.82,
        specular=0.22,
        bump_strength=0.14,
    )
    lib['cream_trim'] = make_pbr_material(
        'Mat_CreamTrim',
        base_color=hex_to_rgba('#F7EFE0'),
        roughness=0.52,
        specular=0.35,
        clearcoat=0.15,
        clearcoat_roughness=0.25,
    )
    lib['honey_oak_planks'] = make_pbr_material(
        'Mat_HoneyOakPlanks',
        base_color=hex_to_rgba('#BA7B3E'),
        texture_file='honey_oak_planks.png',
        color_tint=hex_to_rgba('#C68242', 0.25),
        roughness=0.36,
        specular=0.52,
        bump_strength=0.18,
        clearcoat=0.26,
        clearcoat_roughness=0.20,
    )
    lib['honey_oak_wood'] = make_pbr_material(
        'Mat_HoneyOakWood',
        base_color=hex_to_rgba('#B87638'),
        texture_file='honey_oak_wood.png',
        color_tint=hex_to_rgba('#C27B38', 0.22),
        roughness=0.36,
        specular=0.50,
        bump_strength=0.14,
        clearcoat=0.24,
        clearcoat_roughness=0.22,
    )
    lib['honey_oak_dark'] = make_pbr_material(
        'Mat_HoneyOakDark',
        base_color=hex_to_rgba('#8F5726'),
        texture_file='honey_oak_wood.png',
        color_tint=hex_to_rgba('#8F5726', 0.50),
        roughness=0.40,
        specular=0.45,
        bump_strength=0.12,
        clearcoat=0.20,
        clearcoat_roughness=0.24,
    )

    # 2. Fabrics, Rugs & Sisal
    lib['boucle_sage'] = make_pbr_material(
        'Mat_BoucleSage',
        base_color=hex_to_rgba('#8FA382'),
        texture_file='boucle_sage.png',
        roughness=0.86,
        specular=0.18,
        bump_strength=0.28,
        sheen=0.82,
        sheen_tint=0.35,
        subsurface=0.03,
    )
    lib['boucle_terracotta'] = make_pbr_material(
        'Mat_BoucleTerracotta',
        base_color=hex_to_rgba('#C86D4E'),
        texture_file='boucle_terracotta.png',
        roughness=0.86,
        specular=0.18,
        bump_strength=0.28,
        sheen=0.82,
        sheen_tint=0.35,
        subsurface=0.03,
    )
    lib['boucle_cream'] = make_pbr_material(
        'Mat_BoucleCream',
        base_color=hex_to_rgba('#EAD9BF'),
        texture_file='boucle_cream.png',
        roughness=0.86,
        specular=0.16,
        bump_strength=0.48,
        sheen=0.85,
        sheen_tint=0.30,
        subsurface=0.05,
    )
    lib['sisal_rope'] = make_pbr_material(
        'Mat_SisalRope',
        base_color=hex_to_rgba('#D2AE79'),
        texture_file='sisal_rope.png',
        roughness=0.84,
        specular=0.16,
        bump_strength=0.32,
        sheen=0.55,
    )
    lib['welcome_mat'] = make_pbr_material(
        'Mat_WelcomeMat',
        base_color=hex_to_rgba('#C89B62'),
        texture_file='welcome_mat.png',
        roughness=0.90,
        specular=0.10,
        bump_strength=0.22,
        sheen=0.45,
    )
    lib['rug_jute'] = make_pbr_material(
        'Mat_RugJute',
        base_color=hex_to_rgba('#D2AD77'),
        texture_file='rug_jute_circle.png',
        roughness=0.88,
        specular=0.14,
        bump_strength=0.24,
        sheen=0.55,
    )

    # 3. Signage & Framed Art
    lib['menu_board'] = make_pbr_material(
        'Mat_MenuBoard',
        base_color=hex_to_rgba('#222426'),
        texture_file='menu_board_albedo.png',
        roughness=0.75,
        specular=0.20,
    )
    lib['wall_art_1'] = make_pbr_material(
        'Mat_WallArt1',
        base_color=(1, 1, 1, 1),
        texture_file='wall_art_1_grey_cat.png',
        roughness=0.65,
        specular=0.20,
    )
    lib['wall_art_2'] = make_pbr_material(
        'Mat_WallArt2',
        base_color=(1, 1, 1, 1),
        texture_file='wall_art_2_ginger_cat.png',
        roughness=0.65,
        specular=0.20,
    )
    lib['wall_art_3'] = make_pbr_material(
        'Mat_WallArt3',
        base_color=(1, 1, 1, 1),
        texture_file='wall_art_3_silhouette.png',
        roughness=0.65,
        specular=0.20,
    )

    # 4. Glass, Metals, Ceramics & Food
    lib['glass_clear'] = make_pbr_material(
        'Mat_GlassClear',
        base_color=hex_to_rgba('#EAF6F8'),
        roughness=0.04,
        specular=0.85,
        transmission=0.94,
        alpha=0.14,
    )
    lib['stainless_steel'] = make_pbr_material(
        'Mat_StainlessSteel',
        base_color=hex_to_rgba('#DCE0E3'),
        roughness=0.20,
        specular=0.85,
        metallic=0.92,
    )
    lib['brass'] = make_pbr_material(
        'Mat_Brass',
        base_color=hex_to_rgba('#E5B558'),
        roughness=0.22,
        specular=0.85,
        metallic=0.90,
    )
    lib['dark_metal'] = make_pbr_material(
        'Mat_DarkMetal',
        base_color=hex_to_rgba('#26211E'),
        roughness=0.35,
        specular=0.55,
        metallic=0.65,
    )
    lib['ceramic_white'] = make_pbr_material(
        'Mat_CeramicWhite',
        base_color=hex_to_rgba('#FAF3E6'),
        roughness=0.16,
        specular=0.65,
    )
    lib['ceramic_saucer'] = make_pbr_material(
        'Mat_CeramicSaucer',
        base_color=hex_to_rgba('#DFCBB2'),
        roughness=0.22,
        specular=0.55,
    )
    lib['coffee_crema'] = make_pbr_material(
        'Mat_CoffeeCrema',
        base_color=hex_to_rgba('#3B1E0E'),
        roughness=0.18,
        specular=0.65,
    )
    lib['croissant'] = make_pbr_material(
        'Mat_Croissant',
        base_color=hex_to_rgba('#B55416'),
        roughness=0.42,
        specular=0.40,
        subsurface=0.12,
        subsurface_color=hex_to_rgba('#DA7C28'),
    )
    lib['terracotta_pot'] = make_pbr_material(
        'Mat_TerracottaPot',
        base_color=hex_to_rgba('#C26C49'),
        roughness=0.68,
        specular=0.22,
    )
    lib['foliage_monstera'] = make_pbr_material(
        'Mat_FoliageMonstera',
        base_color=hex_to_rgba('#356130'),
        roughness=0.38,
        specular=0.42,
        subsurface=0.12,
        subsurface_color=hex_to_rgba('#568948'),
    )
    lib['foliage_ivy'] = make_pbr_material(
        'Mat_FoliageIvy',
        base_color=hex_to_rgba('#3B6B35'),
        roughness=0.40,
        specular=0.40,
        subsurface=0.12,
        subsurface_color=hex_to_rgba('#5E9450'),
    )
    lib['fairy_bulb'] = make_pbr_material(
        'Mat_FairyBulb',
        base_color=hex_to_rgba('#FFF2CC'),
        roughness=0.15,
        emission=hex_to_rgba('#FFD478'),
        emission_strength=12.0,
    )

    # Pastel book colors
    lib['book_sage'] = make_pbr_material('Mat_BookSage', base_color=hex_to_rgba('#8CA485'), roughness=0.65)
    lib['book_cream'] = make_pbr_material('Mat_BookCream', base_color=hex_to_rgba('#EFE4CE'), roughness=0.65)
    lib['book_terracotta'] = make_pbr_material('Mat_BookTerracotta', base_color=hex_to_rgba('#C87658'), roughness=0.65)
    lib['book_ochre'] = make_pbr_material('Mat_BookOchre', base_color=hex_to_rgba('#D8A45B'), roughness=0.65)
    lib['book_taupe'] = make_pbr_material('Mat_BookTaupe', base_color=hex_to_rgba('#9E8B76'), roughness=0.65)

    # Option 4 Ultra-Dense Diorama 2.0 Materials (Cobblestones, Copper, Rattan, Japanese Maple, Patisserie)
    lib['stone_paver_light'] = make_pbr_material(
        'Mat_StonePaverLight',
        base_color=hex_to_rgba('#CBC0B2'),
        texture_file='cream_plaster.png',
        color_tint=hex_to_rgba('#BFB3A4', 0.45),
        roughness=0.78,
        specular=0.20,
        bump_strength=0.10,
    )
    lib['stone_paver_warm'] = make_pbr_material(
        'Mat_StonePaverWarm',
        base_color=hex_to_rgba('#B8AA99'),
        texture_file='cream_plaster.png',
        color_tint=hex_to_rgba('#AD9E8C', 0.55),
        roughness=0.80,
        specular=0.18,
        bump_strength=0.12,
    )
    lib['stone_paver_dark'] = make_pbr_material(
        'Mat_StonePaverDark',
        base_color=hex_to_rgba('#96897B'),
        texture_file='cream_plaster.png',
        color_tint=hex_to_rgba('#8C7E70', 0.65),
        roughness=0.82,
        specular=0.16,
        bump_strength=0.12,
    )
    lib['copper'] = make_pbr_material(
        'Mat_Copper',
        base_color=hex_to_rgba('#DA7C49'),
        roughness=0.22,
        specular=0.85,
        metallic=0.90,
    )
    lib['rattan_weave'] = make_pbr_material(
        'Mat_RattanWeave',
        base_color=hex_to_rgba('#D9AC6C'),
        texture_file='sisal_rope.png',
        roughness=0.72,
        specular=0.22,
        bump_strength=0.22,
    )
    lib['counter_marble'] = make_pbr_material(
        'Mat_CounterMarble',
        base_color=hex_to_rgba('#F7F0E4'),
        texture_file='cream_plaster.png',
        roughness=0.22,
        specular=0.65,
    )
    lib['foliage_maple_red'] = make_pbr_material(
        'Mat_FoliageMapleRed',
        base_color=hex_to_rgba('#BA2B1E'),
        roughness=0.40,
        specular=0.38,
        subsurface=0.15,
        subsurface_color=hex_to_rgba('#E84C38'),
    )
    lib['foliage_olive'] = make_pbr_material(
        'Mat_FoliageOlive',
        base_color=hex_to_rgba('#5C7846'),
        roughness=0.44,
        specular=0.36,
        subsurface=0.12,
        subsurface_color=hex_to_rgba('#809E64'),
    )
    lib['foliage_gold_green'] = make_pbr_material(
        'Mat_FoliageGoldGreen',
        base_color=hex_to_rgba('#788E36'),
        roughness=0.42,
        specular=0.38,
        subsurface=0.14,
        subsurface_color=hex_to_rgba('#A6BC4A'),
    )
    lib['flower_pink'] = make_pbr_material(
        'Mat_FlowerPink',
        base_color=hex_to_rgba('#E8788E'),
        roughness=0.48,
        subsurface=0.14,
    )
    lib['flower_yellow'] = make_pbr_material(
        'Mat_FlowerYellow',
        base_color=hex_to_rgba('#F4C24D'),
        roughness=0.48,
        subsurface=0.14,
    )
    lib['flower_white'] = make_pbr_material(
        'Mat_FlowerWhite',
        base_color=hex_to_rgba('#FAF2E6'),
        roughness=0.48,
        subsurface=0.14,
    )
    lib['pastry_bun'] = make_pbr_material(
        'Mat_PastryBun',
        base_color=hex_to_rgba('#E5B678'),
        roughness=0.44,
        specular=0.38,
        subsurface=0.12,
        subsurface_color=hex_to_rgba('#F4CEA0'),
    )
    lib['berry_red'] = make_pbr_material(
        'Mat_BerryRed',
        base_color=hex_to_rgba('#C22434'),
        roughness=0.22,
        specular=0.70,
    )

    # 5. Option A Designer-Toy / Pop Mart / Pixar Chibi Cat Vinyl Materials (No noisy fur normals!)
    coat_defs = [
        ('cat_1_mochi', 'Mat_Cat_1_Mochi', 'cat_coat_1_mochi.png', '#4A4648'),
        ('cat_2_marmalade', 'Mat_Cat_2_Marmalade', 'cat_coat_2_marmalade.png', '#F5A862'),
        ('cat_3_earlgrey', 'Mat_Cat_3_EarlGrey', 'cat_coat_3_earlgrey.png', '#C8C4C0'),
        ('cat_4_chai', 'Mat_Cat_4_Chai', 'cat_coat_4_chai.png', '#F5DEC4'),
        ('cat_5_biscuit', 'Mat_Cat_5_Biscuit', 'cat_coat_5_biscuit.png', '#F7E2CE'),
        ('cat_6_nutmeg', 'Mat_Cat_6_Nutmeg', 'cat_coat_6_nutmeg.png', '#8A5434'),
        ('cat_7_yuzu', 'Mat_Cat_7_Yuzu', 'cat_coat_7_yuzu.png', '#F5D8B8'),
    ]
    for key, mat_name, tex_file, sss_hex in coat_defs:
        lib[key] = make_pbr_material(
            mat_name,
            base_color=(1.0, 1.0, 1.0, 1.0),
            texture_file=tex_file,
            normal_map_file=None,
            roughness=0.44,
            specular=0.36,
            subsurface=0.06,
            subsurface_color=hex_to_rgba(sss_hex),
            sheen=0.08,
            sheen_tint=0.5,
        )

    lib['cat_eye_green'] = make_pbr_material(
        'Mat_Cat_EyeGreen',
        base_color=(1.0, 1.0, 1.0, 1.0),
        texture_file='cat_eye_green.png',
        roughness=0.02,
        specular=0.98,
    )
    lib['cat_eye_amber'] = make_pbr_material(
        'Mat_Cat_EyeAmber',
        base_color=(1.0, 1.0, 1.0, 1.0),
        texture_file='cat_eye_amber.png',
        roughness=0.02,
        specular=0.98,
    )
    lib['cat_eye_blue'] = make_pbr_material(
        'Mat_Cat_EyeBlue',
        base_color=(1.0, 1.0, 1.0, 1.0),
        texture_file='cat_eye_blue.png',
        roughness=0.02,
        specular=0.98,
    )
    lib['cat_eye_button'] = make_pbr_material(
        'Mat_Cat_EyeButton',
        base_color=(1.0, 1.0, 1.0, 1.0),
        texture_file='cat_eye_button.png',
        roughness=0.02,
        specular=0.98,
    )
    lib['cat_pink_nose'] = make_pbr_material(
        'Mat_Cat_PinkNose',
        base_color=hex_to_rgba('#F498A4'),
        roughness=0.36,
        specular=0.45,
        subsurface=0.08,
        subsurface_color=hex_to_rgba('#FFA8B4'),
    )
    lib['cat_dark_feature'] = make_pbr_material(
        'Mat_Cat_DarkFeature',
        base_color=hex_to_rgba('#2C1610'),
        roughness=0.34,
        specular=0.42,
    )
    lib['cat_whisker'] = make_pbr_material(
        'Mat_Cat_Whisker',
        base_color=hex_to_rgba('#FAF6EE'),
        roughness=0.25,
        specular=0.60,
        alpha=0.88,
    )

    return lib


# ==============================================================================
# UV MAPPING & GEOMETRY HELPERS
# ==============================================================================

def project_planar_uv(obj, plane='XY', flip_u=False, flip_v=False, margin=0.0):
    """
    Maps a mesh's bounding box in local or world coordinates cleanly onto [0..1, 0..1] UVs.
    plane:
      - 'XY': u along X, v along Y (for horizontal mats/rugs on floor)
      - 'XZ': u along X, v along Z (for back-wall framed art facing -Y)
      - 'YZ': u along Y, v along Z (for left-wall menu board facing +X)
    """
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name='UVMap')
    uv_layer = mesh.uv_layers.active.data

    verts_world = [obj.matrix_world @ v.co for v in mesh.vertices]
    if plane == 'XY':
        us = [co.x for co in verts_world]
        vs = [co.y for co in verts_world]
    elif plane == 'XZ':
        us = [co.x for co in verts_world]
        vs = [co.z for co in verts_world]
    elif plane == 'YZ':
        us = [co.y for co in verts_world]
        vs = [co.z for co in verts_world]
    else:
        raise ValueError(f"Unsupported plane: {plane}")

    min_u, max_u = min(us), max(us)
    min_v, max_v = min(vs), max(vs)
    span_u = max(1e-5, max_u - min_u)
    span_v = max(1e-5, max_v - min_v)

    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            v_idx = mesh.loops[loop_idx].vertex_index
            u = (us[v_idx] - min_u) / span_u
            v = (vs[v_idx] - min_v) / span_v
            if flip_u:
                u = 1.0 - u
            if flip_v:
                v = 1.0 - v
            if margin != 0.0:
                u = margin + u * (1.0 - 2.0 * margin)
                v = margin + v * (1.0 - 2.0 * margin)
            uv_layer[loop_idx].uv = (u, v)


def box_map_uv(obj, scale_u=1.0, scale_v=1.0, rotate_90=False):
    """
    Tri-planar world-space box projection for architectural walls, wood furniture, floors, and fabrics.
    """
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name='UVMap')
    uv_layer = mesh.uv_layers.active.data

    verts_world = [obj.matrix_world @ v.co for v in mesh.vertices]
    rot_mat = obj.matrix_world.to_3x3()

    for poly in mesh.polygons:
        n = (rot_mat @ poly.normal).normalized()
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop_idx in poly.loop_indices:
            v_idx = mesh.loops[loop_idx].vertex_index
            co = verts_world[v_idx]
            if az >= ax and az >= ay:
                u = co.x / scale_u
                v = co.y / scale_v
            elif ay >= ax and ay >= az:
                u = co.x / scale_u
                v = co.z / scale_v
            else:
                u = co.y / scale_u
                v = co.z / scale_v
            if rotate_90:
                u, v = v, -u
            uv_layer[loop_idx].uv = (u, v)


def assign_material(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def set_smooth(obj, auto_smooth_angle=60.0):
    mesh = obj.data
    for poly in mesh.polygons:
        poly.use_smooth = True
    if auto_smooth_angle is not None:
        mesh.use_auto_smooth = True
        mesh.auto_smooth_angle = math.radians(auto_smooth_angle)
    else:
        mesh.use_auto_smooth = False


def add_bevel(obj, width=0.015, segments=2, angle_limit=30.0):
    mod = obj.modifiers.new(name='Bevel', type='BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(angle_limit)
    set_smooth(obj, 60.0)


def add_subsurf(obj, levels=2):
    mod = obj.modifiers.new(name='Subsurf', type='SUBSURF')
    mod.levels = levels
    mod.render_levels = levels
    set_smooth(obj, None)


def create_box(name, location, dimensions, material=None, bevel_width=0.012, bevel_segments=2, uv_scale=(1.5, 1.5), rotate_uv=False, rotation=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (dimensions[0], dimensions[1], dimensions[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        assign_material(obj, material)
    if bevel_width and bevel_width > 0:
        add_bevel(obj, width=bevel_width, segments=bevel_segments)
    if uv_scale:
        box_map_uv(obj, scale_u=uv_scale[0], scale_v=uv_scale[1], rotate_90=rotate_uv)
    return obj


def create_cylinder(name, location, radius, depth, vertices=32, material=None, bevel_width=0.01, rotation=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), uv_scale=(1.0, 1.0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    if scale != (1.0, 1.0, 1.0):
        obj.scale = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        assign_material(obj, material)
    if bevel_width and bevel_width > 0:
        add_bevel(obj, width=bevel_width, segments=2)
    else:
        set_smooth(obj, 60.0)
    if uv_scale:
        box_map_uv(obj, scale_u=uv_scale[0], scale_v=uv_scale[1])
    return obj


def create_sphere(name, location, radius=0.5, scale=(1.0, 1.0, 1.0), rotation=(0.0, 0.0, 0.0), segments=24, rings=16, material=None, subsurf=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    if scale != (1.0, 1.0, 1.0):
        obj.scale = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        assign_material(obj, material)
    if subsurf > 0:
        add_subsurf(obj, levels=subsurf)
    else:
        set_smooth(obj, None)
    return obj


def create_torus(name, location, major_radius, minor_radius, major_segments=40, minor_segments=20, scale=(1.0, 1.0, 1.0), rotation=(0.0, 0.0, 0.0), material=None, uv_scale=(0.8, 0.8)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_radius,
        minor_radius=minor_radius,
        major_segments=major_segments,
        minor_segments=minor_segments,
        location=location,
        rotation=rotation,
    )
    obj = bpy.context.active_object
    obj.name = name
    if scale != (1.0, 1.0, 1.0):
        obj.scale = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        assign_material(obj, material)
    set_smooth(obj, None)
    if uv_scale:
        box_map_uv(obj, scale_u=uv_scale[0], scale_v=uv_scale[1])
    return obj


def join_objects(objects, name, pivot_location=None):
    """
    Applies modifiers on all objects in list, joins them into a single Mesh object named `name`,
    and optionally sets the object origin to `pivot_location`.
    """
    valid = [o for o in objects if o is not None]
    if not valid:
        return None
    bpy.ops.object.select_all(action='DESELECT')
    for o in valid:
        bpy.context.view_layer.objects.active = o
        for mod in list(o.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
            except Exception:
                pass
    for o in valid:
        o.select_set(True)
    bpy.context.view_layer.objects.active = valid[0]
    if len(valid) > 1:
        bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = name
    if pivot_location is not None:
        saved_cursor = bpy.context.scene.cursor.location.copy()
        bpy.context.scene.cursor.location = Vector(pivot_location)
        bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
        bpy.context.scene.cursor.location = saved_cursor
    return joined

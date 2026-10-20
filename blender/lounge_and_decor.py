import math
import bpy
import bmesh
from mathutils import Vector
from materials import (
    create_box,
    create_cylinder,
    create_sphere,
    create_torus,
    join_objects,
    project_planar_uv,
    set_smooth,
    assign_material,
)
from barista_zone import create_coffee_cup, create_croissant, create_berry_tart


def build_framed_art(name, location, width_x, height_z, art_mat, frame_mat, trim_mat):
    x, y, z = location
    frame_parts = [
        create_box(
            f"{name}_Frame",
            location=(x, y, z),
            dimensions=(width_x + 0.07, 0.04, height_z + 0.07),
            material=frame_mat,
            bevel_width=0.006,
        ),
        create_box(
            f"{name}_Matte",
            location=(x, y - 0.014, z),
            dimensions=(width_x + 0.01, 0.022, height_z + 0.01),
            material=trim_mat,
            bevel_width=0.002,
        ),
    ]
    join_objects(frame_parts, f"{name}_FrameGroup", pivot_location=location)

    art_plane = create_box(
        f"{name}_Canvas",
        location=(x, y - 0.026, z),
        dimensions=(width_x - 0.04, 0.018, height_z - 0.04),
        material=art_mat,
        bevel_width=0.001,
        uv_scale=None,
    )
    project_planar_uv(art_plane, plane='XZ', flip_u=False, flip_v=False, margin=0.0)


def create_monstera_leaf(name, stem_base, leaf_center, rot_euler, scale, mat):
    """
    Builds a realistic fenestrated Monstera deliciosa leaf with a petiole stem,
    central midrib, and 5 split pinnae lobes on each side so the classic tropical slits are visible.
    """
    parts = []
    p0 = Vector(stem_base)
    p1 = Vector(leaf_center)
    stem_vec = p1 - p0
    stem_len = max(0.05, stem_vec.length)
    stem_mid = (p0 + p1) * 0.5
    stem_rot = stem_vec.normalized().to_track_quat('Z', 'Y').to_euler()

    parts.append(create_cylinder(
        f"{name}_stem",
        location=(stem_mid.x, stem_mid.y, stem_mid.z),
        radius=0.009 * scale,
        depth=stem_len,
        vertices=8,
        rotation=(stem_rot.x, stem_rot.y, stem_rot.z),
        material=mat,
        bevel_width=0.0,
    ))

    lobe_parts = []
    lobe_parts.append(create_sphere(
        f"{name}_midrib",
        location=(0.0, 0.0, 0.0),
        radius=1.0,
        scale=(0.032 * scale, 0.16 * scale, 0.007 * scale),
        segments=12,
        rings=8,
        material=mat,
    ))
    lobe_specs = [
        (-0.08, 0.095, 0.022, 0.35),
        (-0.03, 0.115, 0.024, 0.25),
        (0.02, 0.110, 0.023, 0.15),
        (0.07, 0.090, 0.020, 0.05),
        (0.115, 0.055, 0.016, -0.10),
    ]
    for idx, (ly, lw, lthick, ang) in enumerate(lobe_specs):
        for side in (-1, 1):
            lobe = create_sphere(
                f"{name}_lobe_{idx}_{side}",
                location=(side * (lw * 0.55) * scale, ly * scale, 0.0),
                radius=1.0,
                scale=(lw * scale, lthick * scale, 0.006 * scale),
                rotation=(0.0, side * 0.12, side * ang),
                segments=12,
                rings=8,
                material=mat,
            )
            lobe_parts.append(lobe)

    leaf_blade = join_objects(lobe_parts, f"{name}_blade", pivot_location=(0.0, 0.0, 0.0))
    leaf_blade.location = leaf_center
    leaf_blade.rotation_euler = rot_euler
    parts.append(leaf_blade)
    return parts


def build_hanging_plants(mats):
    oak = mats['honey_oak_wood']
    dark_metal = mats['dark_metal']
    pot_mat = mats['terracotta_pot']
    cream_pot = mats['boucle_cream']
    monstera_mat = mats['foliage_monstera']
    ivy_mat = mats['foliage_ivy']

    # ==========================================================================
    # 1. LEFT HANGING MONSTERA (Plant_Hanging_Monstera at X = -1.62, Y = +3.28, Z = 2.66)
    # ==========================================================================
    mx, my, mz = -1.62, 3.28, 2.66
    b_parts = [
        create_box('Monstera_Bracket_Vert', (mx, 3.49, 3.30), (0.064, 0.05, 0.40), material=oak, bevel_width=0.005),
        create_box('Monstera_Bracket_Horiz', (mx, 3.36, 3.48), (0.052, 0.30, 0.05), material=oak, bevel_width=0.005),
        create_cylinder('Monstera_Pot', (mx, my, mz), radius=0.14, depth=0.22, material=cream_pot, bevel_width=0.01),
    ]
    hook_pt = Vector((mx, my, 3.46))
    for c_i in range(3):
        ang = c_i * (2.0 * math.pi / 3.0)
        rim_pt = Vector((mx + 0.13 * math.cos(ang), my + 0.13 * math.sin(ang), mz + 0.10))
        mid = (hook_pt + rim_pt) * 0.5
        vec = rim_pt - hook_pt
        rot = vec.normalized().to_track_quat('Z', 'Y').to_euler()
        b_parts.append(create_cylinder(
            f'Monstera_Cord_{c_i}',
            location=(mid.x, mid.y, mid.z),
            radius=0.005,
            depth=vec.length,
            vertices=6,
            rotation=(rot.x, rot.y, rot.z),
            material=dark_metal,
            bevel_width=0.0,
        ))
    join_objects(b_parts, 'Prop_Hanger_Monstera', pivot_location=(mx, my, mz))

    m_leaves = []
    pot_top = (mx, my, mz + 0.06)
    monstera_leaf_configs = [
        ((-0.34, -0.08, 0.20), (0.40, -0.65, 0.75), 1.25),
        ((0.30, -0.10, 0.18), (0.42, 0.60, -0.70), 1.20),
        ((0.0, -0.28, 0.08), (0.72, 0.0, 0.0), 1.28),
        ((-0.38, -0.02, -0.10), (0.95, -0.82, 1.05), 1.28),
        ((0.28, -0.08, -0.14), (0.98, 0.72, -0.90), 1.18),
        ((-0.16, -0.22, -0.26), (1.18, -0.35, 0.38), 1.22),
        ((-0.14, 0.04, 0.28), (0.22, -0.32, 0.35), 1.08),
        ((0.14, 0.04, 0.26), (0.24, 0.32, -0.35), 1.08),
    ]
    for idx, ((dx, dy, dz), rot, sc) in enumerate(monstera_leaf_configs):
        m_leaves.extend(create_monstera_leaf(
            f'Monstera_Leaf_{idx}',
            stem_base=pot_top,
            leaf_center=(mx + dx, my + dy, mz + dz),
            rot_euler=rot,
            scale=sc,
            mat=monstera_mat,
        ))
    join_objects(m_leaves, 'Plant_Hanging_Monstera', pivot_location=(mx, my, mz + 0.10))

    # ==========================================================================
    # 2. RIGHT HANGING TRAILING IVY (Plant_Hanging_Ivy at X = +2.55, Y = +3.28, Z = 2.60)
    # ==========================================================================
    ix, iy, iz = 2.55, 3.28, 2.60
    i_parts = [
        create_box('Ivy_Bracket_Vert', (ix, 3.49, 3.26), (0.064, 0.05, 0.40), material=oak, bevel_width=0.005),
        create_box('Ivy_Bracket_Horiz', (ix, 3.36, 3.44), (0.052, 0.30, 0.05), material=oak, bevel_width=0.005),
        create_cylinder('Ivy_Pot', (ix, iy, iz), radius=0.13, depth=0.20, material=pot_mat, bevel_width=0.01),
    ]
    ihook_pt = Vector((ix, iy, 3.42))
    for c_i in range(3):
        ang = c_i * (2.0 * math.pi / 3.0)
        rim_pt = Vector((ix + 0.12 * math.cos(ang), iy + 0.12 * math.sin(ang), iz + 0.09))
        mid = (ihook_pt + rim_pt) * 0.5
        vec = rim_pt - ihook_pt
        rot = vec.normalized().to_track_quat('Z', 'Y').to_euler()
        i_parts.append(create_cylinder(
            f'Ivy_Cord_{c_i}',
            location=(mid.x, mid.y, mid.z),
            radius=0.005,
            depth=vec.length,
            vertices=6,
            rotation=(rot.x, rot.y, rot.z),
            material=dark_metal,
            bevel_width=0.0,
        ))
    join_objects(i_parts, 'Prop_Hanger_Ivy', pivot_location=(ix, iy, iz))

    ivy_parts = []
    for c_i in range(16):
        ang = c_i * (2.0 * math.pi / 16.0)
        r = 0.08 + (c_i % 3) * 0.055
        hz = iz + 0.08 + (1 - (c_i % 3)) * 0.045
        leaf = create_sphere(
            f'Ivy_Crown_{c_i}',
            location=(ix + r * math.cos(ang), iy + r * math.sin(ang), hz),
            radius=1.0,
            scale=(0.052, 0.068, 0.010),
            rotation=(0.55, 0.35 * math.sin(ang), ang),
            segments=10,
            rings=8,
            material=ivy_mat,
        )
        ivy_parts.append(leaf)

    vine_specs = [
        (-0.22, -0.04, 0.56, 7),
        (-0.14, -0.11, 0.76, 9),
        (-0.04, -0.14, 0.48, 6),
        (0.06, -0.13, 0.68, 8),
        (0.15, -0.09, 0.88, 11),
        (0.22, -0.02, 0.72, 9),
        (-0.20, 0.04, 0.44, 6),
    ]
    for v_idx, (vx, vy, v_len, n_leaves) in enumerate(vine_specs):
        top_x = ix + vx * 0.65
        top_y = iy + vy
        top_z = iz + 0.05
        ivy_parts.append(create_cylinder(
            f'Ivy_Stem_{v_idx}',
            location=(ix + vx * 0.85, top_y, top_z - v_len * 0.5),
            radius=0.003,
            depth=v_len,
            vertices=6,
            rotation=(0.0, -vx * 0.35, 0.0),
            material=ivy_mat,
            bevel_width=0.0,
        ))
        for l_i in range(n_leaves):
            t = l_i / max(1, n_leaves - 1)
            side = -1 if (l_i % 2 == 0) else 1
            lx = top_x + vx * 0.45 * t + side * 0.036 + 0.018 * math.sin(t * 4.5 + v_idx)
            ly = top_y - 0.015 * math.cos(t * 3.5 + v_idx)
            lz = top_z - t * v_len
            sc = 0.046 * (1.0 - 0.30 * t)
            leaf = create_sphere(
                f'Ivy_VineLeaf_{v_idx}_{l_i}',
                location=(lx, ly, lz),
                radius=1.0,
                scale=(sc, sc * 1.32, 0.006),
                rotation=(0.82, side * 0.48, v_idx * 0.6 + side * 0.45),
                segments=10,
                rings=6,
                material=ivy_mat,
            )
            ivy_parts.append(leaf)

    join_objects(ivy_parts, 'Plant_Hanging_Ivy', pivot_location=(ix, iy, iz + 0.08))


def build_fairy_lights(mats):
    dark_metal = mats['dark_metal']
    bulb_mat = mats['fairy_bulb']

    x_start = -1.62
    x_end = 2.55
    num_bulbs = 18

    def swag_z(x):
        u = (x - x_start) / (x_end - x_start)
        if u < 0.36:
            t = (u / 0.36) * 2.0 - 1.0
            return 3.28 + 0.16 * (t * t)
        elif u < 0.72:
            t = ((u - 0.36) / 0.36) * 2.0 - 1.0
            return 3.26 + 0.18 * (t * t)
        else:
            t = ((u - 0.72) / 0.28) * 2.0 - 1.0
            return 3.24 + 0.14 * (t * t)

    wire_segs = []
    steps = 36
    for i in range(steps):
        x0 = x_start + (x_end - x_start) * (i / steps)
        x1 = x_start + (x_end - x_start) * ((i + 1) / steps)
        z0 = swag_z(x0)
        z1 = swag_z(x1)
        xc = 0.5 * (x0 + x1)
        zc = 0.5 * (z0 + z1)
        dx = x1 - x0
        dz = z1 - z0
        length = math.sqrt(dx * dx + dz * dz)
        angle_y = math.atan2(dz, dx)
        seg = create_cylinder(
            f'FairyWire_Seg_{i}',
            location=(xc, 3.48, zc),
            radius=0.005,
            depth=length + 0.004,
            vertices=8,
            rotation=(0.0, 1.5708 - angle_y, 0.0),
            material=dark_metal,
            bevel_width=0.0,
        )
        wire_segs.append(seg)

    # Overhead pergola festoon bulbs attached directly to the underside of the carrying beams (Y = 0.48, 2.02)
    pergola_bulbs = []
    for s_idx, py_line in enumerate([0.48, 2.02]):
        px_a, px_b = -5.40, 5.40
        n_pb = 16
        for b_i in range(n_pb):
            u = (b_i + 0.5) / n_pb
            bx = px_a + (px_b - px_a) * u
            # Socket base touching the underside of the beam (Z = 3.58)
            pergola_bulbs.append(create_cylinder(
                f'PergolaSocket_{s_idx}_{b_i}',
                location=(bx, py_line, 3.56),
                radius=0.010,
                depth=0.04,
                vertices=8,
                material=dark_metal,
                bevel_width=0.0,
            ))
            pergola_bulbs.append(create_sphere(
                f'PergolaFestoon_{s_idx}_{b_i}',
                location=(bx, py_line, 3.52),
                radius=0.022,
                scale=(1.0, 1.0, 1.25),
                segments=10,
                rings=8,
                material=bulb_mat,
            ))

    join_objects(wire_segs, 'Prop_FairyLights_Wire')
    join_objects(pergola_bulbs, 'Prop_PergolaFestoon_Bulbs')

    # Required PLAN.md FairyBulb_01 .. FairyBulb_18 nodes with socket cords attached to wire
    for b_idx in range(1, num_bulbs + 1):
        u = (b_idx - 0.5) / num_bulbs
        bx = x_start + (x_end - x_start) * u
        bz = swag_z(bx) - 0.020
        bulb_name = f"FairyBulb_{b_idx:02d}"
        create_sphere(
            bulb_name,
            location=(bx, 3.46, bz),
            radius=0.024,
            scale=(1.0, 1.0, 1.25),
            segments=14,
            rings=10,
            material=bulb_mat,
        )


def build_rattan_pendant_lamps(mats):
    """
    Builds 3 Woven Rattan Dome Pendant Lamps suspended directly beneath `Pergola_MainBeam_0`
    (`X = -4.60, -3.55, -2.50`, `Y = +0.48`, `Z = 2.45`), with thick brass ceiling canopies
    and rigid brass downrods anchored to the beam so nothing floats!
    """
    rattan = mats['rattan_weave']
    oak_dark = mats['honey_oak_dark']
    brass = mats['brass']
    bulb_mat = mats['fairy_bulb']

    pendant_xs = [-4.60, -3.55, -2.50]
    py = 0.34
    pz = 2.45

    for idx, px in enumerate(pendant_xs, start=1):
        p_parts = []
        # Brass ceiling canopy disc flush against the underside of Pergola_MainBeam_0 (Z = 3.58)
        p_parts.append(create_cylinder(
            f'Pendant_{idx}_Canopy',
            location=(px, py, 3.575),
            radius=0.068,
            depth=0.032,
            vertices=24,
            material=brass,
            bevel_width=0.005,
        ))
        # Thick rigid brass downrod from beam canopy (Z = 3.58) down into the wooden finial (Z = pz + 0.14)
        rod_len = 3.58 - (pz + 0.14)
        p_parts.append(create_cylinder(
            f'Pendant_{idx}_Downrod',
            location=(px, py, (3.58 + pz + 0.14) * 0.5),
            radius=0.015,
            depth=rod_len,
            vertices=12,
            material=brass,
            bevel_width=0.0,
        ))
        # Wooden finial cap at top of shade
        p_parts.append(create_cylinder(
            f'Pendant_{idx}_Finial',
            location=(px, py, pz + 0.16),
            radius=0.048,
            depth=0.065,
            vertices=18,
            material=oak_dark,
            bevel_width=0.008,
        ))
        # Solid woven rattan dome shell (open bottom hemisphere dome)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.25, location=(px, py, pz - 0.10))
        dome_shell = bpy.context.active_object
        dome_shell.name = f'Pendant_{idx}_DomeShell'
        dome_shell.scale = (1.0, 1.0, 1.05)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bm = bmesh.new()
        bm.from_mesh(dome_shell.data)
        verts_del = [v for v in bm.verts if v.co.z < -0.04]
        bmesh.ops.delete(bm, geom=verts_del, context='VERTS')
        bm.to_mesh(dome_shell.data)
        bm.free()
        dome_shell.data.update()
        solid = dome_shell.modifiers.new(name='Solidify', type='SOLIDIFY')
        solid.thickness = 0.014
        bpy.ops.object.modifier_apply(modifier=solid.name)
        assign_material(dome_shell, rattan)
        set_smooth(dome_shell, 60.0)
        p_parts.append(dome_shell)

        # 7 Concentric horizontal woven rattan rings forming a tactile basket profile
        ring_specs = [
            (0.12, 0.095, 0.012),
            (0.08, 0.155, 0.013),
            (0.04, 0.200, 0.014),
            (-0.01, 0.232, 0.014),
            (-0.06, 0.248, 0.015),
            (-0.10, 0.254, 0.015),
            (-0.14, 0.248, 0.016),
        ]
        for r_i, (dz, maj_r, min_r) in enumerate(ring_specs):
            p_parts.append(create_torus(
                f'Pendant_{idx}_Ring_{r_i}',
                location=(px, py, pz + dz),
                major_radius=maj_r,
                minor_radius=min_r,
                major_segments=32,
                minor_segments=12,
                material=rattan,
            ))
        # Inner warm glowing Edison bulb
        p_parts.append(create_sphere(
            f'Pendant_{idx}_Bulb',
            location=(px, py, pz - 0.05),
            radius=0.052,
            scale=(1.0, 1.0, 1.25),
            segments=14,
            rings=10,
            material=bulb_mat,
        ))
        lamp_obj = join_objects(p_parts, f'Prop_RattanPendant_{idx}', pivot_location=(px, py, pz))
        if hasattr(lamp_obj, 'cycles_visibility'):
            lamp_obj.cycles_visibility.shadow = False


def build_suspended_cat_skywalk(mats):
    """
    Builds the Suspended Wooden Cat Skywalk Bridge (`Z ~ 2.94m, Y = +2.02m, X in [-2.20, +2.75]`)
    anchored at X = -2.20 into the Partition Wall, at X = +2.70 into vertical sisal posts rising
    from the Right Cat Tree, and suspended directly beneath `Pergola_MainBeam_1` (`Y = +2.02, Z = 3.66`)
    via 10 thick vertical sisal ropes with wooden ceiling clamps!
    """
    oak_wood = mats['honey_oak_wood']
    oak_dark = mats['honey_oak_dark']
    sisal = mats['sisal_rope']

    sky_parts = []
    x_min, x_max = -2.18, 2.74
    y_center = 2.02
    num_slats = 32

    def bridge_z(u):
        return 3.16 - 0.10 * math.sin(u * math.pi)

    # Left Wall Bracket anchoring the skywalk directly to the Partition Wall post (X = -2.20)
    sky_parts.append(create_box(
        'Skywalk_LeftWallMount',
        location=(-2.18, y_center, 3.14),
        dimensions=(0.12, 0.52, 0.16),
        material=oak_dark,
        bevel_width=0.008,
    ))
    # Left Support Bridge Deck & Twin Vertical Sisal Posts at rear corners of Left Cat Tree (X=-1.15, Y=3.31)
    sky_parts.append(create_box(
        'Skywalk_LeftLandingDeck',
        location=(-1.15, 2.66, 3.12),
        dimensions=(0.56, 1.44, 0.052),
        material=oak_wood,
        bevel_width=0.010,
    ))
    for lp_x in (-1.36, -0.94):
        sky_parts.append(create_cylinder(
            f'Skywalk_LeftTreePost_{lp_x:.2f}',
            location=(lp_x, 3.31, 2.615),
            radius=0.055,
            depth=0.97,
            vertices=20,
            material=sisal,
            bevel_width=0.004,
        ))

    # Right End Support Bridge Platform connecting Skywalk (Y=2.02) back to Right Cat Tree rear corners (Y=3.31)
    sky_parts.append(create_box(
        'Skywalk_RightLandingDeck',
        location=(2.70, 2.66, 3.14),
        dimensions=(0.60, 1.44, 0.055),
        material=oak_wood,
        bevel_width=0.010,
    ))
    # Two vertical sisal support posts at rear corners of the Right Cat Tree's upper platform (Y=3.31, Z=1.65)
    for sp_x in (2.46, 2.94):
        sky_parts.append(create_cylinder(
            f'Skywalk_RightTreePost_{sp_x:.2f}',
            location=(sp_x, 3.31, 2.41),
            radius=0.058,
            depth=1.42,
            vertices=20,
            material=sisal,
            bevel_width=0.004,
        ))

    # 32 Wooden deck slats (width 0.36 so they sit cleanly between the handrail posts at Y = 2.02 +/- 0.20)
    for i in range(num_slats):
        u = i / (num_slats - 1)
        sx = x_min + (x_max - x_min) * u
        sz = bridge_z(u)
        slope = -0.10 * math.pi * math.cos(u * math.pi) / (x_max - x_min)
        pitch = -math.atan(slope)
        sky_parts.append(create_box(
            f'Skywalk_Slat_{i}',
            location=(sx, y_center, sz),
            dimensions=(0.132, 0.36, 0.030),
            rotation=(0.0, pitch, 0.0),
            material=oak_wood if (i % 2 == 0) else oak_dark,
            bevel_width=0.005,
        ))

    # 8 Pairs of wooden handrail posts + thick vertical sisal suspension ropes up to Pergola_MainBeam_1
    num_posts = 8
    for p_i in range(num_posts):
        u = p_i / (num_posts - 1)
        px = x_min + (x_max - x_min) * u
        pz = bridge_z(u)
        for side in (-1, 1):
            py = y_center + side * 0.20
            sky_parts.append(create_cylinder(
                f'Skywalk_Post_{p_i}_{side}',
                location=(px, py, pz + 0.11),
                radius=0.018,
                depth=0.22,
                vertices=12,
                material=oak_dark,
                bevel_width=0.003,
            ))
            if p_i in (0, 2, 4, 6, 7):
                z_rope_bot = pz + 0.222
                z_rope_top = 3.595
                rope_len = z_rope_top - z_rope_bot
                sky_parts.append(create_cylinder(
                    f'Skywalk_SuspRope_{p_i}_{side}',
                    location=(px, py, 0.5 * (z_rope_bot + z_rope_top)),
                    radius=0.015,
                    depth=rope_len,
                    vertices=10,
                    material=sisal,
                    bevel_width=0.0,
                ))
                # Wooden ceiling clamp at Z = 3.62
                sky_parts.append(create_cylinder(
                    f'Skywalk_CeilingClamp_{p_i}_{side}',
                    location=(px, py, 3.62),
                    radius=0.032,
                    depth=0.05,
                    vertices=14,
                    material=oak_dark,
                    bevel_width=0.005,
                ))

    # Twin continuous sisal handrail ropes & under-deck wooden side stringer beams
    rope_segs = 24
    for r_i in range(rope_segs):
        u0 = r_i / rope_segs
        u1 = (r_i + 1) / rope_segs
        x0 = x_min + (x_max - x_min) * u0
        x1 = x_min + (x_max - x_min) * u1
        z0 = bridge_z(u0)
        z1 = bridge_z(u1)
        xc = 0.5 * (x0 + x1)
        zc = 0.5 * (z0 + z1)
        dx = x1 - x0
        dz = z1 - z0
        seg_len = math.sqrt(dx * dx + dz * dz)
        ang_y = math.atan2(dz, dx)
        hr_rad = 0.013 if (r_i % 2 == 0) else 0.0115
        st_w = 0.038 if (r_i % 2 == 0) else 0.032
        for side in (-1, 1):
            py = y_center + side * 0.20
            sky_parts.append(create_cylinder(
                f'Skywalk_Handrail_{r_i}_{side}',
                location=(xc, py, zc + 0.19),
                radius=hr_rad,
                depth=seg_len - 0.002,
                vertices=10,
                rotation=(0.0, 1.5708 - ang_y, 0.0),
                material=sisal,
                bevel_width=0.0,
            ))
            sky_parts.append(create_box(
                f'Skywalk_StringerBeam_{r_i}_{side}',
                location=(xc, py * 0.90 + y_center * 0.10, zc - 0.018),
                dimensions=(seg_len - 0.002, st_w, 0.036),
                rotation=(0.0, -ang_y, 0.0),
                material=oak_dark,
                bevel_width=0.004,
            ))

    sky_obj = join_objects(sky_parts, 'Furniture_Suspended_CatSkywalk', pivot_location=(0.25, y_center, 2.92))
    if hasattr(sky_obj, 'cycles_visibility'):
        sky_obj.cycles_visibility.shadow = True


def create_acrylic_hemisphere_dome(name, location, radius, glass_mat):
    """Creates a crystal-clear acrylic space-capsule bubble bowl for cats."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=radius, location=location)
    obj = bpy.context.active_object
    obj.name = name
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    verts_to_del = [v for v in bm.verts if v.co.z > 0.005]
    bmesh.ops.delete(bm, geom=verts_to_del, context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    solid = obj.modifiers.new(name='Solidify', type='SOLIDIFY')
    solid.thickness = 0.009
    bpy.ops.object.modifier_apply(modifier=solid.name)
    assign_material(obj, glass_mat)
    set_smooth(obj, 60.0)
    return obj


def build_honeycomb_and_bridges(mats):
    """
    Builds a 100% floor-grounded Back-Wall Cat Climbing & Bookcase System:
      1. Floor-Standing Apricot-Pearwood Cat-Cubby & Bookcase Credenza Base (`X in [-0.52, +1.68], Y = 3.24, Z in [0.0, 0.84]`)
         resting directly on the floor (`Z = 0.0`) with 4 cubby bays, books, and plush cat pads.
      2. 7 Interlocking Wooden Hexagonal Honeycomb Wall Cubbies (`Z in [0.84, 2.48]`) stacked directly on top of
         the credenza base with solid wooden support cradles and back panels flush against the back wall (`Y = 3.50`).
      3. 2 Arched Wooden Cat Bridges with solid curved pale hinoki/birch arch beams resting physically on the Left Cat Tree
         platforms and the Honeycomb Credenza / Hexagons.
      4. 2 Clear Acrylic Space-Capsule Cat Bowls (`Glass_CatBubble_1`, `Glass_CatBubble_2`) supported by a full-height
         vertical sisal-wrapped post down to the floor (`Z = 0.0`) and thick pale birch/hinoki cantilever arms into the Right Cat Tree.
    """
    oak_wood = mats['honey_oak_wood']
    oak_dark = mats['honey_oak_dark']
    sisal = mats['sisal_rope']
    cream_plush = mats['boucle_cream']
    sage_boucle = mats['boucle_sage']
    terra_boucle = mats['boucle_terracotta']
    ivy_mat = mats['foliage_ivy']
    monstera_mat = mats['foliage_monstera']
    glass = mats['glass_clear']
    brass = mats['brass']
    pot_mat = mats['terracotta_pot']

    hc_parts = []
    hy = 3.25

    # ==========================================================================
    # 1. FLOOR-STANDING HONEY-OAK CAT-CUBBY & BOOKCASE CREDENZA BASE (Z in [0.0, 0.84])
    # ==========================================================================
    cred_x_min, cred_x_max = -0.52, 1.68
    cred_xc = 0.5 * (cred_x_min + cred_x_max)
    cred_w = cred_x_max - cred_x_min
    cred_d = 0.42

    # Plinth base resting on Z = 0.0 (Z in [0.0, 0.09])
    hc_parts.append(create_box(
        'Credenza_PlinthBase',
        location=(cred_xc, hy, 0.045),
        dimensions=(cred_w, cred_d, 0.09),
        material=oak_dark,
        bevel_width=0.008,
    ))
    # Back panel behind dividers & shelves (Y in [3.465, 3.489])
    hc_parts.append(create_box(
        'Credenza_BackPanel',
        location=(cred_xc, 3.477, 0.443),
        dimensions=(cred_w - 0.04, 0.024, 0.70),
        material=oak_dark,
        bevel_width=0.004,
    ))
    # Middle shelf (Z = 0.44, shallower depth 0.38 so it doesn't share front/back Y faces with dividers)
    hc_parts.append(create_box(
        'Credenza_MidShelf',
        location=(cred_xc, hy, 0.44),
        dimensions=(cred_w - 0.06, cred_d - 0.04, 0.038),
        material=oak_wood,
        bevel_width=0.006,
    ))
    hc_parts.append(create_box(
        'Credenza_TopSlab',
        location=(cred_xc, hy, 0.82),
        dimensions=(cred_w + 0.04, cred_d + 0.04, 0.048),
        material=oak_wood,
        bevel_width=0.010,
    ))
    # 5 Vertical dividers creating 4 cubby bays (Z in [0.093, 0.793], strictly between PlinthBase and TopSlab)
    div_xs = [-0.50, 0.05, 0.58, 1.12, 1.66]
    for d_i, dx in enumerate(div_xs):
        hc_parts.append(create_box(
            f'Credenza_Divider_{d_i}',
            location=(dx, hy, 0.443),
            dimensions=(0.042, cred_d, 0.70),
            material=oak_wood,
            bevel_width=0.005,
            rotate_uv=True,
        ))

    # Populate the 4x2 Credenza Cubby Bays with books, plush cat beds, and ceramic planters
    book_palette = [mats['book_terracotta'], mats['book_sage'], mats['book_cream'], mats['book_ochre'], mats['book_taupe']]
    for bay_i in range(4):
        bx_c = 0.5 * (div_xs[bay_i] + div_xs[bay_i + 1])
        # Lower bay (Z = 0.09): alternating cozy cat cushion pads & book rows
        if bay_i in (1, 3):
            hc_parts.append(create_box(
                f'Credenza_CatPad_Low_{bay_i}',
                location=(bx_c, hy - 0.02, 0.118),
                dimensions=(0.44, 0.34, 0.05),
                material=cream_plush if bay_i == 1 else sage_boucle,
                bevel_width=0.015,
            ))
        else:
            for b_k in range(6):
                hc_parts.append(create_box(
                    f'Credenza_BookLow_{bay_i}_{b_k}',
                    location=(bx_c - 0.16 + b_k * 0.054, hy - 0.02, 0.215),
                    dimensions=(0.042, 0.22, 0.24 + (b_k % 3) * 0.02),
                    material=book_palette[(bay_i + b_k) % len(book_palette)],
                    bevel_width=0.004,
                ))
        # Upper bay (Z = 0.46): books & small terracotta pot
        for b_k in range(5):
            hc_parts.append(create_box(
                f'Credenza_BookHigh_{bay_i}_{b_k}',
                location=(bx_c - 0.15 + b_k * 0.050, hy - 0.02, 0.585),
                dimensions=(0.040, 0.21, 0.22 + (b_k % 2) * 0.03),
                material=book_palette[(bay_i * 2 + b_k) % len(book_palette)],
                bevel_width=0.004,
            ))
        if bay_i % 2 == 1:
            hc_parts.append(create_cylinder(
                f'Credenza_MiniPot_{bay_i}',
                location=(bx_c + 0.14, hy - 0.04, 0.53),
                radius=0.055,
                depth=0.13,
                vertices=16,
                material=pot_mat,
                bevel_width=0.006,
            ))

    # ==========================================================================
    # 2. 7 INTERLOCKING WOODEN HEXAGONAL HONEYCOMB CUBBIES RESTING ON CREDENZA (Z = 0.84)
    # ==========================================================================
    hex_r = 0.268
    hex_depth_base = 0.35
    side_len = hex_r * 0.94
    plank_thick = 0.034
    hex_y = 3.27

    # Spaced so adjacent hexagons have a clean 3cm architectural reveal and never share coplanar side faces
    hex_centers = [
        (0.24, 1.09),
        (0.80, 1.09),
        (1.36, 1.09),
        (0.52, 1.56),
        (1.08, 1.56),
        (0.80, 2.03),
        (1.36, 2.03),
    ]
    # Wooden cradle blocks under the outer lower hexagons
    for cr_x in (0.04, 0.52, 1.08, 1.56):
        hc_parts.append(create_box(
            f'Honeycomb_BaseCradle_{cr_x:.2f}',
            location=(cr_x, hex_y, 0.892),
            dimensions=(0.14, hex_depth_base - 0.06, 0.09),
            material=oak_dark,
            bevel_width=0.006,
        ))

    for h_idx, (hx, hz) in enumerate(hex_centers):
        row_idx = 0 if h_idx < 3 else (1 if h_idx < 5 else 2)
        h_depth = hex_depth_base - row_idx * 0.024
        # Solid wooden back-plate behind the hexagon sides (Y in [3.465, 3.485])
        hc_parts.append(create_cylinder(
            f'Honeycomb_{h_idx}_BackPlate',
            location=(hx, 3.475, hz),
            radius=hex_r * 0.88,
            depth=0.020,
            vertices=6,
            rotation=(1.5708, 0.5236, 0.0),
            material=oak_dark,
            bevel_width=0.004,
        ))
        for side_i in range(6):
            ang = side_i * (math.pi / 3.0)
            dist = hex_r * math.cos(math.pi / 6.0)
            px = hx + dist * math.sin(ang)
            pz = hz + dist * math.cos(ang)
            s_depth = h_depth if (side_i % 2 == 0) else (h_depth - 0.008)
            hc_parts.append(create_box(
                f'Honeycomb_{h_idx}_Side_{side_i}',
                location=(px, hex_y, pz),
                dimensions=(side_len, s_depth, plank_thick),
                rotation=(0.0, ang, 0.0),
                material=oak_wood if (h_idx % 2 == 0) else oak_dark,
                bevel_width=0.005,
            ))
        hc_parts.append(create_box(
            f'Honeycomb_{h_idx}_Pad',
            location=(hx, hex_y - 0.01, hz - hex_r * 0.72),
            dimensions=(side_len * 0.86, h_depth - 0.05, 0.028),
            material=cream_plush,
            bevel_width=0.010,
        ))

    # Miniature book stacks inside Hex 1 & Hex 4, and lush cascading leaves over Hex 5 & Hex 6
    for b_i in range(3):
        hc_parts.append(create_box(
            f'Honeycomb_BookStack1_{b_i}',
            location=(0.80, hex_y - 0.02, 0.935 + b_i * 0.034),
            dimensions=(0.17 - b_i * 0.015, 0.18, 0.030),
            material=book_palette[b_i],
            bevel_width=0.003,
        ))
    for b_i in range(4):
        hc_parts.append(create_box(
            f'Honeycomb_BookVert_{b_i}',
            location=(1.00 + b_i * 0.040, hex_y - 0.02, 1.46),
            dimensions=(0.032, 0.17, 0.16),
            material=book_palette[b_i % len(book_palette)],
            bevel_width=0.003,
        ))
    for l_i in range(16):
        t = l_i / 15.0
        lx = 0.62 - 0.12 * math.sin(t * math.pi) + ((l_i % 3) - 1) * 0.04
        ly = hex_y - 0.16 - (l_i % 2) * 0.03
        lz = 2.25 - t * 0.62
        hc_parts.append(create_sphere(
            f'Honeycomb_Leaf_{l_i}',
            location=(lx, ly, lz),
            radius=1.0,
            scale=(0.052, 0.064, 0.014),
            rotation=(0.55, 0.25, l_i * 0.5),
            segments=10,
            rings=6,
            material=monstera_mat if (l_i % 2 == 0) else ivy_mat,
        ))

    join_objects(hc_parts, 'Furniture_Honeycomb_CatWall', pivot_location=(0.80, hy, 1.20))

    # ==========================================================================
    # 3. 2 ARCHED HONEY-OAK CAT BRIDGES (100% Connected to Platforms at Both Ends!)
    # ==========================================================================
    bridge_parts = []
    bridge_configs = [
        ('Upper', -0.82, 0.48, 3.16, 2.13, 2.04, 0.15, 16),
        ('Lower', -0.88, -0.36, 3.16, 1.135, 0.87, 0.12, 12),
    ]
    for b_name, x0, x1, by, z0, z1, arch_h, n_rungs in bridge_configs:
        bridge_parts.append(create_box(
            f'CatBridge_{b_name}_EndMountL',
            location=(x0, by, z0 - 0.025),
            dimensions=(0.08, 0.27, 0.042),
            material=oak_dark,
            bevel_width=0.005,
        ))
        bridge_parts.append(create_box(
            f'CatBridge_{b_name}_EndMountR',
            location=(x1, by, z1 - 0.025),
            dimensions=(0.08, 0.27, 0.042),
            material=oak_dark,
            bevel_width=0.005,
        ))
        for r_i in range(n_rungs):
            u = r_i / (n_rungs - 1)
            rx = x0 + (x1 - x0) * u
            rz = z0 + (z1 - z0) * u + arch_h * math.sin(u * math.pi)
            bridge_parts.append(create_cylinder(
                f'CatBridge_{b_name}_Rung_{r_i}',
                location=(rx, by, rz),
                radius=0.020,
                depth=0.30,
                vertices=14,
                rotation=(1.5708, 0.0, 0.0),
                material=oak_wood if (r_i % 2 == 0) else oak_dark,
                bevel_width=0.004,
            ))
            if r_i < n_rungs - 1:
                u_next = (r_i + 1) / (n_rungs - 1)
                rx_next = x0 + (x1 - x0) * u_next
                rz_next = z0 + (z1 - z0) * u_next + arch_h * math.sin(u_next * math.pi)
                seg_xc = 0.5 * (rx + rx_next)
                seg_zc = 0.5 * (rz + rz_next)
                dx = rx_next - rx
                dz = rz_next - rz
                seg_len = math.sqrt(dx * dx + dz * dz)
                pitch = -math.atan2(dz, dx)
                for side in (-1, 1):
                    bridge_parts.append(create_box(
                        f'CatBridge_{b_name}_ArchBeam_{r_i}_{side}',
                        location=(seg_xc, by + side * 0.168, seg_zc),
                        dimensions=(max(0.02, seg_len - 0.016), 0.032, 0.050),
                        rotation=(0.0, pitch, 0.0),
                        material=oak_wood,
                        bevel_width=0.004,
                    ))
    join_objects(bridge_parts, 'Furniture_Arched_CatBridges', pivot_location=(-0.36, 3.16, 1.50))

    # ==========================================================================
    # 4. 2 CLEAR ACRYLIC SPACE-CAPSULE CAT BOWLS FRAMED BETWEEN TWIN SISAL COLUMNS
    # ==========================================================================
    ring_frames = []
    ring_frames.append(create_box(
        'CatBubble_PostFloorBase',
        location=(1.94, 3.08, 0.03),
        dimensions=(0.48, 0.58, 0.06),
        material=oak_wood,
        bevel_width=0.010,
    ))
    ring_frames.append(create_cylinder(
        'CatBubble_SupportSisalPost',
        location=(1.84, 3.08, 1.58),
        radius=0.086,
        depth=3.04,
        vertices=24,
        material=sisal,
        bevel_width=0.005,
        uv_scale=(0.45, 0.45),
    ))

    bubble_configs = [
        ('1', (2.17, 3.08, 2.04), 0.22),
        ('2', (2.17, 3.08, 1.28), 0.22),
    ]
    for b_id, (bx, by, bz), b_rad in bubble_configs:
        ring_frames.append(create_torus(
            f'CatBubble_WoodRing_{b_id}',
            location=(bx, by, bz),
            major_radius=b_rad + 0.038,
            minor_radius=0.036,
            major_segments=36,
            minor_segments=16,
            scale=(1.0, 1.0, 0.58),
            material=oak_wood,
        ))
        ring_frames.append(create_torus(
            f'CatBubble_BrassRim_{b_id}',
            location=(bx, by, bz + 0.014),
            major_radius=b_rad + 0.008,
            minor_radius=0.009,
            major_segments=32,
            minor_segments=12,
            material=brass,
        ))
        ring_frames.append(create_box(
            f'CatBubble_CrossBridge_{b_id}',
            location=(2.17, by, bz),
            dimensions=(0.74, 0.24, 0.052),
            material=oak_wood,
            bevel_width=0.008,
        ))
        ring_frames.append(create_box(
            f'CatBubble_WallArm_{b_id}',
            location=(bx, 3.30, bz - 0.046),
            dimensions=(0.30, 0.36, 0.044),
            material=oak_dark,
            bevel_width=0.008,
        ))
        ring_frames.append(create_sphere(
            f'CatBubble_InnerPad_{b_id}',
            location=(bx, by, bz - b_rad * 0.55),
            radius=1.0,
            scale=(b_rad * 0.72, b_rad * 0.72, 0.045),
            segments=20,
            rings=12,
            material=cream_plush,
        ))
        create_acrylic_hemisphere_dome(f'Glass_CatBubble_{b_id}', (bx, by, bz), b_rad, glass)

    join_objects(ring_frames, 'Furniture_CatBubble_Frames')


def build_backright_arched_bookcase(mats):
    """
    Fills the empty back-right wall (`X in [+3.42, +5.48], Y = +3.24, Z in [0.0, 3.42]`)
    between the Right Cat Tree and the Right Window Wall with a Grand Floor-to-Ceiling
    Honey-Oak 2-Bay Arched Bookcase & Lower Wainscoted Cabinet packed with 48+ books,
    ceramic vases, and trailing pothos foliage.
    """
    oak_wood = mats['honey_oak_wood']
    oak_dark = mats['honey_oak_dark']
    brass = mats['brass']
    ceramic = mats['ceramic_white']
    pot_mat = mats['terracotta_pot']
    ivy_mat = mats['foliage_ivy']
    monstera_mat = mats['foliage_monstera']
    cream_plush = mats['boucle_cream']
    book_palette = [
        mats['book_terracotta'],
        mats['book_sage'],
        mats['book_cream'],
        mats['book_ochre'],
        mats['book_taupe'],
    ]

    bk_parts = []
    x_min, x_max = 3.44, 5.48
    xc = 0.5 * (x_min + x_max)
    w_tot = x_max - x_min
    by = 3.24
    depth = 0.42

    # 1. Lower Wainscoted Cabinet Base resting on the floor (Z in [0.0, 0.80])
    bk_parts.append(create_box(
        'BRBookcase_LowerCabinet',
        location=(xc, by, 0.40),
        dimensions=(w_tot, depth, 0.80),
        material=oak_wood,
        bevel_width=0.010,
    ))
    bk_parts.append(create_box(
        'BRBookcase_CounterTop',
        location=(xc, by - 0.01, 0.826),
        dimensions=(w_tot + 0.06, depth + 0.04, 0.048),
        material=oak_dark,
        bevel_width=0.008,
    ))
    # 4 Recessed Cabinet Doors + Brass Knobs on Lower Cabinet
    for d_i in range(4):
        dx = x_min + (d_i + 0.5) * (w_tot / 4.0)
        bk_parts.append(create_box(
            f'BRBookcase_DoorFrame_{d_i}',
            location=(dx, by - depth * 0.5 - 0.014, 0.41),
            dimensions=(w_tot / 4.0 - 0.05, 0.022, 0.62),
            material=oak_dark,
            bevel_width=0.005,
        ))
        bk_parts.append(create_sphere(
            f'BRBookcase_DoorKnob_{d_i}',
            location=(dx + (0.14 if d_i % 2 == 0 else -0.14), by - depth * 0.5 - 0.032, 0.45),
            radius=0.016,
            segments=12,
            rings=8,
            material=brass,
        ))

    # 2. Upper 2-Bay Arched Bookcase (Z in [0.85, 3.36])
    bk_parts.append(create_box(
        'BRBookcase_BackPanel',
        location=(xc, 3.458, 2.105),
        dimensions=(w_tot - 0.04, 0.024, 2.50),
        material=oak_dark,
        bevel_width=0.004,
    ))
    # 3 Vertical Bookcase Uprights (Y in [3.04, 3.44], Z in [0.852, 3.358])
    upright_xs = [x_min + 0.03, xc, x_max - 0.03]
    for u_i, ux in enumerate(upright_xs):
        bk_parts.append(create_box(
            f'BRBookcase_Upright_{u_i}',
            location=(ux, by, 2.105),
            dimensions=(0.06, depth - 0.02, 2.506),
            material=oak_wood,
            bevel_width=0.006,
            rotate_uv=True,
        ))
    # Top Crown Cornice (Z in [3.36, 3.44]) + 2 Arched Valance Headers
    bk_parts.append(create_box(
        'BRBookcase_TopCornice',
        location=(xc, by - 0.01, 3.40),
        dimensions=(w_tot + 0.08, depth + 0.06, 0.08),
        material=oak_dark,
        bevel_width=0.010,
    ))
    for bay_i in range(2):
        b_xc = 0.5 * (upright_xs[bay_i] + upright_xs[bay_i + 1])
        bk_parts.append(create_box(
            f'BRBookcase_ArchHeader_{bay_i}',
            location=(b_xc, by - depth * 0.44, 3.28),
            dimensions=(w_tot * 0.45, 0.04, 0.14),
            material=oak_wood,
            bevel_width=0.008,
        ))

    # 4 Upper Shelf Tiers (Z = 1.36, 1.88, 2.40, 2.92) packed with 48+ books, vases & trailing vines
    shelf_zs = [1.36, 1.88, 2.40, 2.92]
    for s_i, sz in enumerate(shelf_zs):
        bk_parts.append(create_box(
            f'BRBookcase_Shelf_{s_i}',
            location=(xc, by, sz),
            dimensions=(w_tot - 0.08, depth - 0.06, 0.040),
            material=oak_wood,
            bevel_width=0.006,
        ))

    all_tier_zs = [0.85] + [sz + 0.02 for sz in shelf_zs]
    for t_idx, tz in enumerate(all_tier_zs):
        for bay_i in range(2):
            bx0 = upright_xs[bay_i] + 0.06
            bx1 = upright_xs[bay_i + 1] - 0.06
            # Vertical row of 6 books on left side of each bay
            cur_bx = bx0 + 0.02
            for b_k in range(6):
                bw = 0.038 + ((b_k + t_idx) % 3) * 0.008
                bh = 0.25 + ((b_k * 2 + bay_i) % 3) * 0.035
                bd = 0.22 + (b_k % 2) * 0.02
                tilt = -0.07 if b_k == 5 else 0.0
                bk_parts.append(create_box(
                    f'BRBook_V_{t_idx}_{bay_i}_{b_k}',
                    location=(cur_bx + bw * 0.5, by - 0.03, tz + bh * 0.5),
                    dimensions=(bw, bd, bh),
                    rotation=(0.0, tilt, 0.0),
                    material=book_palette[(t_idx + bay_i * 2 + b_k) % len(book_palette)],
                    bevel_width=0.004,
                ))
                cur_bx += bw + 0.005

            # Right side of each bay: horizontal book stack or ceramic vase / cozy cat pad
            rhs_x = bx1 - 0.16
            if (t_idx + bay_i) % 2 == 0:
                for st_k in range(3):
                    bk_parts.append(create_box(
                        f'BRBook_Stack_{t_idx}_{bay_i}_{st_k}',
                        location=(rhs_x, by - 0.03, tz + 0.02 + st_k * 0.038),
                        dimensions=(0.22 - st_k * 0.015, 0.20, 0.035),
                        material=book_palette[(t_idx + st_k) % len(book_palette)],
                        bevel_width=0.004,
                    ))
            else:
                bk_parts.append(create_cylinder(
                    f'BRBookcase_Vase_{t_idx}_{bay_i}',
                    location=(rhs_x, by - 0.03, tz + 0.11),
                    radius=0.062,
                    depth=0.22,
                    vertices=20,
                    material=ceramic if bay_i == 0 else pot_mat,
                    bevel_width=0.010,
                ))

    # Cascading pothos vine draping down the right side of the bookcase
    for v_i in range(14):
        t = v_i / 13.0
        bk_parts.append(create_sphere(
            f'BRBookcase_VineLeaf_{v_i}',
            location=(x_max - 0.12 + ((v_i % 3) - 1) * 0.04, by - 0.20, 2.95 - t * 0.85),
            radius=1.0,
            scale=(0.048, 0.060, 0.012),
            rotation=(0.60, 0.25, v_i * 0.6),
            segments=10,
            rings=6,
            material=ivy_mat if (v_i % 2 == 0) else monstera_mat,
        ))

    join_objects(bk_parts, 'Furniture_BackRight_Bookcase', pivot_location=(xc, by, 0.0))


def create_midcentury_cafe_chair(name, location, yaw, mats, cushion_mat=None):
    """
    Builds a warm Mid-Century Modern Honey-Oak & Bouclé Café Chair resting on the floor (`Z = 0.0`)
    with 4 splayed tapered wooden legs, upholstered seat cushion, and curved wooden backrest.
    """
    oak_wood = mats['honey_oak_wood']
    oak_dark = mats['honey_oak_dark']
    c_mat = cushion_mat if cushion_mat is not None else mats['boucle_cream']

    x, y, z = location
    cos_y = math.cos(yaw)
    sin_y = math.sin(yaw)

    def to_world(lx, ly, lz):
        return (x + lx * cos_y - ly * sin_y, y + lx * sin_y + ly * cos_y, z + lz)

    parts = []
    # Seat frame & plush cushion at Z = 0.44
    parts.append(create_cylinder(
        f'{name}_SeatFrame',
        location=to_world(0.0, 0.0, 0.42),
        radius=0.23,
        depth=0.032,
        vertices=28,
        material=oak_wood,
        bevel_width=0.006,
    ))
    parts.append(create_cylinder(
        f'{name}_SeatCushion',
        location=to_world(0.0, 0.0, 0.455),
        radius=0.22,
        depth=0.048,
        vertices=28,
        material=c_mat,
        bevel_width=0.016,
    ))
    # 4 Splayed tapered legs resting on Z = 0.0
    leg_offsets = [(-0.15, -0.15), (0.15, -0.15), (-0.15, 0.15), (0.15, 0.15)]
    for l_i, (lx_o, ly_o) in enumerate(leg_offsets):
        p_top = Vector(to_world(lx_o * 0.85, ly_o * 0.85, 0.41))
        p_bot = Vector(to_world(lx_o * 1.12, ly_o * 1.12, 0.0))
        l_vec = p_top - p_bot
        l_mid = (p_top + p_bot) * 0.5
        l_rot = l_vec.normalized().to_track_quat('Z', 'Y').to_euler()
        parts.append(create_cylinder(
            f'{name}_Leg_{l_i}',
            location=(l_mid.x, l_mid.y, l_mid.z),
            radius=0.018,
            depth=l_vec.length,
            vertices=12,
            rotation=(l_rot.x, l_rot.y, l_rot.z),
            material=oak_wood,
            bevel_width=0.003,
        ))
    # 2 Backrest Uprights rising from rear of seat (Z = 0.41) to Z = 0.775 along polar angle +/-0.72 rad
    post_angle = 0.72
    r_post_bot = 0.202
    r_post_top = 0.232
    z_post_bot = 0.410
    z_post_top = 0.775
    for side in (-1, 1):
        ang_p = side * post_angle
        p_bot = Vector(to_world(r_post_bot * math.sin(ang_p), r_post_bot * math.cos(ang_p), z_post_bot))
        p_top = Vector(to_world(r_post_top * math.sin(ang_p), r_post_top * math.cos(ang_p), z_post_top))
        u_vec = p_top - p_bot
        u_mid = (p_top + p_bot) * 0.5
        u_rot = u_vec.normalized().to_track_quat('Z', 'Y').to_euler()
        parts.append(create_cylinder(
            f'{name}_BackStile_{side}',
            location=(u_mid.x, u_mid.y, u_mid.z),
            radius=0.017,
            depth=u_vec.length,
            vertices=16,
            rotation=(u_rot.x, u_rot.y, u_rot.z),
            material=oak_dark,
            bevel_width=0.004,
        ))

    # Continuous steam-bent curved wooden backrest (Z in [0.665, 0.782], theta in [-0.84, +0.84])
    # Shares the exact polar radius R(z) of the two BackStile uprights at theta = +/-0.72 rad so the posts are 100% connected
    mesh_rail = bpy.data.meshes.new(f'{name}_BackRail_Mesh')
    rail_obj = bpy.data.objects.new(f'{name}_BackRail', mesh_rail)
    bpy.context.scene.collection.objects.link(rail_obj)

    bm = bmesh.new()
    n_arc = 24
    theta_min, theta_max = -0.84, 0.84
    z_rail_bot, z_rail_top = 0.665, 0.782
    half_thick = 0.019

    def r_at_z(lz):
        t_z = (lz - z_post_bot) / (z_post_top - z_post_bot)
        return r_post_bot + (r_post_top - r_post_bot) * t_z

    r_bot_in = r_at_z(z_rail_bot) - half_thick
    r_bot_out = r_at_z(z_rail_bot) + half_thick
    r_top_in = r_at_z(z_rail_top) - half_thick
    r_top_out = r_at_z(z_rail_top) + half_thick

    rings = []
    for i in range(n_arc + 1):
        u = i / n_arc
        th = theta_min + (theta_max - theta_min) * u
        s_th, c_th = math.sin(th), math.cos(th)
        v_bi = bm.verts.new(to_world(r_bot_in * s_th, r_bot_in * c_th, z_rail_bot))
        v_bo = bm.verts.new(to_world(r_bot_out * s_th, r_bot_out * c_th, z_rail_bot))
        v_to = bm.verts.new(to_world(r_top_out * s_th, r_top_out * c_th, z_rail_top))
        v_ti = bm.verts.new(to_world(r_top_in * s_th, r_top_in * c_th, z_rail_top))
        rings.append((v_bi, v_bo, v_to, v_ti))

    for i in range(n_arc):
        bi0, bo0, to0, ti0 = rings[i]
        bi1, bo1, to1, ti1 = rings[i + 1]
        bm.faces.new((bi0, bi1, ti1, ti0))  # Inner concave face
        bm.faces.new((bo1, bo0, to0, to1))  # Outer convex face
        bm.faces.new((ti0, ti1, to1, to0))  # Top face
        bm.faces.new((bo0, bo1, bi1, bi0))  # Bottom face

    # Left & right end-cap faces
    bi0, bo0, to0, ti0 = rings[0]
    bm.faces.new((bo0, bi0, ti0, to0))
    biN, boN, toN, tiN = rings[-1]
    bm.faces.new((biN, boN, toN, tiN))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh_rail)
    bm.free()

    bev = rail_obj.modifiers.new(name='Bevel', type='BEVEL')
    bev.width = 0.006
    bev.segments = 2
    bev.limit_method = 'ANGLE'
    bev.angle_limit = math.radians(35.0)
    bpy.context.view_layer.objects.active = rail_obj
    bpy.ops.object.modifier_apply(modifier=bev.name)

    assign_material(rail_obj, oak_wood)
    project_planar_uv(rail_obj, plane='XZ', margin=0.02)
    set_smooth(rail_obj, 45.0)
    parts.append(rail_obj)

    return join_objects(parts, name, pivot_location=location)


def build_indoor_floor_plants_and_signs(mats):
    """
    Adds 3 Large Floor-Standing Indoor Tropical Planters (`Z = 0.0`), a Potted Windowsill Planter
    on the Right Windowsill (`Z = 0.50`), and a Wooden A-Frame Sidewalk Chalkboard Sign near the entrance.
    """
    oak_wood = mats['honey_oak_wood']
    oak_dark = mats['honey_oak_dark']
    rattan = mats['rattan_weave']
    ceramic = mats['ceramic_white']
    pot_terra = mats['terracotta_pot']
    monstera_mat = mats['foliage_monstera']
    ivy_mat = mats['foliage_ivy']
    olive_mat = mats['foliage_olive']
    menu_mat = mats['menu_board']

    plant_parts = []

    # 1. Tall Potted Monstera / Fiddle-Leaf Floor Planter in Upper-Left Lounge Corner (X = -1.84, Y = +2.50, Z = 0.0)
    p1_x, p1_y = -1.84, 2.50
    plant_parts.append(create_cylinder(
        'FloorPlant1_Basket',
        location=(p1_x, p1_y, 0.22),
        radius=0.21,
        depth=0.44,
        vertices=24,
        material=rattan,
        bevel_width=0.015,
    ))
    plant_parts.append(create_torus(
        'FloorPlant1_Rim',
        location=(p1_x, p1_y, 0.43),
        major_radius=0.21,
        minor_radius=0.022,
        material=rattan,
    ))
    p1_leaves = [
        ((-0.24, -0.18, 0.72), (0.35, -0.45, 0.55), 1.35),
        ((0.22, -0.20, 0.68), (0.38, 0.42, -0.50), 1.30),
        ((-0.12, 0.18, 0.85), (-0.25, -0.28, 0.30), 1.40),
        ((0.18, 0.14, 0.82), (-0.22, 0.32, -0.35), 1.35),
        ((0.0, -0.26, 0.58), (0.55, 0.0, 0.0), 1.25),
        ((0.02, 0.02, 0.96), (0.12, 0.08, 0.15), 1.42),
    ]
    for idx, ((dx, dy, dz), rot, sc) in enumerate(p1_leaves):
        plant_parts.extend(create_monstera_leaf(
            f'FloorPlant1_Leaf_{idx}',
            stem_base=(p1_x, p1_y, 0.38),
            leaf_center=(p1_x + dx, p1_y + dy, dz),
            rot_euler=rot,
            scale=sc,
            mat=monstera_mat,
        ))

    # 2. Lush Indoor Olive / Ficus Floor Planter in Front-Left Barista Corner (X = -5.32, Y = -3.12, Z = 0.0)
    p2_x, p2_y = -5.32, -3.12
    plant_parts.append(create_cylinder(
        'FloorPlant2_Pot',
        location=(p2_x, p2_y, 0.20),
        radius=0.19,
        depth=0.40,
        vertices=24,
        material=ceramic,
        bevel_width=0.012,
    ))
    plant_parts.append(create_cylinder(
        'FloorPlant2_Trunk',
        location=(p2_x, p2_y, 0.62),
        radius=0.032,
        depth=0.55,
        vertices=12,
        material=oak_dark,
        bevel_width=0.004,
    ))
    for c_i, (ox, oy, oz, orad) in enumerate([
        (-0.14, -0.10, 0.92, 0.18),
        (0.15, -0.08, 0.96, 0.19),
        (-0.08, 0.14, 1.02, 0.18),
        (0.12, 0.12, 1.06, 0.17),
        (0.0, 0.0, 1.16, 0.21),
    ]):
        plant_parts.append(create_sphere(
            f'FloorPlant2_Foliage_{c_i}',
            location=(p2_x + ox, p2_y + oy, oz),
            radius=1.0,
            scale=(orad * 1.15, orad * 1.10, orad * 0.75),
            segments=16,
            rings=12,
            material=olive_mat if (c_i % 2 == 0) else monstera_mat,
        ))

    # 3. Potted Monstera Planter on the Right Windowsill (X = +5.72, Y = +2.10, Z = 0.50)
    w_x, w_y, w_z = 5.72, 2.10, 0.50
    plant_parts.append(create_cylinder(
        'WinSillPlant_Pot',
        location=(w_x, w_y, w_z + 0.11),
        radius=0.11,
        depth=0.22,
        vertices=20,
        material=pot_terra,
        bevel_width=0.008,
    ))
    for wl_i in range(8):
        ang = wl_i * (2.0 * math.pi / 8.0)
        plant_parts.append(create_sphere(
            f'WinSillPlant_Leaf_{wl_i}',
            location=(w_x + 0.12 * math.cos(ang), w_y + 0.12 * math.sin(ang), w_z + 0.24 + (wl_i % 2) * 0.04),
            radius=1.0,
            scale=(0.085, 0.065, 0.032),
            rotation=(0.35 * math.sin(ang), 0.35 * math.cos(ang), ang),
            segments=12,
            rings=8,
            material=ivy_mat if (wl_i % 2 == 0) else monstera_mat,
        ))

    join_objects(plant_parts, 'Prop_Indoor_FloorPlants', pivot_location=(0.0, 0.0, 0.0))

    # 4. Wooden A-Frame Sidewalk Chalkboard Sign near the Front Entrance (X = -1.48, Y = -3.12, Z = 0.0)
    sx, sy = -1.48, -3.12
    sign_parts = [
        create_box(
            'EntranceSign_BoardF',
            location=(sx, sy - 0.10, 0.38),
            dimensions=(0.48, 0.03, 0.74),
            rotation=(0.24, 0.0, 0.18),
            material=oak_wood,
            bevel_width=0.006,
        ),
        create_box(
            'EntranceSign_BoardB',
            location=(sx - 0.03, sy + 0.10, 0.38),
            dimensions=(0.48, 0.03, 0.74),
            rotation=(-0.24, 0.0, 0.18),
            material=oak_wood,
            bevel_width=0.006,
        ),
        create_box(
            'EntranceSign_ChalkFace',
            location=(sx + 0.005, sy - 0.125, 0.40),
            dimensions=(0.38, 0.015, 0.56),
            rotation=(0.24, 0.0, 0.18),
            material=menu_mat,
            bevel_width=0.002,
        ),
    ]
    join_objects(sign_parts, 'Furniture_Entrance_Sign', pivot_location=(sx, sy, 0.0))


def build_exterior_patio_trees_and_planters(mats):
    """
    Builds the Option 4 Exterior Courtyard Trees & Flower Planters on the stepped cobblestone patio:
      1. Potted Mediterranean Olive Tree (`X = +6.38, Y = -3.22`)
      2. Vibrant Crimson-Red Japanese Maple Tree (`X = +6.82, Y = -1.55`)
      3. Tall Golden-Green Courtyard Tree (`X = +6.78, Y = +1.68`)
      4. Two Tiered Wooden Flower Planter Boxes (`X = +7.18, Y = -2.50` and `X = +7.18, Y = +0.18`)
    """
    oak_wood = mats['honey_oak_wood']
    oak_dark = mats['honey_oak_dark']
    pot_terra = mats['terracotta_pot']
    stone_dark = mats['stone_paver_dark']
    maple_red = mats['foliage_maple_red']
    olive_green = mats['foliage_olive']
    gold_green = mats['foliage_gold_green']
    monstera_green = mats['foliage_monstera']
    pink_fl = mats['flower_pink']
    yellow_fl = mats['flower_yellow']
    white_fl = mats['flower_white']

    tree_parts = []

    def add_sculpted_tree(prefix, base_xy, pot_r, pot_h, pot_mat, trunk_h, branch_offsets, leaf_mat, leaf_r_scale=1.0):
        tx, ty = base_xy
        tree_parts.append(create_cylinder(
            f'{prefix}_Pot',
            location=(tx, ty, pot_h * 0.5),
            radius=pot_r,
            depth=pot_h,
            vertices=28,
            material=pot_mat,
            bevel_width=0.015,
        ))
        tree_parts.append(create_torus(
            f'{prefix}_PotRim',
            location=(tx, ty, pot_h - 0.02),
            major_radius=pot_r,
            minor_radius=0.028,
            material=pot_mat,
        ))
        tree_parts.append(create_cylinder(
            f'{prefix}_Trunk',
            location=(tx, ty, pot_h + trunk_h * 0.48),
            radius=0.058,
            depth=trunk_h,
            vertices=14,
            rotation=(0.04, -0.05, 0.0),
            material=oak_dark,
            bevel_width=0.008,
        ))
        for b_i, (bx_off, by_off, bz_off, b_rad) in enumerate(branch_offsets):
            p_start = Vector((tx, ty, pot_h + trunk_h * 0.62))
            p_end = Vector((tx + bx_off, ty + by_off, pot_h + trunk_h + bz_off))
            b_vec = p_end - p_start
            b_mid = (p_start + p_end) * 0.5
            b_rot = b_vec.normalized().to_track_quat('Z', 'Y').to_euler()
            tree_parts.append(create_cylinder(
                f'{prefix}_Branch_{b_i}',
                location=(b_mid.x, b_mid.y, b_mid.z),
                radius=0.028,
                depth=b_vec.length,
                vertices=10,
                rotation=(b_rot.x, b_rot.y, b_rot.z),
                material=oak_dark,
                bevel_width=0.004,
            ))
            r_main = b_rad * leaf_r_scale
            tree_parts.append(create_sphere(
                f'{prefix}_CanopyMain_{b_i}',
                location=(p_end.x, p_end.y, p_end.z),
                radius=1.0,
                scale=(r_main * 1.18, r_main * 1.12, r_main * 0.68),
                segments=18,
                rings=12,
                material=leaf_mat,
            ))
            for s_i in range(4):
                ang = s_i * (math.pi / 2.0) + b_i * 0.7
                sx = p_end.x + r_main * 0.62 * math.cos(ang)
                sy = p_end.y + r_main * 0.62 * math.sin(ang)
                sz = p_end.z + (0.04 if (s_i % 2 == 0) else -0.03)
                tree_parts.append(create_sphere(
                    f'{prefix}_CanopySub_{b_i}_{s_i}',
                    location=(sx, sy, sz),
                    radius=1.0,
                    scale=(r_main * 0.72, r_main * 0.68, r_main * 0.48),
                    rotation=(0.15 * math.sin(ang), 0.15 * math.cos(ang), ang),
                    segments=14,
                    rings=10,
                    material=leaf_mat,
                ))

    add_sculpted_tree(
        'Patio_OliveTree',
        base_xy=(6.42, -3.32),
        pot_r=0.26,
        pot_h=0.40,
        pot_mat=pot_terra,
        trunk_h=0.92,
        branch_offsets=[
            (-0.20, -0.16, 0.14, 0.24),
            (0.22, -0.10, 0.18, 0.25),
            (-0.12, 0.18, 0.22, 0.24),
            (0.16, 0.16, 0.25, 0.23),
            (0.02, 0.00, 0.34, 0.27),
        ],
        leaf_mat=olive_green,
        leaf_r_scale=0.92,
    )

    add_sculpted_tree(
        'Patio_JapaneseMaple',
        base_xy=(6.88, -1.18),
        pot_r=0.28,
        pot_h=0.40,
        pot_mat=stone_dark,
        trunk_h=0.88,
        branch_offsets=[
            (-0.28, -0.22, 0.06, 0.25),
            (0.24, -0.18, 0.12, 0.24),
            (-0.24, 0.20, 0.16, 0.25),
            (0.22, 0.22, 0.20, 0.24),
            (-0.10, -0.04, 0.28, 0.27),
            (0.12, 0.06, 0.34, 0.25),
        ],
        leaf_mat=maple_red,
        leaf_r_scale=0.88,
    )

    add_sculpted_tree(
        'Patio_GoldGreenTree',
        base_xy=(6.92, 1.92),
        pot_r=0.28,
        pot_h=0.42,
        pot_mat=pot_terra,
        trunk_h=1.28,
        branch_offsets=[
            (-0.28, -0.22, 0.10, 0.28),
            (0.26, -0.18, 0.18, 0.26),
            (-0.26, 0.24, 0.24, 0.28),
            (0.22, 0.22, 0.30, 0.25),
            (-0.08, 0.02, 0.42, 0.30),
        ],
        leaf_mat=gold_green,
        leaf_r_scale=0.96,
    )

    trees_obj = join_objects(tree_parts, 'Prop_Exterior_PatioTrees', pivot_location=(6.70, -1.0, 0.0))
    if hasattr(trees_obj, 'cycles_visibility'):
        trees_obj.cycles_visibility.shadow = True

    planter_parts = []
    flower_mats = [pink_fl, yellow_fl, white_fl]
    for p_idx, py_box in enumerate([-2.42, 0.32]):
        px_box = 7.16
        planter_parts.append(create_box(
            f'FlowerBox_{p_idx}_Trough',
            location=(px_box, py_box, 0.20),
            dimensions=(0.42, 1.06, 0.36),
            material=oak_wood,
            bevel_width=0.010,
        ))
        planter_parts.append(create_box(
            f'FlowerBox_{p_idx}_Rim',
            location=(px_box, py_box, 0.40),
            dimensions=(0.46, 1.10, 0.035),
            material=oak_dark,
            bevel_width=0.006,
        ))
        for f_i in range(16):
            fy = py_box - 0.44 + (f_i / 15.0) * 0.88
            fx = px_box + ((f_i % 3) - 1) * 0.10
            fz = 0.44 + (f_i % 2) * 0.035
            planter_parts.append(create_sphere(
                f'FlowerBox_{p_idx}_Foliage_{f_i}',
                location=(fx, fy, fz - 0.02),
                radius=1.0,
                scale=(0.075, 0.075, 0.048),
                segments=10,
                rings=8,
                material=monstera_green if (f_i % 2 == 0) else olive_green,
            ))
            planter_parts.append(create_sphere(
                f'FlowerBox_{p_idx}_Blossom_{f_i}',
                location=(fx, fy, fz + 0.025),
                radius=0.034,
                segments=10,
                rings=8,
                material=flower_mats[(f_i + p_idx) % len(flower_mats)],
            ))

    join_objects(planter_parts, 'Prop_Exterior_FlowerPlanters', pivot_location=(7.16, -1.0, 0.0))


def build_lounge_and_decor(mats):
    oak_wood = mats['honey_oak_wood']
    oak_dark = mats['honey_oak_dark']
    sisal = mats['sisal_rope']
    cream_plush = mats['boucle_cream']
    sage_boucle = mats['boucle_sage']
    terra_boucle = mats['boucle_terracotta']
    rug_jute = mats['rug_jute']
    trim = mats['cream_trim']
    ceramic = mats['ceramic_white']
    copper = mats['copper']

    # ==========================================================================
    # 1. LEFT CAT TREE (X = -1.15, Y = +3.08)
    # ==========================================================================
    lx, ly = -1.15, 3.08
    lt_parts = [
        create_box('LTree_Base', (lx, ly, 0.03), (0.86, 0.64, 0.06), material=oak_wood, bevel_width=0.012),
        create_cylinder('LTree_Post_Low', (lx - 0.22, ly, 0.535), radius=0.088, depth=0.95, material=sisal, bevel_width=0.005, uv_scale=(0.45, 0.45)),
        create_cylinder('LTree_Post_Tall', (lx + 0.06, ly, 1.05), radius=0.092, depth=1.98, material=sisal, bevel_width=0.005, uv_scale=(0.45, 0.45)),
        create_box('LTree_Plat_Low', (lx - 0.06, ly, 1.05), (0.76, 0.52, 0.07), material=oak_wood, bevel_width=0.014),
        create_box('LTree_Plat_High', (lx, ly, 2.07), (0.78, 0.68, 0.06), material=oak_wood, bevel_width=0.015),
        create_box('LTree_Pad_High', (lx, ly, 2.125), (0.74, 0.64, 0.045), material=cream_plush, bevel_width=0.018),
        create_cylinder('LTree_ToyCord', (lx + 0.28, ly - 0.05, 1.88), radius=0.005, depth=0.34, material=cream_plush, bevel_width=0.0),
        create_sphere('LTree_ToyBall', (lx + 0.28, ly - 0.05, 1.70), radius=0.042, material=cream_plush),
    ]
    join_objects(lt_parts, 'Furniture_CatTree_Left', pivot_location=(lx, ly, 0.0))

    # ==========================================================================
    # 2. RIGHT CAT TREE (X = +2.70, Y = +3.08)
    # ==========================================================================
    rx, ry = 2.70, 3.08
    rt_parts = [
        create_box('RTree_Base', (rx + 0.08, ry, 0.03), (0.98, 0.64, 0.06), material=oak_wood, bevel_width=0.012),
        create_cylinder('RTree_Post_Left', (rx - 0.20, ry, 0.825), radius=0.088, depth=1.53, material=sisal, bevel_width=0.005, uv_scale=(0.45, 0.45)),
        create_cylinder('RTree_Post_Mid', (rx + 0.14, ry, 0.825), radius=0.088, depth=1.53, material=sisal, bevel_width=0.005, uv_scale=(0.45, 0.45)),
        create_cylinder('RTree_Post_Right', (rx + 0.38, ry, 0.435), radius=0.085, depth=0.75, material=sisal, bevel_width=0.005, uv_scale=(0.45, 0.45)),
        create_box('RTree_Plat_Low', (rx + 0.25, ry, 0.85), (0.64, 0.52, 0.07), material=oak_wood, bevel_width=0.014),
        create_box('RTree_Plat_High', (rx, ry, 1.62), (0.86, 0.68, 0.06), material=oak_wood, bevel_width=0.015),
        create_box('RTree_Pad_High', (rx, ry, 1.675), (0.82, 0.64, 0.045), material=cream_plush, bevel_width=0.018),
        create_cylinder('RTree_ToyCord', (rx - 0.32, ry - 0.05, 1.44), radius=0.005, depth=0.32, material=cream_plush, bevel_width=0.0),
        create_sphere('RTree_ToyBall', (rx - 0.32, ry - 0.05, 1.27), radius=0.042, material=cream_plush),
    ]
    join_objects(rt_parts, 'Furniture_CatTree_Right', pivot_location=(rx, ry, 0.0))

    # ==========================================================================
    # 3. HONEYCOMB HEXAGONAL CAT WALL, CREDENZA BASE, BRIDGES & SPACE CAPSULES
    # ==========================================================================
    build_honeycomb_and_bridges(mats)
    build_backright_arched_bookcase(mats)
    build_indoor_floor_plants_and_signs(mats)

    # ==========================================================================
    # 4. UPPER LADDER BOOKSHELF ANCHORED TO CEILING BEAM & HONEYCOMB WALL (X = -0.32, Y = +3.35, Z = 2.56)
    # ==========================================================================
    bx, by, bz = -0.32, 3.34, 2.56
    shelf_parts = [
        create_box('Bookshelf_Plank', (bx, by, bz), (0.96, 0.25, 0.05), material=oak_wood, bevel_width=0.008),
        create_box('Bookshelf_TopPlank', (bx, by, bz + 0.42), (0.96, 0.24, 0.045), material=oak_wood, bevel_width=0.008),
        create_box('Bookshelf_BackPlate', (bx, 3.478, bz + 0.18), (0.96, 0.022, 0.56), material=oak_dark, bevel_width=0.004),
        # Vertical ladder stiles anchoring the bookshelf up to the ceiling beam (Z in [2.14, 3.55])
        create_box('Bookshelf_StileL', (bx - 0.51, by + 0.01, 2.845), (0.05, 0.27, 1.41), material=oak_dark, bevel_width=0.006),
        create_box('Bookshelf_StileR', (bx + 0.51, by + 0.01, 2.845), (0.05, 0.27, 1.41), material=oak_dark, bevel_width=0.006),
    ]
    book_mats = [
        mats['book_cream'],
        mats['book_terracotta'],
        mats['book_sage'],
        mats['book_taupe'],
        mats['book_cream'],
        mats['book_ochre'],
        mats['book_terracotta'],
    ]
    cur_x = bx - 0.42
    for i, bmat in enumerate(book_mats):
        bw = 0.040 + (i % 3) * 0.008
        bh = 0.24 + ((i * 2) % 3) * 0.03
        bd = 0.19 + (i % 2) * 0.02
        tilt = -0.08 if i == len(book_mats) - 1 else 0.0
        shelf_parts.append(create_box(
            f'Book_Vert_{i}',
            location=(cur_x + bw * 0.5, by, bz + 0.028 + bh * 0.5),
            dimensions=(bw, bd, bh),
            rotation=(0.0, tilt, 0.0),
            material=bmat,
            bevel_width=0.004,
        ))
        cur_x += bw + 0.006

    stack_mats = [mats['book_terracotta'], mats['book_cream'], mats['book_sage']]
    cur_z = bz + 0.028
    for i, smat in enumerate(stack_mats):
        bh = 0.040
        bw = 0.26 - i * 0.015
        bd = 0.19 - i * 0.01
        shelf_parts.append(create_box(
            f'Book_Stack_{i}',
            location=(bx + 0.24, by, cur_z + bh * 0.5),
            dimensions=(bw, bd, bh),
            material=smat,
            bevel_width=0.004,
        ))
        cur_z += bh

    join_objects(shelf_parts, 'Prop_FloatingBookshelf', pivot_location=(bx, by, bz))

    # ==========================================================================
    # 5. 3 FRAMED CAT ART PRINTS ON BACK WALL (Framing the Honeycomb Wall)
    # ==========================================================================
    build_framed_art(
        'Prop_WallArt_1_GreyCat',
        location=(-0.44, 3.49, 1.54),
        width_x=0.44,
        height_z=0.50,
        art_mat=mats['wall_art_1'],
        frame_mat=oak_wood,
        trim_mat=trim,
    )
    build_framed_art(
        'Prop_WallArt_2_GingerCat',
        location=(0.54, 3.49, 2.62),
        width_x=0.48,
        height_z=0.58,
        art_mat=mats['wall_art_2'],
        frame_mat=oak_wood,
        trim_mat=trim,
    )
    build_framed_art(
        'Prop_WallArt_3_Silhouette',
        location=(1.32, 3.49, 2.62),
        width_x=0.46,
        height_z=0.54,
        art_mat=mats['wall_art_3'],
        frame_mat=oak_wood,
        trim_mat=trim,
    )

    # ==========================================================================
    # 6. WARM FESTOON FAIRY LIGHTS, HANGING PLANTS, RATTAN PENDANTS & SKYWALK
    # ==========================================================================
    build_fairy_lights(mats)
    build_hanging_plants(mats)
    build_rattan_pendant_lamps(mats)
    build_suspended_cat_skywalk(mats)
    build_exterior_patio_trees_and_planters(mats)

    # ==========================================================================
    # 7. TOP-RIGHT FLOOR DONUT BED (X = +4.28, Y = +1.32, Z = 0.0 in front of Bookcase)
    # ==========================================================================
    dx, dy = 4.28, 1.32
    lower_terra = create_torus(
        'DonutBed_LowerTerracotta',
        location=(dx, dy, 0.11),
        major_radius=0.45,
        minor_radius=0.135,
        major_segments=64,
        minor_segments=32,
        scale=(1.06, 0.96, 0.95),
        material=terra_boucle,
        uv_scale=(0.38, 0.38),
    )
    upper_cream = create_torus(
        'DonutBed_UpperCreamBolster',
        location=(dx, dy, 0.225),
        major_radius=0.44,
        minor_radius=0.138,
        major_segments=72,
        minor_segments=36,
        scale=(1.06, 0.96, 1.04),
        material=cream_plush,
        uv_scale=(0.35, 0.35),
    )
    for v in upper_cream.data.vertices:
        co = v.co
        fluff = (
            math.sin(co.x * 58.0 + co.y * 23.0) * math.cos(co.y * 54.0 - co.z * 31.0)
            + 0.5 * math.sin(co.z * 92.0 + co.x * 67.0)
        ) * 0.0050
        v.co += v.normal * fluff
    upper_cream.data.calc_normals()

    center_cush = create_cylinder(
        'DonutBed_CenterCushion',
        location=(dx, dy, 0.145),
        radius=0.35,
        depth=0.25,
        vertices=40,
        scale=(1.06, 0.96, 1.0),
        material=cream_plush,
        bevel_width=0.035,
        uv_scale=(0.4, 0.4),
    )
    donut_parts = [lower_terra, upper_cream, center_cush]
    join_objects(donut_parts, 'Furniture_FloorDonutBed', pivot_location=(dx, dy, 0.0))

    # ==========================================================================
    # 8. THREE DINING / BISTRO SETS WITH JUTE RUGS, POUFS, MID-CENTURY CAFE CHAIRS & PROPS
    # ==========================================================================
    dining_configs = [
        {
            'idx': 1,
            'table_xy': (-0.35, -0.35),
            'rug_xy': (-0.45, -0.55),
            'rug_r': 1.08,
            'pouf_sage_xy': (-1.14, -0.38),
            'pouf_terra_xy': (0.44, -0.52),
            'chairs': [
                ('CafeChair_1A', (-0.32, 0.44, 0.0), 0.05, cream_plush),
                ('CafeChair_1B', (-0.38, -1.16, 0.0), 3.12, sage_boucle),
            ],
            'cups': [
                ('Table1Cup1', (-0.54, -0.28, 0.703), 'SteamEmitter_Table1Cup1'),
            ],
            'teapot_xy': (-0.16, -0.42, 0.703),
            'pastry_xy': (-0.34, -0.10, 0.703),
        },
        {
            'idx': 2,
            'table_xy': (2.55, -1.75),
            'rug_xy': (2.55, -1.80),
            'rug_r': 1.24,
            'pouf_sage_xy': (1.72, -1.85),
            'pouf_terra_xy': (3.38, -1.85),
            'chairs': [
                ('CafeChair_2A', (2.55, -0.94, 0.0), -0.05, cream_plush),
                ('CafeChair_2B', (2.52, -2.56, 0.0), 3.12, terra_boucle),
            ],
            'cups': [
                ('Table2Cup1', (2.28, -1.65, 0.703), 'SteamEmitter_Table2Cup1'),
                ('Table2Cup2', (2.82, -1.68, 0.703), 'SteamEmitter_Table2Cup2'),
            ],
            'teapot_xy': (2.55, -1.92, 0.703),
            'pastry_xy': (2.52, -1.52, 0.703),
        },
        {
            'idx': 3,
            'table_xy': (1.18, 1.32),
            'rug_xy': (1.24, 1.36),
            'rug_r': 0.92,
            'pouf_sage_xy': (0.46, 1.25),
            'pouf_terra_xy': (1.90, 1.28),
            'chairs': [
                ('CafeChair_3A', (1.18, 2.02, 0.0), 0.0, sage_boucle),
            ],
            'cups': [],
            'teapot_xy': (1.06, 1.28, 0.703),
            'pastry_xy': (1.32, 1.36, 0.703),
        },
    ]

    for cfg in dining_configs:
        idx = cfg['idx']
        tx, ty = cfg['table_xy']
        rx_rug, ry_rug = cfg['rug_xy']

        rug = create_cylinder(
            f'Prop_RugJute_{idx}',
            location=(rx_rug, ry_rug, 0.008),
            radius=cfg['rug_r'],
            depth=0.015,
            vertices=64,
            material=rug_jute,
            bevel_width=0.005,
            uv_scale=None,
        )
        project_planar_uv(rug, plane='XY', flip_u=False, flip_v=False, margin=0.02)

        t_parts = [
            create_cylinder(f'Table_{idx}_Base', (tx, ty, 0.036), radius=0.33, depth=0.04, vertices=40, material=oak_wood, bevel_width=0.010),
            create_cylinder(f'Table_{idx}_Column', (tx, ty, 0.355), radius=0.075, depth=0.60, vertices=32, material=oak_wood, bevel_width=0.004),
            create_cylinder(f'Table_{idx}_Top', (tx, ty, 0.68), radius=0.56, depth=0.045, vertices=48, material=oak_wood, bevel_width=0.015),
        ]
        # Table centerpiece props: ceramic teapot + pastry plate
        tpx, tpy, tpz = cfg['teapot_xy']
        t_parts.append(create_sphere(
            f'Table_{idx}_TeapotBody',
            location=(tpx, tpy, tpz + 0.065),
            radius=1.0,
            scale=(0.075, 0.075, 0.062),
            segments=20,
            rings=14,
            material=ceramic if idx != 2 else copper,
        ))
        t_parts.append(create_cylinder(
            f'Table_{idx}_TeapotLid',
            location=(tpx, tpy, tpz + 0.125),
            radius=0.038,
            depth=0.016,
            vertices=16,
            material=oak_dark,
            bevel_width=0.004,
        ))
        px_p, py_p, pz_p = cfg['pastry_xy']
        t_parts.append(create_cylinder(
            f'Table_{idx}_PastryPlate',
            location=(px_p, py_p, pz_p + 0.008),
            radius=0.095,
            depth=0.014,
            vertices=24,
            material=ceramic,
            bevel_width=0.004,
        ))
        join_objects(t_parts, f'Furniture_PedestalTable_{idx}', pivot_location=(tx, ty, 0.0))

        if idx in (1, 3):
            create_croissant(f'Prop_TableCroissant_{idx}', (px_p, py_p, pz_p + 0.016), 0.3, mats, scale=1.15)
        else:
            create_berry_tart(f'Prop_TableTart_{idx}', (px_p, py_p, pz_p + 0.016), mats, scale=1.20)

        sx, sy = cfg['pouf_sage_xy']
        sage_pouf_parts = [
            create_cylinder(f'Pouf_Sage_{idx}_Body', (sx, sy, 0.24), radius=0.32, depth=0.44, vertices=36, material=sage_boucle, bevel_width=0.075, uv_scale=(0.5, 0.5)),
            create_torus(f'Pouf_Sage_{idx}_Seam', (sx, sy, 0.39), major_radius=0.305, minor_radius=0.012, material=sage_boucle, uv_scale=(0.5, 0.5)),
        ]
        join_objects(sage_pouf_parts, f'Furniture_Pouf_Sage_{idx}', pivot_location=(sx, sy, 0.0))

        px_t, py_t = cfg['pouf_terra_xy']
        terra_pouf_parts = [
            create_cylinder(f'Pouf_Terra_{idx}_Body', (px_t, py_t, 0.24), radius=0.32, depth=0.44, vertices=36, material=terra_boucle, bevel_width=0.075, uv_scale=(0.5, 0.5)),
            create_torus(f'Pouf_Terra_{idx}_Seam', (px_t, py_t, 0.39), major_radius=0.305, minor_radius=0.012, material=terra_boucle, uv_scale=(0.5, 0.5)),
        ]
        join_objects(terra_pouf_parts, f'Furniture_Pouf_Terracotta_{idx}', pivot_location=(px_t, py_t, 0.0))

        for ch_name, ch_loc, ch_yaw, ch_mat in cfg['chairs']:
            create_midcentury_cafe_chair(f'Furniture_{ch_name}', ch_loc, ch_yaw, mats, cushion_mat=ch_mat)

        for cup_name, cup_loc, emitter_name in cfg['cups']:
            create_coffee_cup(f'Prop_{cup_name}', cup_loc, mats, with_saucer=True, scale=1.30)
            bpy.ops.object.empty_add(type='PLAIN_AXES', location=(cup_loc[0], cup_loc[1], cup_loc[2] + 0.14))
            em = bpy.context.active_object
            em.name = emitter_name

    # Extra coffee cup on Table 3
    create_coffee_cup('Prop_Table3Cup1', (1.22, 1.12, 0.703), mats, with_saucer=True, scale=1.25)

    # Woven Sisal & Oak Cat Scratching Barrel Lounge + Toy Basket in the center-right floor pocket (X = 2.95, Y = 0.28, Z = 0.0)
    cb_x, cb_y = 2.95, 0.28
    barrel_parts = [
        create_cylinder('CatBarrel_Mat', (cb_x, cb_y, 0.008), radius=0.62, depth=0.015, vertices=48, material=rug_jute, bevel_width=0.005),
        create_cylinder('CatBarrel_BaseRim', (cb_x - 0.12, cb_y + 0.05, 0.040), radius=0.30, depth=0.048, vertices=36, material=oak_wood, bevel_width=0.008),
        create_cylinder('CatBarrel_Body', (cb_x - 0.12, cb_y + 0.05, 0.295), radius=0.28, depth=0.46, vertices=36, material=sisal, bevel_width=0.010, uv_scale=(0.6, 0.6)),
        create_cylinder('CatBarrel_TopRim', (cb_x - 0.12, cb_y + 0.05, 0.55), radius=0.30, depth=0.045, vertices=36, material=oak_wood, bevel_width=0.010),
        create_cylinder('CatBarrel_TopCushion', (cb_x - 0.12, cb_y + 0.05, 0.596), radius=0.26, depth=0.045, vertices=32, material=cream_plush, bevel_width=0.016),
        # Woven rattan cat toy basket beside the scratching barrel (outside BaseRim radius and resting on CatBarrel_Mat)
        create_cylinder('CatToyBasket_Body', (cb_x + 0.35, cb_y - 0.16, 0.130), radius=0.15, depth=0.22, vertices=24, material=mats['rattan_weave'], bevel_width=0.012),
        create_sphere('CatToy_YarnBall1', (cb_x + 0.31, cb_y - 0.14, 0.238), radius=0.055, material=terra_boucle),
        create_sphere('CatToy_YarnBall2', (cb_x + 0.39, cb_y - 0.18, 0.228), radius=0.050, material=sage_boucle),
        create_sphere('CatToy_YarnBall3', (cb_x + 0.35, cb_y - 0.09, 0.248), radius=0.048, material=cream_plush),
    ]
    join_objects(barrel_parts, 'Furniture_CatBarrel_Lounge', pivot_location=(cb_x, cb_y, 0.0))

    # ==========================================================================
    # 9. RIGHT WINDOW SAGE-GREEN BOUCLE DAYBED SOFA & ROUND SIDE TABLE (X = +4.86, Y = -0.78)
    # ==========================================================================
    sx, sy = 4.86, -0.78
    sofa_w, sofa_l = 1.12, 2.66
    sofa_parts = [
        create_box('Sofa_WoodFrame', (sx, sy, 0.165), (sofa_w, sofa_l, 0.11), material=oak_wood, bevel_width=0.012),
        create_box('Sofa_Mattress', (sx, sy, 0.355), (sofa_w - 0.02, sofa_l - 0.02, 0.26), material=sage_boucle, bevel_width=0.055, bevel_segments=3, uv_scale=(0.7, 0.7)),
        create_cylinder(
            'Sofa_Bolster_Top',
            location=(sx, sy + sofa_l * 0.41, 0.595),
            radius=0.165,
            depth=sofa_w - 0.08,
            vertices=32,
            rotation=(0.0, 1.5708, 0.0),
            material=sage_boucle,
            bevel_width=0.04,
            uv_scale=(0.6, 0.6),
        ),
        create_cylinder(
            'Sofa_Bolster_Bottom',
            location=(sx, sy - sofa_l * 0.41, 0.595),
            radius=0.165,
            depth=sofa_w - 0.08,
            vertices=32,
            rotation=(0.0, 1.5708, 0.0),
            material=sage_boucle,
            bevel_width=0.04,
            uv_scale=(0.6, 0.6),
        ),
        # Decorative cream & terracotta throw pillows against the window side of the daybed
        create_box(
            'Sofa_ThrowPillow_1',
            location=(sx + 0.34, sy + 0.68, 0.585),
            dimensions=(0.14, 0.42, 0.34),
            rotation=(0.0, -0.25, 0.15),
            material=cream_plush,
            bevel_width=0.035,
        ),
        create_box(
            'Sofa_ThrowPillow_2',
            location=(sx + 0.34, sy - 0.68, 0.585),
            dimensions=(0.14, 0.42, 0.34),
            rotation=(0.0, -0.25, -0.15),
            material=terra_boucle,
            bevel_width=0.035,
        ),
    ]
    for lx_off in (-0.46, 0.46):
        for ly_off in (-1.18, 0.0, 1.18):
            sofa_parts.append(create_cylinder(
                f'Sofa_Leg_{lx_off}_{ly_off}',
                location=(sx + lx_off, sy + ly_off, 0.055),
                radius=0.032,
                depth=0.11,
                vertices=16,
                material=oak_wood,
                bevel_width=0.004,
            ))

    join_objects(sofa_parts, 'Furniture_DaybedSofa', pivot_location=(sx, sy, 0.0))

    # Round Honey-Oak Side Table at the front end of the Daybed Sofa (X = +4.86, Y = -2.48, Z = 0.0)
    st_x, st_y = 4.86, -2.48
    side_table_parts = [
        create_cylinder('SofaSideTable_Base', (st_x, st_y, 0.02), radius=0.22, depth=0.035, vertices=32, material=oak_wood, bevel_width=0.008),
        create_cylinder('SofaSideTable_Col', (st_x, st_y, 0.28), radius=0.048, depth=0.48, vertices=24, material=oak_wood, bevel_width=0.004),
        create_cylinder('SofaSideTable_Top', (st_x, st_y, 0.54), radius=0.32, depth=0.036, vertices=36, material=oak_wood, bevel_width=0.012),
        create_box('SofaSideTable_Book', (st_x - 0.10, st_y - 0.08, 0.578), (0.15, 0.19, 0.034), rotation=(0.0, 0.0, 0.25), material=mats['book_terracotta'], bevel_width=0.004),
    ]
    join_objects(side_table_parts, 'Furniture_SofaSideTable', pivot_location=(st_x, st_y, 0.0))
    create_coffee_cup('Prop_SofaSideCup', (st_x + 0.12, st_y + 0.10, 0.560), mats, with_saucer=True, scale=1.20)

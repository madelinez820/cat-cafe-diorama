import math
import bpy
from materials import (
    create_box,
    create_cylinder,
    join_objects,
    project_planar_uv,
    box_map_uv,
)


def build_architecture(mats):
    plaster = mats['cream_plaster']
    trim = mats['cream_trim']
    oak_planks = mats['honey_oak_planks']
    oak_wood = mats['honey_oak_wood']
    oak_dark = mats['honey_oak_dark']
    glass = mats['glass_clear']
    brass = mats['brass']
    dark_metal = mats['dark_metal']
    welcome_mat_mat = mats['welcome_mat']
    sage_canvas = mats['boucle_sage']
    stone_light = mats['stone_paver_light']
    stone_warm = mats['stone_paver_warm']
    stone_dark = mats['stone_paver_dark']

    # ==========================================================================
    # 1. FLOOR & OUTER BASE SLAB
    # ==========================================================================
    create_box(
        'Arch_BaseSlab',
        location=(0.0, 0.0, -0.080),
        dimensions=(12.04, 7.64, 0.140),
        material=plaster,
        bevel_width=0.012,
        uv_scale=(3.0, 3.0),
    )

    floor_obj = create_box(
        'Arch_Floor_OakPlanks',
        location=(0.0, 0.0, -0.005),
        dimensions=(11.42, 7.02, 0.010),
        material=oak_planks,
        bevel_width=0.002,
        uv_scale=(2.6, 2.6),
    )
    box_map_uv(floor_obj, scale_u=2.4, scale_v=2.4, rotate_90=False)

    # ==========================================================================
    # 2. CREAM VENETIAN PLASTER WALLS (Non-overlapping corner joints resting on BaseSlab Z=-0.01)
    # ==========================================================================
    create_box(
        'Arch_Wall_Back',
        location=(0.0, 3.66, 1.795),
        dimensions=(12.00, 0.28, 3.61),
        material=plaster,
        bevel_width=0.015,
        uv_scale=(3.2, 3.2),
    )

    create_box(
        'Arch_Wall_Left',
        location=(-5.86, 0.0, 1.795),
        dimensions=(0.28, 7.04, 3.61),
        material=plaster,
        bevel_width=0.015,
        uv_scale=(3.2, 3.2),
    )

    # Right Wall with 3-bay window cutout (Y in [-2.80, +2.60], Z in [0.45, 3.15])
    create_box(
        'Arch_Wall_Right_Bottom',
        location=(5.86, 0.0, 0.220),
        dimensions=(0.28, 7.04, 0.46),
        material=plaster,
        bevel_width=0.012,
        uv_scale=(3.2, 3.2),
    )
    create_box(
        'Arch_Wall_Right_Top',
        location=(5.86, 0.0, 3.375),
        dimensions=(0.28, 7.04, 0.45),
        material=plaster,
        bevel_width=0.012,
        uv_scale=(3.2, 3.2),
    )
    create_box(
        'Arch_Wall_Right_BackPier',
        location=(5.86, 3.06, 1.80),
        dimensions=(0.28, 0.92, 2.70),
        material=plaster,
        bevel_width=0.012,
        uv_scale=(3.2, 3.2),
    )
    create_box(
        'Arch_Wall_Right_FrontPier',
        location=(5.86, -3.16, 1.80),
        dimensions=(0.28, 0.72, 2.70),
        material=plaster,
        bevel_width=0.012,
        uv_scale=(3.2, 3.2),
    )

    # Crown molding / architectural cornice cap along top of walls (Z in [3.60, 3.67], non-overlapping miters)
    cornice_parts = [
        create_box('Arch_Cornice_Back', (0.0, 3.66, 3.635), (12.06, 0.34, 0.07), material=trim, bevel_width=0.008),
        create_box('Arch_Cornice_Left', (-5.86, -0.16, 3.635), (0.34, 7.30, 0.07), material=trim, bevel_width=0.008),
        create_box('Arch_Cornice_Right', (5.86, -0.16, 3.635), (0.36, 7.30, 0.07), material=trim, bevel_width=0.008),
    ]
    join_objects(cornice_parts, 'Arch_Wall_Cornices')

    # Front Cutaway Curb Walls (Y in [-3.80, -3.52], resting on BaseSlab Z=-0.01)
    create_box(
        'Arch_Curb_FrontLeft',
        location=(-1.59, -3.66, 0.205),
        dimensions=(1.08, 0.28, 0.43),
        material=plaster,
        bevel_width=0.012,
        uv_scale=(2.5, 2.5),
    )
    create_box(
        'Arch_Curb_FrontRight',
        location=(3.525, -3.66, 0.205),
        dimensions=(4.95, 0.28, 0.43),
        material=plaster,
        bevel_width=0.012,
        uv_scale=(2.5, 2.5),
    )
    create_box(
        'Arch_Curb_BaristaEdge',
        location=(-4.135, -3.66, 0.010),
        dimensions=(3.73, 0.28, 0.04),
        material=plaster,
        bevel_width=0.008,
        uv_scale=(2.5, 2.5),
    )
    create_box(
        'Arch_Entrance_Threshold',
        location=(0.0, -3.65, 0.016),
        dimensions=(2.08, 0.26, 0.028),
        material=oak_wood,
        bevel_width=0.006,
        uv_scale=(1.5, 1.5),
    )

    # ==========================================================================
    # 3. INTERIOR BASEBOARDS & WAINSCOTING TRIM (Trimmed around Barista Counter & Partition)
    # ==========================================================================
    create_box(
        'Arch_Baseboard_Left',
        location=(-5.702, -3.08, 0.072),
        dimensions=(0.024, 0.84, 0.13),
        material=trim,
        bevel_width=0.004,
    )
    create_box(
        'Arch_Baseboard_Back',
        location=(1.82, 3.502, 0.072),
        dimensions=(7.72, 0.024, 0.13),
        material=trim,
        bevel_width=0.004,
    )
    create_box(
        'Arch_Baseboard_Right',
        location=(5.702, -0.02, 0.072),
        dimensions=(0.024, 6.96, 0.13),
        material=trim,
        bevel_width=0.004,
    )

    # ==========================================================================
    # 4. ENTRANCE WELCOME MAT (welcome_mat.png)
    # ==========================================================================
    welcome_mat = create_box(
        'Prop_WelcomeMat',
        location=(0.0, -3.05, 0.014),
        dimensions=(1.68, 0.92, 0.022),
        material=welcome_mat_mat,
        bevel_width=0.006,
        uv_scale=None,
    )
    project_planar_uv(welcome_mat, plane='XY', flip_u=False, flip_v=False, margin=0.01)

    # ==========================================================================
    # 5. FULL-HEIGHT WOOD & GLASS PARTITION WALL WITH MULTI-PANE MUNTINS (X = -2.20)
    # ==========================================================================
    px = -2.20
    frame_parts = []
    glass_parts = []

    y_posts = [-3.50, -2.35, -0.95, 1.28, 3.48]
    for i, yp in enumerate(y_posts):
        post = create_box(
            f'Part_Post_{i}',
            location=(px, yp, 1.73),
            dimensions=(0.116, 0.09, 3.44),
            material=oak_wood,
            bevel_width=0.008,
            uv_scale=(1.2, 1.2),
            rotate_uv=True,
        )
        frame_parts.append(post)

    frame_parts.append(create_box(
        'Part_Beam_Top',
        location=(px, -0.01, 3.50),
        dimensions=(0.110, 7.06, 0.09),
        material=oak_wood,
        bevel_width=0.008,
        uv_scale=(1.5, 1.5),
    ))
    frame_parts.append(create_box(
        'Part_Rail_Transom',
        location=(px, -0.01, 2.52),
        dimensions=(0.100, 7.04, 0.08),
        material=oak_wood,
        bevel_width=0.008,
        uv_scale=(1.5, 1.5),
    ))

    non_door_bays = [(-3.50, -2.35), (-0.95, 1.28), (1.28, 3.48)]
    for idx, (y0, y1) in enumerate(non_door_bays):
        yc = 0.5 * (y0 + y1)
        yw = (y1 - y0) - 0.09
        frame_parts.append(create_box(
            f'Part_Sill_{idx}',
            location=(px, yc, 0.052),
            dimensions=(0.098, yw, 0.088),
            material=oak_wood,
            bevel_width=0.006,
        ))
        frame_parts.append(create_box(
            f'Part_WaistRail_{idx}',
            location=(px, yc, 1.00),
            dimensions=(0.098, yw, 0.08),
            material=oak_wood,
            bevel_width=0.006,
        ))
        frame_parts.append(create_box(
            f'Part_Wainscot_{idx}',
            location=(px, yc, 0.52),
            dimensions=(0.052, yw - 0.02, 0.84),
            material=oak_wood,
            bevel_width=0.006,
            uv_scale=(1.0, 1.0),
            rotate_uv=True,
        ))
        frame_parts.append(create_box(
            f'Part_WainscotInset_{idx}',
            location=(px, yc, 0.52),
            dimensions=(0.072, yw - 0.16, 0.68),
            material=oak_dark,
            bevel_width=0.005,
        ))
        # French window muntin grid bars inside main glass bay (stepped X thickness so crossing bars never Z-fight)
        frame_parts.append(create_box(
            f'Part_MuntinHoriz_{idx}',
            location=(px, yc, 1.76),
            dimensions=(0.048, yw - 0.02, 0.032),
            material=oak_wood,
            bevel_width=0.003,
        ))
        if yw > 1.5:
            frame_parts.append(create_box(
                f'Part_MuntinVert_{idx}',
                location=(px, yc, 1.76),
                dimensions=(0.038, 0.035, 1.42),
                material=oak_wood,
                bevel_width=0.003,
                rotate_uv=True,
            ))
        glass_parts.append(create_box(
            f'Part_GlassMain_{idx}',
            location=(px, yc, 1.76),
            dimensions=(0.014, yw - 0.04, 1.40),
            material=glass,
            bevel_width=0.0,
            uv_scale=(1.0, 1.0),
        ))

    all_bays = [(-3.50, -2.35), (-2.35, -0.95), (-0.95, 1.28), (1.28, 3.48)]
    for idx, (y0, y1) in enumerate(all_bays):
        yc = 0.5 * (y0 + y1)
        yw = (y1 - y0) - 0.09
        if yw > 1.5:
            frame_parts.append(create_box(
                f'Part_TransomMuntin_{idx}',
                location=(px, yc, 3.01),
                dimensions=(0.038, 0.035, 0.88),
                material=oak_wood,
                bevel_width=0.003,
            ))
        glass_parts.append(create_box(
            f'Part_GlassTransom_{idx}',
            location=(px, yc, 3.01),
            dimensions=(0.014, yw - 0.04, 0.86),
            material=glass,
            bevel_width=0.0,
            uv_scale=(1.0, 1.0),
        ))

    # Hinged Door inside Bay 1 (Y in [-2.35, -0.95], Z in [0.02, 2.48])
    door_yc = -1.65
    door_inner_yw = 1.06
    frame_parts.append(create_box(
        'Part_Door_StileL',
        location=(px, -2.24, 1.25),
        dimensions=(0.082, 0.11, 2.44),
        material=oak_wood,
        bevel_width=0.006,
        rotate_uv=True,
    ))
    frame_parts.append(create_box(
        'Part_Door_StileR',
        location=(px, -1.06, 1.25),
        dimensions=(0.082, 0.11, 2.44),
        material=oak_wood,
        bevel_width=0.006,
        rotate_uv=True,
    ))
    frame_parts.append(create_box(
        'Part_Door_RailTop',
        location=(px, door_yc, 2.41),
        dimensions=(0.074, door_inner_yw, 0.11),
        material=oak_wood,
        bevel_width=0.006,
    ))
    frame_parts.append(create_box(
        'Part_Door_KickPanel',
        location=(px, door_yc, 0.285),
        dimensions=(0.072, door_inner_yw, 0.49),
        material=oak_wood,
        bevel_width=0.006,
    ))
    # Door muntin bars
    frame_parts.append(create_box(
        'Part_Door_MuntinH',
        location=(px, door_yc, 1.44),
        dimensions=(0.045, door_inner_yw - 0.02, 0.032),
        material=oak_wood,
        bevel_width=0.003,
    ))
    glass_parts.append(create_box(
        'Part_Door_Glass',
        location=(px, door_yc, 1.44),
        dimensions=(0.014, door_inner_yw - 0.04, 1.78),
        material=glass,
        bevel_width=0.0,
    ))
    for side in (-1, 1):
        knob_stem = create_cylinder(
            f'Part_DoorKnobStem_{side}',
            location=(px + side * 0.055, -1.08, 1.02),
            radius=0.014,
            depth=0.05,
            rotation=(0.0, 1.5708, 0.0),
            material=brass,
            bevel_width=0.002,
        )
        knob_ball = create_cylinder(
            f'Part_DoorKnobBall_{side}',
            location=(px + side * 0.085, -1.08, 1.02),
            radius=0.032,
            depth=0.035,
            rotation=(0.0, 1.5708, 0.0),
            material=brass,
            bevel_width=0.008,
        )
        frame_parts.extend([knob_stem, knob_ball])

    join_objects(frame_parts, 'Arch_Partition_Frame')
    join_objects(glass_parts, 'Glass_Partition')

    # ==========================================================================
    # 6. RIGHT 3-BAY FRENCH WINDOW FRAME & GLASS (X = +5.84, Y in [-2.80, +2.60], Z in [0.45, 3.15])
    # ==========================================================================
    wx = 5.84
    win_frames = []
    win_glasses = []

    win_frames.append(create_box(
        'Win_Sill',
        location=(5.78, -0.10, 0.482),
        dimensions=(0.38, 5.38, 0.058),
        material=oak_wood,
        bevel_width=0.008,
    ))
    win_frames.append(create_box(
        'Win_Header',
        location=(wx, -0.10, 3.112),
        dimensions=(0.20, 5.38, 0.072),
        material=oak_wood,
        bevel_width=0.008,
    ))
    win_frames.append(create_box(
        'Win_TransomBar',
        location=(wx, -0.10, 2.26),
        dimensions=(0.15, 5.36, 0.075),
        material=oak_wood,
        bevel_width=0.006,
    ))
    # Secondary French muntin horizontal bars at Z = 1.35 and Z = 2.68 (stepped thickness 0.072 vs 0.056)
    for hz_idx, hz in enumerate([1.35, 2.68]):
        win_frames.append(create_box(
            f'Win_MuntinH_{hz_idx}',
            location=(wx, -0.10, hz),
            dimensions=(0.072, 5.34, 0.036),
            material=oak_wood,
            bevel_width=0.004,
        ))

    win_y_posts = [-2.76, -0.98, 0.80, 2.56]
    for i, wy in enumerate(win_y_posts):
        win_frames.append(create_box(
            f'Win_Mullion_{i}',
            location=(wx, wy, 1.795),
            dimensions=(0.16, 0.085, 2.56),
            material=oak_wood,
            bevel_width=0.006,
            rotate_uv=True,
        ))
    # Intermediate vertical French muntins inside each bay
    for i, wy in enumerate([-1.87, -0.09, 1.68]):
        win_frames.append(create_box(
            f'Win_SubMullion_{i}',
            location=(wx, wy, 1.795),
            dimensions=(0.056, 0.036, 2.54),
            material=oak_wood,
            bevel_width=0.004,
            rotate_uv=True,
        ))

    win_glasses.append(create_box(
        'Win_GlassSheet',
        location=(wx, -0.10, 1.795),
        dimensions=(0.016, 5.28, 2.50),
        material=glass,
        bevel_width=0.0,
    ))

    join_objects(win_frames, 'Arch_RightWindow_Frame')
    join_objects(win_glasses, 'Glass_RightWindow')

    # ==========================================================================
    # 7. OVERHEAD HONEY-OAK TIMBER PERGOLA ROOF (Wall-to-Wall Grounded Above Cornices Z=3.67)
    # ==========================================================================
    pergola_parts = []

    # 3 Full-Width Heavy Carrying Beams running from Left Wall to Right Wall (z_min = 3.675 above Cornices z_max = 3.67)
    for b_idx, by in enumerate([0.34, 2.02, 3.42]):
        pergola_parts.append(create_box(
            f'Pergola_MainBeam_{b_idx}',
            location=(0.0, by, 3.745),
            dimensions=(11.84, 0.16, 0.14),
            material=oak_dark,
            bevel_width=0.010,
            uv_scale=(2.6, 0.5),
        ))

    # Vertical Timber Support Posts / Corbels anchoring the front carrying beam (Y = +0.34)
    for p_idx, (px_sup, pz_sup, ph_sup) in enumerate([(-5.62, 3.38, 0.42), (-2.20, 3.61, 0.13), (5.62, 3.38, 0.42)]):
        pergola_parts.append(create_box(
            f'Pergola_SupportColumn_{p_idx}',
            location=(px_sup, 0.34, pz_sup),
            dimensions=(0.124, 0.14, ph_sup),
            material=oak_dark,
            bevel_width=0.008,
        ))

    # Left-wall & Right-wall side header beams extending forward (Y in [-3.50, +0.25])
    pergola_parts.append(create_box(
        'Pergola_LeftWingBeam',
        location=(-5.62, -1.62, 3.745),
        dimensions=(0.32, 3.74, 0.13),
        material=oak_dark,
        bevel_width=0.010,
    ))
    pergola_parts.append(create_box(
        'Pergola_RightWingBeam',
        location=(5.68, -1.62, 3.745),
        dimensions=(0.30, 3.74, 0.13),
        material=oak_dark,
        bevel_width=0.010,
    ))

    # 13 Heavy Primary Rafters running from cutaway front (Y = +0.25) to back wall (Y = +3.80) across X in [-5.75, +5.75]
    num_rafters = 13
    x_rafter_start = -5.75
    x_rafter_end = 5.75
    for r_i in range(num_rafters):
        rx = x_rafter_start + (x_rafter_end - x_rafter_start) * (r_i / (num_rafters - 1))
        pergola_parts.append(create_box(
            f'Pergola_Rafter_{r_i}',
            location=(rx, 2.02, 3.84),
            dimensions=(0.11, 3.56, 0.15),
            material=oak_wood,
            bevel_width=0.010,
            uv_scale=(0.5, 1.8),
            rotate_uv=True,
        ))
        # Decorative beveled front rafter tail cap at Y = +0.18
        pergola_parts.append(create_box(
            f'Pergola_RafterTail_{r_i}',
            location=(rx, 0.18, 3.84),
            dimensions=(0.095, 0.12, 0.11),
            material=oak_dark,
            bevel_width=0.010,
        ))

    # 7 Full-Width Horizontal Oak Purlin Slats crossing on top of the rafters (Z = 3.94)
    num_purlins = 7
    y_purlin_start = 0.45
    y_purlin_end = 3.65
    for p_i in range(num_purlins):
        py = y_purlin_start + (y_purlin_end - y_purlin_start) * (p_i / (num_purlins - 1))
        pergola_parts.append(create_box(
            f'Pergola_Purlin_{p_i}',
            location=(0.0, py, 3.94),
            dimensions=(11.86, 0.08, 0.048),
            material=oak_wood,
            bevel_width=0.006,
            uv_scale=(2.8, 0.4),
        ))

    pergola_obj = join_objects(pergola_parts, 'Arch_Pergola_Roof', pivot_location=(0.0, 2.02, 3.84))
    if hasattr(pergola_obj, 'cycles_visibility'):
        pergola_obj.cycles_visibility.shadow = True

    # ==========================================================================
    # 8. EXTERIOR STEPPED COBBLESTONE COURTYARD PATIO (Non-overlapping curbs & mortar slab)
    # ==========================================================================
    patio_parts = []
    # Mortar foundation sub-slab strictly inside the outer stone curbs and right of Arch_BaseSlab (X in [6.03, 7.54])
    patio_parts.append(create_box(
        'Patio_MortarSlab',
        location=(6.785, 0.0, -0.092),
        dimensions=(1.51, 7.34, 0.104),
        material=stone_dark,
        bevel_width=0.010,
        uv_scale=(2.5, 2.5),
    ))
    # Outer stone border curb along X = +7.61 and front/back edges (non-overlapping miters)
    patio_parts.append(create_box(
        'Patio_Curb_Right',
        location=(7.61, 0.0, -0.03),
        dimensions=(0.12, 7.60, 0.14),
        material=stone_warm,
        bevel_width=0.014,
    ))
    patio_parts.append(create_box(
        'Patio_Curb_Front',
        location=(6.785, -3.74, -0.03),
        dimensions=(1.51, 0.12, 0.14),
        material=stone_warm,
        bevel_width=0.014,
    ))
    patio_parts.append(create_box(
        'Patio_Curb_Back',
        location=(6.785, 3.74, -0.03),
        dimensions=(1.51, 0.12, 0.14),
        material=stone_warm,
        bevel_width=0.014,
    ))

    # 80+ Individual Beveled 3D Cobblestone Pavers in running-bond pattern
    stone_mats = [stone_light, stone_warm, stone_dark, stone_light, stone_warm]
    n_rows_y = 20
    n_cols_x = 4
    y_min_p, y_max_p = -3.60, 3.60
    x_min_p, x_max_p = 6.06, 7.50
    dy_step = (y_max_p - y_min_p) / n_rows_y
    dx_step = (x_max_p - x_min_p) / n_cols_x

    paver_idx = 0
    for r_y in range(n_rows_y):
        yc = y_min_p + (r_y + 0.5) * dy_step
        row_shift = 0.18 * dx_step if (r_y % 2 == 1) else -0.12 * dx_step
        for c_x in range(n_cols_x):
            xc = x_min_p + (c_x + 0.5) * dx_step + row_shift * (0.5 if c_x in (0, n_cols_x - 1) else 1.0)
            # Subtle organic variation per cobblestone paver
            hash_v = (r_y * 7 + c_x * 13) % 11
            z_off = -0.012 + (hash_v - 5) * 0.0012
            yaw_jitter = (hash_v - 5) * 0.008
            pw = dx_step * (0.86 + (hash_v % 3) * 0.025)
            pl = dy_step * (0.86 + ((hash_v + 1) % 3) * 0.025)
            smat = stone_mats[(r_y * 3 + c_x * 5) % len(stone_mats)]
            patio_parts.append(create_box(
                f'Patio_Paver_{paver_idx}',
                location=(xc, yc, z_off),
                dimensions=(pw, pl, 0.048),
                rotation=(0.0, 0.0, yaw_jitter),
                material=smat,
                bevel_width=0.010,
                bevel_segments=2,
                uv_scale=(0.8, 0.8),
            ))
            paver_idx += 1

    join_objects(patio_parts, 'Arch_Cobblestone_Patio', pivot_location=(6.80, 0.0, -0.04))

    # ==========================================================================
    # 9. GREEN-AND-CREAM STRIPED STOREFRONT AWNING (Bolted to Window Wood Mullions)
    # ==========================================================================
    awning_parts = []
    # Span cleanly across the first two window bays from Win_Mullion_0 (Y=-2.76) to Win_Mullion_2 (Y=+0.80)
    aw_y_min = -2.84
    aw_y_max = 0.88
    num_stripes = 14
    stripe_w = (aw_y_max - aw_y_min) / num_stripes
    aw_x0, aw_z0 = 5.94, 3.07
    aw_x1, aw_z1 = 7.04, 2.60
    aw_xc = 0.5 * (aw_x0 + aw_x1)
    aw_zc = 0.5 * (aw_z0 + aw_z1)
    aw_dx = aw_x1 - aw_x0
    aw_dz = aw_z1 - aw_z0
    aw_slope_len = math.sqrt(aw_dx * aw_dx + aw_dz * aw_dz)
    aw_pitch = -math.atan2(aw_dz, aw_dx)

    # Wall mounting ledger bar bolted directly onto the wooden Win_Header (X_outer = 5.94, Z = 3.112)
    awning_parts.append(create_box(
        'Awning_WallLedger',
        location=(5.955, 0.5 * (aw_y_min + aw_y_max), 3.09),
        dimensions=(0.05, aw_y_max - aw_y_min + 0.04, 0.068),
        material=oak_dark,
        bevel_width=0.006,
    ))
    # Front support roller bar
    awning_parts.append(create_cylinder(
        'Awning_FrontBar',
        location=(aw_x1 - 0.02, 0.5 * (aw_y_min + aw_y_max), aw_z1 - 0.02),
        radius=0.022,
        depth=aw_y_max - aw_y_min + 0.04,
        rotation=(1.5708, 0.0, 0.0),
        material=dark_metal,
        bevel_width=0.002,
    ))

    for s_i in range(num_stripes):
        sy = aw_y_min + (s_i + 0.5) * stripe_w
        s_mat = sage_canvas if (s_i % 2 == 0) else trim
        # Sloped canvas stripe (non-overlapping width stripe_w - 0.002)
        awning_parts.append(create_box(
            f'Awning_Stripe_{s_i}',
            location=(aw_xc, sy, aw_zc),
            dimensions=(aw_slope_len + 0.02, stripe_w - 0.002, 0.028),
            rotation=(0.0, aw_pitch, 0.0),
            material=s_mat,
            bevel_width=0.004,
        ))
        # Vertical scalloped front valance tab hanging at X = aw_x1 (stepped X thickness 0.030 vs 0.020)
        awning_parts.append(create_box(
            f'Awning_ValanceTab_{s_i}',
            location=(aw_x1, sy, aw_z1 - 0.075),
            dimensions=(0.030, stripe_w * 0.94, 0.13),
            material=s_mat,
            bevel_width=0.005,
        ))
        # Rounded scallop bottom edge cylinder
        awning_parts.append(create_cylinder(
            f'Awning_ScallopRound_{s_i}',
            location=(aw_x1, sy, aw_z1 - 0.145),
            radius=stripe_w * 0.45,
            depth=0.020,
            vertices=20,
            rotation=(0.0, 1.5708, 0.0),
            material=s_mat,
            bevel_width=0.004,
        ))

    # 3 Wrought-Iron Wall Brackets bolted directly onto the 3 vertical wooden window mullions:
    # Win_Mullion_0 (Y = -2.76), Win_Mullion_1 (Y = -0.98), Win_Mullion_2 (Y = +0.80), outer wood face X = 5.92
    for b_i, by in enumerate([-2.76, -0.98, 0.80]):
        # Vertical wall mount plate flush against the wooden mullion exterior face (X = 5.92, width 0.068 < mullion 0.085)
        awning_parts.append(create_box(
            f'Awning_BracketPlate_{b_i}',
            location=(5.930, by, 2.44),
            dimensions=(0.024, 0.068, 0.42),
            material=dark_metal,
            bevel_width=0.004,
        ))
        # Horizontal arm from wooden mullion plate (X = 5.93) out to front roller bar (X = 7.02) at Z = 2.58
        awning_parts.append(create_cylinder(
            f'Awning_BracketHoriz_{b_i}',
            location=(6.475, by, 2.58),
            radius=0.016,
            depth=1.09,
            rotation=(0.0, 1.5708, 0.0),
            material=dark_metal,
            bevel_width=0.002,
        ))
        # Diagonal strut from wooden mullion/transom intersection (X = 5.93, Z = 2.26) up to front arm (X = 7.00, Z = 2.58)
        awning_parts.append(create_cylinder(
            f'Awning_BracketDiag_{b_i}',
            location=(6.465, by, 2.42),
            radius=0.014,
            depth=1.116,
            rotation=(0.0, 1.5708 - 0.2906, 0.0),
            material=dark_metal,
            bevel_width=0.002,
        ))

    awning_obj = join_objects(awning_parts, 'Arch_Storefront_Awning', pivot_location=(6.50, -0.98, 2.75))
    if hasattr(awning_obj, 'cycles_visibility'):
        awning_obj.cycles_visibility.shadow = True


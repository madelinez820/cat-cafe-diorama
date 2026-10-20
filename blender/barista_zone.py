import math
import bpy
from materials import (
    create_box,
    create_cylinder,
    create_sphere,
    create_torus,
    join_objects,
    project_planar_uv,
    set_smooth,
)


def create_coffee_cup(name, location, mats, with_saucer=True, scale=1.0):
    x, y, z = location
    parts = []
    if with_saucer:
        saucer = create_cylinder(
            f"{name}_saucer",
            location=(x, y, z + 0.008 * scale),
            radius=0.075 * scale,
            depth=0.014 * scale,
            vertices=28,
            material=mats['ceramic_saucer'],
            bevel_width=0.004 * scale,
        )
        parts.append(saucer)

    cup_z = z + (0.048 if with_saucer else 0.038) * scale
    cup_body = create_cylinder(
        f"{name}_body",
        location=(x, y, cup_z),
        radius=0.046 * scale,
        depth=0.076 * scale,
        vertices=28,
        material=mats['ceramic_white'],
        bevel_width=0.005 * scale,
    )
    parts.append(cup_body)

    handle = create_torus(
        f"{name}_handle",
        location=(x + 0.048 * scale, y, cup_z),
        major_radius=0.022 * scale,
        minor_radius=0.006 * scale,
        major_segments=20,
        minor_segments=10,
        rotation=(1.5708, 0.0, 0.0),
        material=mats['ceramic_white'],
    )
    parts.append(handle)

    coffee = create_cylinder(
        f"{name}_coffee",
        location=(x, y, cup_z + 0.025 * scale),
        radius=0.040 * scale,
        depth=0.010 * scale,
        vertices=24,
        material=mats['coffee_crema'],
        bevel_width=0.0,
    )
    parts.append(coffee)

    return join_objects(parts, name, pivot_location=location)


def create_croissant(name, location, yaw, mats, scale=1.0):
    x, y, z = location
    mat = mats['croissant']
    segs = [
        (0.0, 0.0, 0.024, (0.048, 0.030, 0.024), 0.0),
        (-0.030, -0.008, 0.021, (0.038, 0.025, 0.020), 0.35),
        (0.030, -0.008, 0.021, (0.038, 0.025, 0.020), -0.35),
        (-0.052, -0.022, 0.016, (0.028, 0.018, 0.015), 0.75),
        (0.052, -0.022, 0.016, (0.028, 0.018, 0.015), -0.75),
    ]
    parts = []
    cos_y = math.cos(yaw)
    sin_y = math.sin(yaw)
    for idx, (lx, ly, lz, sc, rot_z) in enumerate(segs):
        wx = x + (lx * cos_y - ly * sin_y) * scale
        wy = y + (lx * sin_y + ly * cos_y) * scale
        wz = z + lz * scale
        s = create_sphere(
            f"{name}_seg_{idx}",
            location=(wx, wy, wz),
            radius=1.0,
            scale=(sc[0] * scale, sc[1] * scale, sc[2] * scale),
            rotation=(0.0, 0.0, yaw + rot_z),
            segments=18,
            rings=12,
            material=mat,
        )
        parts.append(s)
    return join_objects(parts, name, pivot_location=location)


def create_cat_ear_bun(name, location, mats, scale=1.0):
    x, y, z = location
    bun_mat = mats['pastry_bun']
    choc_mat = mats['coffee_crema']
    parts = [
        create_sphere(
            f"{name}_body",
            location=(x, y, z + 0.024 * scale),
            radius=1.0,
            scale=(0.042 * scale, 0.038 * scale, 0.028 * scale),
            segments=18,
            rings=14,
            material=bun_mat,
        ),
        create_sphere(
            f"{name}_earL",
            location=(x - 0.024 * scale, y + 0.010 * scale, z + 0.044 * scale),
            radius=1.0,
            scale=(0.014 * scale, 0.010 * scale, 0.018 * scale),
            rotation=(0.0, -0.35, 0.0),
            segments=12,
            rings=10,
            material=bun_mat,
        ),
        create_sphere(
            f"{name}_earR",
            location=(x + 0.024 * scale, y + 0.010 * scale, z + 0.044 * scale),
            radius=1.0,
            scale=(0.014 * scale, 0.010 * scale, 0.018 * scale),
            rotation=(0.0, 0.35, 0.0),
            segments=12,
            rings=10,
            material=bun_mat,
        ),
        create_sphere(
            f"{name}_nose",
            location=(x, y - 0.036 * scale, z + 0.024 * scale),
            radius=0.005 * scale,
            segments=10,
            rings=8,
            material=choc_mat,
        ),
    ]
    return join_objects(parts, name, pivot_location=location)


def create_berry_tart(name, location, mats, scale=1.0):
    x, y, z = location
    bun_mat = mats['pastry_bun']
    cream_mat = mats['cream_trim']
    berry_mat = mats['berry_red']
    parts = [
        create_cylinder(
            f"{name}_shell",
            location=(x, y, z + 0.012 * scale),
            radius=0.038 * scale,
            depth=0.022 * scale,
            vertices=20,
            material=bun_mat,
            bevel_width=0.004 * scale,
        ),
        create_sphere(
            f"{name}_custard",
            location=(x, y, z + 0.020 * scale),
            radius=1.0,
            scale=(0.032 * scale, 0.032 * scale, 0.012 * scale),
            segments=16,
            rings=10,
            material=cream_mat,
        ),
    ]
    for b_i in range(5):
        ang = b_i * (2.0 * math.pi / 5.0)
        bx = x + (0.014 * math.cos(ang) if b_i < 4 else 0.0) * scale
        by = y + (0.014 * math.sin(ang) if b_i < 4 else 0.0) * scale
        bz = z + (0.028 if b_i < 4 else 0.033) * scale
        parts.append(create_sphere(
            f"{name}_berry_{b_i}",
            location=(bx, by, bz),
            radius=0.009 * scale,
            segments=10,
            rings=8,
            material=berry_mat,
        ))
    return join_objects(parts, name, pivot_location=location)


def build_barista_zone(mats):
    oak_wood = mats['honey_oak_wood']
    oak_dark = mats['honey_oak_dark']
    trim = mats['cream_trim']
    marble = mats['counter_marble']
    steel = mats['stainless_steel']
    brass = mats['brass']
    copper = mats['copper']
    dark_metal = mats['dark_metal']
    glass = mats['glass_clear']
    ceramic = mats['ceramic_white']
    saucer_mat = mats['ceramic_saucer']
    crema = mats['coffee_crema']
    sage_boucle = mats['boucle_sage']
    terra_boucle = mats['boucle_terracotta']

    # ==========================================================================
    # 1. FLUTED & PANELED U-SHAPED HONEY-OAK BARISTA COUNTER WITH MARBLE TOP
    # ==========================================================================
    counter_parts = []
    glass_case_parts = []

    # Back wing (X in [-5.68, -3.15], Y in [+2.45, +3.48], Z in [0.08, 0.88] resting on kickplate)
    counter_parts.append(create_box(
        'Counter_Back_Body',
        location=(-4.415, 2.965, 0.48),
        dimensions=(2.53, 1.03, 0.80),
        material=oak_wood,
        bevel_width=0.010,
        uv_scale=(1.6, 1.6),
    ))
    # Right wing (X in [-3.95, -3.15], Y in [-2.65, +2.44], Z in [0.08, 0.88] non-overlapping with Back wing)
    counter_parts.append(create_box(
        'Counter_Right_Body',
        location=(-3.55, -0.105, 0.48),
        dimensions=(0.80, 5.09, 0.80),
        material=oak_wood,
        bevel_width=0.010,
        uv_scale=(1.6, 1.6),
    ))
    # Front wing (X in [-5.68, -3.96], Y in [-2.65, -1.85], Z in [0.08, 0.88] non-overlapping with Right wing)
    counter_parts.append(create_box(
        'Counter_Front_Body',
        location=(-4.82, -2.25, 0.48),
        dimensions=(1.72, 0.80, 0.80),
        material=oak_wood,
        bevel_width=0.010,
        uv_scale=(1.6, 1.6),
    ))

    # Recessed wainscoted panel trim along front face (Y = -2.65, stepped Y so frame & inset don't Z-fight)
    for p_i, px_f in enumerate([-5.15, -4.40, -3.65]):
        counter_parts.append(create_box(
            f'Counter_FrontPanelFrame_{p_i}',
            location=(px_f, -2.662, 0.48),
            dimensions=(0.62, 0.020, 0.62),
            material=oak_dark,
            bevel_width=0.004,
        ))
        counter_parts.append(create_box(
            f'Counter_FrontPanelInset_{p_i}',
            location=(px_f, -2.668, 0.48),
            dimensions=(0.50, 0.016, 0.50),
            material=oak_wood,
            bevel_width=0.004,
        ))

    # Vertical fluting slats along right face (X = -3.136, Z in [0.10, 0.86] strictly above kickplate)
    num_right_slats = 28
    for i in range(num_right_slats):
        sy = -2.52 + i * (4.90 / (num_right_slats - 1))
        counter_parts.append(create_box(
            f'Counter_RightSlat_{i}',
            location=(-3.136, sy, 0.48),
            dimensions=(0.024, 0.055, 0.76),
            material=oak_dark if (i % 2 == 0) else oak_wood,
            bevel_width=0.004,
            rotate_uv=True,
        ))

    # Dark oak kickplate base along bottom (Z in [0.00, 0.08], non-overlapping corner joint)
    counter_parts.append(create_box(
        'Counter_Right_Kick',
        location=(-3.55, 0.415, 0.04),
        dimensions=(0.76, 6.09, 0.078),
        material=oak_dark,
        bevel_width=0.004,
    ))
    counter_parts.append(create_box(
        'Counter_Front_Kick',
        location=(-4.80, -2.25, 0.04),
        dimensions=(1.72, 0.76, 0.078),
        material=oak_dark,
        bevel_width=0.004,
    ))

    # Overhanging Cream Marble Countertop Slabs (Z in [0.882, 0.937], non-overlapping butt joints)
    counter_parts.append(create_box(
        'Counter_Back_Top',
        location=(-4.39, 2.97, 0.9095),
        dimensions=(2.62, 1.10, 0.055),
        material=marble,
        bevel_width=0.008,
    ))
    counter_parts.append(create_box(
        'Counter_Right_Top',
        location=(-3.53, -0.145, 0.9095),
        dimensions=(0.90, 5.11, 0.055),
        material=marble,
        bevel_width=0.008,
    ))
    counter_parts.append(create_box(
        'Counter_Front_Top',
        location=(-4.845, -2.25, 0.9095),
        dimensions=(1.71, 0.90, 0.055),
        material=marble,
        bevel_width=0.008,
    ))

    join_objects(counter_parts, 'Furniture_BaristaCounter')

    # ==========================================================================
    # 2. TWO HONEY-OAK & SAGE BOUCLE BARSTOOLS IN FRONT OF COUNTER (Y = -3.02)
    # ==========================================================================
    for s_idx, (bx_s, by_s) in enumerate([(-4.35, -3.02), (-3.52, -3.02)], start=1):
        stool_parts = [
            # Plush sage-green bouclé round seat cushion
            create_cylinder(
                f'Barstool_{s_idx}_Cushion',
                location=(bx_s, by_s, 0.625),
                radius=0.19,
                depth=0.072,
                vertices=32,
                material=sage_boucle,
                bevel_width=0.022,
            ),
            # Honey-oak seat base plate
            create_cylinder(
                f'Barstool_{s_idx}_SeatPlate',
                location=(bx_s, by_s, 0.574),
                radius=0.18,
                depth=0.028,
                vertices=32,
                material=oak_wood,
                bevel_width=0.006,
            ),
            # Brass footrest ring
            create_torus(
                f'Barstool_{s_idx}_FootRing',
                location=(bx_s, by_s, 0.22),
                major_radius=0.165,
                minor_radius=0.009,
                material=brass,
            ),
        ]
        # 4 Splayed turned oak legs
        for leg_i in range(4):
            ang = (leg_i + 0.5) * (math.pi / 2.0)
            lx_top = bx_s + 0.12 * math.cos(ang)
            ly_top = by_s + 0.12 * math.sin(ang)
            lx_bot = bx_s + 0.18 * math.cos(ang)
            ly_bot = by_s + 0.18 * math.sin(ang)
            stool_parts.append(create_cylinder(
                f'Barstool_{s_idx}_Leg_{leg_i}',
                location=(0.5 * (lx_top + lx_bot), 0.5 * (ly_top + ly_bot), 0.285),
                radius=0.018,
                depth=0.56,
                vertices=14,
                rotation=(0.10 * math.sin(ang), -0.10 * math.cos(ang), 0.0),
                material=oak_wood,
                bevel_width=0.003,
            ))
        join_objects(stool_parts, f'Furniture_Barstool_{s_idx}', pivot_location=(bx_s, by_s, 0.0))

    # ==========================================================================
    # 3. FULL-HEIGHT APOTHECARY BACK-BAR & LEFT-WALL HUTCH (36+ 3D Jars, Canisters & Copper Mugs)
    # ==========================================================================
    hutch_parts = []
    jar_glass_parts = []

    # 3A. Back-Wall 3-Bay x 4-Tier Honey-Oak Apothecary Hutch (X in [-5.66, -2.36], Y = +3.32, Z in [0.95, 3.46])
    hx_min, hx_max = -5.64, -2.36
    hx_mid = 0.5 * (hx_min + hx_max)
    hw_total = hx_max - hx_min
    hy_hutch = 3.32

    # Back panel (Y in [3.475, 3.500]) & top crown cornice (Z in [3.41, 3.485])
    hutch_parts.append(create_box(
        'Hutch_BackPanel',
        location=(hx_mid, 3.488, 2.20),
        dimensions=(hw_total, 0.024, 2.42),
        material=oak_dark,
        bevel_width=0.004,
    ))
    hutch_parts.append(create_box(
        'Hutch_TopCornice',
        location=(hx_mid, hy_hutch - 0.01, 3.448),
        dimensions=(hw_total + 0.08, 0.36, 0.072),
        material=oak_wood,
        bevel_width=0.008,
    ))

    # 4 Vertical Hutch Uprights dividing 3 bays along the back wall (Y in [3.165, 3.465], Z in [0.95, 3.405])
    bay_xs = [-5.62, -4.53, -3.44, -2.38]
    for u_i, ux in enumerate(bay_xs):
        hutch_parts.append(create_box(
            f'Hutch_Upright_{u_i}',
            location=(ux, 3.315, 2.178),
            dimensions=(0.055, 0.30, 2.45),
            material=oak_wood,
            bevel_width=0.006,
            rotate_uv=True,
        ))

    # 4 Horizontal Shelf Tiers across the 3 bays (stepped Y depth 0.27 vs 0.30 so shelves never Z-fight uprights)
    shelf_zs = [1.42, 1.96, 2.50, 3.04]
    for s_i, sz in enumerate(shelf_zs):
        hutch_parts.append(create_box(
            f'Hutch_BackShelf_{s_i}',
            location=(hx_mid, 3.32, sz),
            dimensions=(hw_total - 0.04, 0.27, 0.042),
            material=oak_wood,
            bevel_width=0.006,
        ))

    # Under-Shelf Brass Mug Rail & 8 Hanging Copper / Ceramic Mugs at Z = 1.30
    hutch_parts.append(create_cylinder(
        'Hutch_BrassMugRail',
        location=(hx_mid, hy_hutch - 0.06, 1.34),
        radius=0.009,
        depth=hw_total - 0.16,
        rotation=(0.0, 1.5708, 0.0),
        material=brass,
        bevel_width=0.002,
    ))
    for m_i in range(8):
        mx = -5.42 + m_i * 0.41
        m_mat = copper if (m_i % 2 == 0) else brass
        # Brass S-hook
        hutch_parts.append(create_cylinder(
            f'Hutch_MugHook_{m_i}',
            location=(mx, hy_hutch - 0.06, 1.30),
            radius=0.004,
            depth=0.06,
            material=brass,
            bevel_width=0.0,
        ))
        # Hanging Copper/Brass Barista Mug
        hutch_parts.append(create_cylinder(
            f'Hutch_CopperMug_{m_i}',
            location=(mx, hy_hutch - 0.06, 1.23),
            radius=0.044,
            depth=0.092,
            vertices=20,
            rotation=(0.12, 0.0, 0.25 if (m_i % 2 == 0) else -0.20),
            material=m_mat,
            bevel_width=0.005,
        ))
        hutch_parts.append(create_torus(
            f'Hutch_CopperMugHandle_{m_i}',
            location=(mx + 0.044, hy_hutch - 0.06, 1.23),
            major_radius=0.022,
            minor_radius=0.005,
            rotation=(1.5708, 0.0, 0.0),
            material=brass,
        ))

    # Populate the 3x4 Back-Wall Hutch Tiers with 18 Clear Glass Coffee-Bean Jars & 9 Ceramic Canisters
    jar_counter = 0
    for tier_idx, sz in enumerate(shelf_zs):
        base_z = sz + 0.023
        for bay_idx in range(3):
            bx0 = bay_xs[bay_idx] + 0.08
            bx1 = bay_xs[bay_idx + 1] - 0.08
            # 3 items per bay per tier = 36 items total!
            for slot in range(3):
                ix = bx0 + (slot + 0.5) * ((bx1 - bx0) / 3.0)
                iy = hy_hutch - 0.02
                item_type = (tier_idx + bay_idx + slot) % 3
                if item_type in (0, 1):
                    # Clear Glass Coffee-Bean Apothecary Jar
                    jh = 0.21 if (slot % 2 == 0) else 0.17
                    jr = 0.058 if (slot % 2 == 0) else 0.052
                    jar_glass_parts.append(create_cylinder(
                        f'Apothecary_JarGlass_{jar_counter}',
                        location=(ix, iy, base_z + jh * 0.5),
                        radius=jr,
                        depth=jh,
                        vertices=20,
                        material=glass,
                        bevel_width=0.005,
                    ))
                    # Dark-roast coffee beans inside the glass jar (elevated 8mm above jar bottom)
                    fill_mat = crema if ((jar_counter % 5) != 4) else mats['croissant']
                    fill_h = jh * 0.80
                    hutch_parts.append(create_cylinder(
                        f'Apothecary_JarBeans_{jar_counter}',
                        location=(ix, iy, base_z + 0.010 + fill_h * 0.5),
                        radius=jr * 0.86,
                        depth=fill_h,
                        vertices=18,
                        material=fill_mat,
                        bevel_width=0.004,
                    ))
                    # Small rectangular vintage kraft-paper label plaque on the front of the jar
                    hutch_parts.append(create_box(
                        f'Apothecary_JarLabel_{jar_counter}',
                        location=(ix, iy - jr - 0.004, base_z + jh * 0.46),
                        dimensions=(jr * 0.92, 0.005, jh * 0.24),
                        material=mats['book_ochre'],
                        bevel_width=0.001,
                    ))
                    # Turned dark-oak wooden lid with knob
                    hutch_parts.append(create_cylinder(
                        f'Apothecary_JarLid_{jar_counter}',
                        location=(ix, iy, base_z + jh + 0.016),
                        radius=jr * 1.04,
                        depth=0.028,
                        vertices=20,
                        material=oak_dark,
                        bevel_width=0.005,
                    ))
                    hutch_parts.append(create_sphere(
                        f'Apothecary_JarKnob_{jar_counter}',
                        location=(ix, iy, base_z + jh + 0.038),
                        radius=0.016,
                        segments=12,
                        rings=8,
                        material=brass if (jar_counter % 2 == 0) else oak_dark,
                    ))
                    jar_counter += 1
                else:
                    # Ribbed Ceramic Tea / Sugar Canister or Copper Kettle
                    if tier_idx == 0 and slot == 1:
                        # Gleaming Copper Gooseneck Kettle on shelf
                        hutch_parts.append(create_cylinder(
                            f'Apothecary_Kettle_{tier_idx}_{bay_idx}',
                            location=(ix, iy, base_z + 0.085),
                            radius=0.062,
                            depth=0.17,
                            vertices=20,
                            material=copper,
                            bevel_width=0.010,
                        ))
                        hutch_parts.append(create_cylinder(
                            f'Apothecary_KettleSpout_{tier_idx}_{bay_idx}',
                            location=(ix + 0.068, iy - 0.02, base_z + 0.11),
                            radius=0.008,
                            depth=0.14,
                            rotation=(0.0, 0.65, 0.0),
                            material=brass,
                            bevel_width=0.0,
                        ))
                    else:
                        c_mat = ceramic if ((tier_idx + bay_idx) % 2 == 0) else saucer_mat
                        ch = 0.18
                        cr = 0.056
                        hutch_parts.append(create_cylinder(
                            f'Apothecary_Canister_{tier_idx}_{bay_idx}_{slot}',
                            location=(ix, iy, base_z + ch * 0.5),
                            radius=cr,
                            depth=ch,
                            vertices=20,
                            material=c_mat,
                            bevel_width=0.008,
                        ))
                        hutch_parts.append(create_cylinder(
                            f'Apothecary_CanisterLid_{tier_idx}_{bay_idx}_{slot}',
                            location=(ix, iy, base_z + ch + 0.014),
                            radius=cr * 1.04,
                            depth=0.024,
                            vertices=20,
                            material=oak_wood,
                            bevel_width=0.005,
                        ))

    # 3B. Left-Wall Full-Height Framed Apothecary Hutch Framing the Menu Board (X = -5.54, Y in [-2.38, +2.76])
    # Counter-height wooden dado ledge strictly between the front and back marble counter wings (Y in [-1.62, +1.44])
    hutch_parts.append(create_box(
        'LeftWall_CounterLedge',
        location=(-5.53, -0.09, 0.908),
        dimensions=(0.30, 3.06, 0.042),
        material=oak_wood,
        bevel_width=0.006,
    ))
    # 5 Full-Height Vertical Honey-Oak Uprights from counter ledge up to top cornice (Z in [0.94, 3.445])
    lw_upright_ys = [-2.36, -1.44, 0.28, 1.52, 2.74]
    for u_i, uy in enumerate(lw_upright_ys):
        hutch_parts.append(create_box(
            f'LeftWall_Upright_{u_i}',
            location=(-5.54, uy, 2.192),
            dimensions=(0.28, 0.055, 2.50),
            material=oak_wood,
            bevel_width=0.006,
            rotate_uv=True,
        ))
        # Lower floor-to-counter pilaster only in open floor well (u_i in 1, 2) so no overlap with counter wings!
        if u_i in (1, 2):
            hutch_parts.append(create_box(
                f'LeftWall_LowerPilaster_{u_i}',
                location=(-5.58, uy, 0.442),
                dimensions=(0.20, 0.06, 0.87),
                material=oak_dark,
                bevel_width=0.005,
                rotate_uv=True,
            ))

    # Top continuous shelf (stepped X depth 0.25 vs 0.28) & crown cornice above Menu Board (Z = 3.48)
    hutch_parts.append(create_box(
        'LeftWall_TopShelf',
        location=(-5.55, 0.19, 3.04),
        dimensions=(0.25, 5.06, 0.042),
        material=oak_wood,
        bevel_width=0.006,
    ))
    hutch_parts.append(create_box(
        'LeftWall_TopCornice',
        location=(-5.52, 0.19, 3.482),
        dimensions=(0.33, 5.18, 0.065),
        material=oak_dark,
        bevel_width=0.008,
    ))
    # Populate the top left-wall shelf (Z = 3.06) with 8 ceramic canisters & glass bean jars
    for top_i in range(8):
        ty_p = -2.05 + top_i * 0.62
        hutch_parts.append(create_cylinder(
            f'LeftWall_TopCanister_{top_i}',
            location=(-5.52, ty_p, 3.155),
            radius=0.052,
            depth=0.18,
            vertices=18,
            material=ceramic if (top_i % 2 == 0) else copper,
            bevel_width=0.006,
        ))
        hutch_parts.append(create_cylinder(
            f'LeftWall_TopCanisterLid_{top_i}',
            location=(-5.52, ty_p, 3.258),
            radius=0.055,
            depth=0.022,
            vertices=18,
            material=oak_dark,
            bevel_width=0.004,
        ))

    # Solid Honey-Oak Shelf directly beneath the Chalkboard Menu Board (stepped X depth 0.25, Y narrower than Menu_Frame_Outer)
    hutch_parts.append(create_box(
        'LeftWall_MenuUnderShelf',
        location=(-5.55, -0.58, 1.24),
        dimensions=(0.25, 1.62, 0.040),
        material=oak_wood,
        bevel_width=0.006,
    ))
    # Brass Mug Rail anchored to the underside of LeftWall_MenuUnderShelf + 6 Hanging Copper Mugs
    hutch_parts.append(create_cylinder(
        'LeftWall_MenuMugRail',
        location=(-5.52, -0.58, 1.185),
        radius=0.009,
        depth=1.64,
        rotation=(1.5708, 0.0, 0.0),
        material=brass,
        bevel_width=0.002,
    ))
    for br_y in (-1.30, -0.58, 0.14):
        hutch_parts.append(create_cylinder(
            f'LeftWall_RailPost_{br_y:.2f}',
            location=(-5.52, br_y, 1.215),
            radius=0.015,
            depth=0.045,
            material=brass,
            bevel_width=0.002,
        ))
    for lm_i in range(6):
        lmy = -1.20 + lm_i * 0.248
        hutch_parts.append(create_cylinder(
            f'LeftWall_MugHook_{lm_i}',
            location=(-5.52, lmy, 1.155),
            radius=0.005,
            depth=0.06,
            material=brass,
            bevel_width=0.0,
        ))
        hutch_parts.append(create_cylinder(
            f'LeftWall_CopperMug_{lm_i}',
            location=(-5.52, lmy, 1.08),
            radius=0.048,
            depth=0.098,
            vertices=20,
            rotation=(0.0, 0.12, 0.25 if (lm_i % 2 == 0) else -0.20),
            material=copper if (lm_i % 2 == 0) else brass,
            bevel_width=0.005,
        ))

    # Flanking Back-Side Shelf Bays on Left Wall (Y in [+0.28, +2.74] at Z = 1.48, 2.00, 2.52)
    for lw_z_idx, lw_z in enumerate([1.48, 2.00, 2.52]):
        hutch_parts.append(create_box(
            f'LeftWall_SideShelf_{lw_z_idx}',
            location=(-5.55, 1.51, lw_z),
            dimensions=(0.24, 2.40, 0.038),
            material=oak_wood,
            bevel_width=0.006,
        ))
        for j_i in range(4):
            ly_j = 0.56 + j_i * 0.60
            if (j_i + lw_z_idx) % 2 == 0:
                jar_glass_parts.append(create_cylinder(
                    f'LeftWall_BeanJarGlass_{lw_z_idx}_{j_i}',
                    location=(-5.52, ly_j, lw_z + 0.115),
                    radius=0.054,
                    depth=0.19,
                    vertices=18,
                    material=glass,
                    bevel_width=0.005,
                ))
                hutch_parts.append(create_cylinder(
                    f'LeftWall_BeanJarFill_{lw_z_idx}_{j_i}',
                    location=(-5.52, ly_j, lw_z + 0.105),
                    radius=0.046,
                    depth=0.15,
                    vertices=16,
                    material=crema,
                    bevel_width=0.004,
                ))
            else:
                hutch_parts.append(create_cylinder(
                    f'LeftWall_Canister_{lw_z_idx}_{j_i}',
                    location=(-5.52, ly_j, lw_z + 0.105),
                    radius=0.052,
                    depth=0.17,
                    vertices=18,
                    material=ceramic,
                    bevel_width=0.006,
                ))
            hutch_parts.append(create_cylinder(
                f'LeftWall_CanisterLid_{lw_z_idx}_{j_i}',
                location=(-5.52, ly_j, lw_z + 0.222),
                radius=0.058,
                depth=0.024,
                vertices=18,
                material=oak_dark,
                bevel_width=0.004,
            ))

        # Front-Side Shelf Bay on Left Wall (Y in [-2.36, -1.44] at Z = 1.48, 2.00, 2.52)
        hutch_parts.append(create_box(
            f'LeftWall_FrontShelf_{lw_z_idx}',
            location=(-5.55, -1.90, lw_z),
            dimensions=(0.24, 0.86, 0.038),
            material=oak_wood,
            bevel_width=0.006,
        ))
        for fj_i, fj_y in enumerate([-2.12, -1.68]):
            jar_glass_parts.append(create_cylinder(
                f'LeftWall_FrontJarGlass_{lw_z_idx}_{fj_i}',
                location=(-5.52, fj_y, lw_z + 0.110),
                radius=0.052,
                depth=0.18,
                vertices=18,
                material=glass,
                bevel_width=0.005,
            ))
            hutch_parts.append(create_cylinder(
                f'LeftWall_FrontJarFill_{lw_z_idx}_{fj_i}',
                location=(-5.52, fj_y, lw_z + 0.102),
                radius=0.044,
                depth=0.14,
                vertices=16,
                material=crema if (fj_i == 0) else mats['croissant'],
                bevel_width=0.004,
            ))
            hutch_parts.append(create_cylinder(
                f'LeftWall_FrontJarLid_{lw_z_idx}_{fj_i}',
                location=(-5.52, fj_y, lw_z + 0.212),
                radius=0.056,
                depth=0.022,
                vertices=18,
                material=oak_dark,
                bevel_width=0.004,
            ))

    # Slatted Honey-Oak Duckboard Barista Floor Mat inside the U-counter well (Z = 0.014)
    for sl_i in range(14):
        sly = -1.45 + sl_i * 0.26
        hutch_parts.append(create_box(
            f'Barista_FloorDuckboard_{sl_i}',
            location=(-4.65, sly, 0.014),
            dimensions=(1.18, 0.18, 0.022),
            material=oak_dark if (sl_i % 2 == 0) else oak_wood,
            bevel_width=0.004,
        ))

    join_objects(hutch_parts, 'Furniture_Barista_ApothecaryHutch')
    join_objects(jar_glass_parts, 'Glass_ApothecaryJars')

    # ==========================================================================
    # 4. ESPRESSO MACHINE (Interactive_EspressoMachine + SteamEmitter_Espresso)
    # ==========================================================================
    ex, ey, ez = -3.45, 0.55, 0.937
    esp_parts = []

    # Main stainless steel & gleaming brass commercial 2-group body (Z in [ez+0.01, ez+0.39])
    esp_parts.append(create_box(
        'Esp_BodyMain',
        location=(ex, ey, ez + 0.20),
        dimensions=(0.46, 0.66, 0.38),
        material=steel,
        bevel_width=0.016,
    ))
    # Gleaming Brass Side Panels & Front Crest Trim
    esp_parts.append(create_box(
        'Esp_BrassSidePanels',
        location=(ex, ey, ez + 0.20),
        dimensions=(0.42, 0.69, 0.34),
        material=brass,
        bevel_width=0.012,
    ))
    esp_parts.append(create_box(
        'Esp_UpperHood',
        location=(ex - 0.01, ey, ez + 0.43),
        dimensions=(0.43, 0.64, 0.07),
        material=brass,
        bevel_width=0.010,
    ))
    # Brass pressure gauges on front-right face
    for g_z in (ez + 0.30, ez + 0.38):
        esp_parts.append(create_cylinder(
            f'Esp_Gauge_{g_z:.2f}',
            location=(ex + 0.235, ey, g_z),
            radius=0.032,
            depth=0.02,
            rotation=(0.0, 1.5708, 0.0),
            material=brass,
            bevel_width=0.003,
        ))
    # Drip tray & dark grate
    esp_parts.append(create_box(
        'Esp_DripTray',
        location=(ex + 0.08, ey, ez + 0.03),
        dimensions=(0.36, 0.62, 0.05),
        material=dark_metal,
        bevel_width=0.005,
    ))
    # Two brass group heads + portafilters + dark handles
    for gy in (ey - 0.16, ey + 0.16):
        esp_parts.append(create_cylinder(
            f'Esp_GroupHead_{gy:.2f}',
            location=(ex + 0.12, gy, ez + 0.26),
            radius=0.048,
            depth=0.07,
            material=brass,
            bevel_width=0.005,
        ))
        esp_parts.append(create_cylinder(
            f'Esp_Handle_{gy:.2f}',
            location=(ex + 0.23, gy, ez + 0.24),
            radius=0.014,
            depth=0.18,
            rotation=(0.0, 1.5708, 0.15),
            material=dark_metal,
            bevel_width=0.003,
        ))
    # Brass Steam Wands on sides
    for wy in (ey - 0.28, ey + 0.28):
        esp_parts.append(create_cylinder(
            f'Esp_SteamWand_{wy:.2f}',
            location=(ex + 0.14, wy, ez + 0.19),
            radius=0.007,
            depth=0.20,
            rotation=(0.20, 0.15, 0.0),
            material=brass,
            bevel_width=0.001,
        ))
    # Top brass cup-warmer rail + 6 stacked porcelain cups on top
    esp_parts.append(create_box(
        'Esp_TopRail_Back',
        location=(ex - 0.16, ey, ez + 0.485),
        dimensions=(0.015, 0.60, 0.04),
        material=brass,
        bevel_width=0.002,
    ))
    for cy_off in (-0.22, -0.08, 0.08, 0.22):
        esp_parts.append(create_cylinder(
            f'Esp_WarmerCup_{cy_off:.2f}',
            location=(ex - 0.04, ey + cy_off, ez + 0.495),
            radius=0.035,
            depth=0.06,
            material=ceramic,
            bevel_width=0.004,
        ))
    for cy_off in (-0.15, 0.15):
        esp_parts.append(create_cylinder(
            f'Esp_WarmerCupTop_{cy_off:.2f}',
            location=(ex - 0.04, ey + cy_off, ez + 0.555),
            radius=0.034,
            depth=0.058,
            material=ceramic,
            bevel_width=0.004,
        ))

    join_objects(esp_parts, 'Interactive_EspressoMachine', pivot_location=(ex, ey, ez + 0.22))

    # Steam emitter Empty above Espresso Machine
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(-3.45, 0.55, 1.38))
    steam_esp = bpy.context.active_object
    steam_esp.name = 'SteamEmitter_Espresso'

    # ==========================================================================
    # 5. TWO TALL GLASS-HOPPER COFFEE GRINDERS, 4 SYRUP BOTTLES & COPPER KETTLE
    # ==========================================================================
    grinder_glass_parts = []
    counter_props = []
    for g_idx, gy_pos in enumerate([1.18, 1.50], start=1):
        gx_pos = -3.48
        # Grinder base & body
        counter_props.append(create_cylinder(
            f'Grinder_{g_idx}_Base',
            location=(gx_pos, gy_pos, ez + 0.14),
            radius=0.085,
            depth=0.28,
            vertices=24,
            material=dark_metal if g_idx == 1 else brass,
            bevel_width=0.008,
        ))
        counter_props.append(create_cylinder(
            f'Grinder_{g_idx}_Collar',
            location=(gx_pos, gy_pos, ez + 0.295),
            radius=0.072,
            depth=0.032,
            vertices=24,
            material=brass,
            bevel_width=0.004,
        ))
        # Clear glass bean hopper on top
        grinder_glass_parts.append(create_cylinder(
            f'Grinder_{g_idx}_HopperGlass',
            location=(gx_pos, gy_pos, ez + 0.415),
            radius=0.088,
            depth=0.20,
            vertices=24,
            material=glass,
            bevel_width=0.005,
        ))
        # Coffee beans inside hopper
        counter_props.append(create_cylinder(
            f'Grinder_{g_idx}_HopperBeans',
            location=(gx_pos, gy_pos, ez + 0.375),
            radius=0.074,
            depth=0.105,
            vertices=20,
            material=crema,
            bevel_width=0.004,
        ))
        # Hopper lid
        counter_props.append(create_cylinder(
            f'Grinder_{g_idx}_Lid',
            location=(gx_pos, gy_pos, ez + 0.53),
            radius=0.094,
            depth=0.022,
            vertices=24,
            material=oak_dark,
            bevel_width=0.005,
        ))

    # 4 Syrup Bottles with Brass Pumps on the counter (Y in [1.78, 2.22])
    for sb_i in range(4):
        sby = 1.80 + sb_i * 0.13
        sbx = -3.52 + (sb_i % 2) * 0.08
        counter_props.append(create_cylinder(
            f'SyrupBottle_{sb_i}_Body',
            location=(sbx, sby, ez + 0.095),
            radius=0.031,
            depth=0.19,
            vertices=16,
            material=crema if (sb_i % 2 == 0) else mats['croissant'],
            bevel_width=0.006,
        ))
        counter_props.append(create_cylinder(
            f'SyrupBottle_{sb_i}_Label',
            location=(sbx, sby, ez + 0.09),
            radius=0.0355,
            depth=0.07,
            vertices=16,
            material=trim,
            bevel_width=0.0,
        ))
        counter_props.append(create_cylinder(
            f'SyrupBottle_{sb_i}_Pump',
            location=(sbx, sby, ez + 0.22),
            radius=0.008,
            depth=0.06,
            vertices=10,
            material=brass,
            bevel_width=0.0,
        ))

    # Copper Gooseneck Kettle on counter near front corner
    counter_props.append(create_cylinder(
        'Counter_CopperKettle_Body',
        location=(-3.55, -2.18, ez + 0.085),
        radius=0.065,
        depth=0.17,
        vertices=24,
        material=copper,
        bevel_width=0.010,
    ))
    counter_props.append(create_cylinder(
        'Counter_CopperKettle_Lid',
        location=(-3.55, -2.18, ez + 0.182),
        radius=0.048,
        depth=0.02,
        vertices=20,
        material=brass,
        bevel_width=0.004,
    ))
    join_objects(counter_props, 'Prop_BaristaCounter_Equipment')
    join_objects(grinder_glass_parts, 'Glass_GrinderHoppers')

    # ==========================================================================
    # 6. 2-TIER GLASS PATISSERIE DISPLAY CASE (Glass_PastryCase + Croissants, Cat-Ear Buns & Berry Tarts)
    # ==========================================================================
    px, py, pz = -3.48, -1.22, 0.937
    case_w, case_l, case_h = 0.56, 1.18, 0.52

    pastry_base_parts = [
        create_box(
            'Pastry_BaseTray',
            location=(px, py, pz + 0.025),
            dimensions=(case_w, case_l, 0.05),
            material=oak_dark,
            bevel_width=0.006,
        ),
        create_box(
            'Pastry_WoodPlatter_Lower',
            location=(px, py, pz + 0.060),
            dimensions=(case_w - 0.10, case_l - 0.12, 0.016),
            material=marble,
            bevel_width=0.004,
        ),
        # Middle tier shelf supported on brass rods
        create_box(
            'Pastry_MidShelf_Trim',
            location=(px - 0.02, py, pz + 0.255),
            dimensions=(case_w - 0.14, case_l - 0.14, 0.014),
            material=brass,
            bevel_width=0.003,
        ),
    ]
    # Brass corner framing pillars & top frame around the patisserie case
    for cx_s in (-1, 1):
        for cy_s in (-1, 1):
            pastry_base_parts.append(create_cylinder(
                f'Pastry_BrassPillar_{cx_s}_{cy_s}',
                location=(px + cx_s * (case_w * 0.47), py + cy_s * (case_l * 0.47), pz + case_h * 0.5 + 0.01),
                radius=0.010,
                depth=case_h - 0.04,
                vertices=12,
                material=brass,
                bevel_width=0.0,
            ))
    pastry_base_parts.append(create_box(
        'Pastry_TopBrassFrame',
        location=(px, py, pz + case_h + 0.012),
        dimensions=(case_w + 0.01, case_l + 0.01, 0.022),
        material=brass,
        bevel_width=0.004,
    ))
    join_objects(pastry_base_parts, 'Furniture_PastryCase_Base')

    # Glass walls, top, and middle shelf of patisserie display case (recessed cleanly inside base & brass frame)
    t_g = 0.010
    glass_case_parts.extend([
        create_box('Pastry_Glass_Top', (px, py, pz + case_h - 0.008), (case_w - 0.05, case_l - 0.05, t_g), material=glass, bevel_width=0.0),
        create_box('Pastry_Glass_Right', (px + case_w * 0.5 - 0.022, py, pz + case_h * 0.5 + 0.015), (t_g, case_l - 0.05, case_h - 0.06), material=glass, bevel_width=0.0),
        create_box('Pastry_Glass_Left', (px - case_w * 0.5 + 0.022, py, pz + case_h * 0.5 + 0.015), (t_g, case_l - 0.05, case_h - 0.06), material=glass, bevel_width=0.0),
        create_box('Pastry_Glass_Front', (px, py - case_l * 0.5 + 0.022, pz + case_h * 0.5 + 0.015), (case_w - 0.05, t_g, case_h - 0.06), material=glass, bevel_width=0.0),
        create_box('Pastry_Glass_Back', (px, py + case_l * 0.5 - 0.022, pz + case_h * 0.5 + 0.015), (case_w - 0.05, t_g, case_h - 0.06), material=glass, bevel_width=0.0),
        create_box('Pastry_Glass_MidShelf', (px - 0.02, py, pz + 0.270), (case_w - 0.18, case_l - 0.18, t_g), material=glass, bevel_width=0.0),
    ])
    join_objects(glass_case_parts, 'Glass_PastryCase')

    # Lower Tier: 6 Golden Croissants + 4 Berry Tarts
    croissant_locs = [
        (px - 0.09, py - 0.36, pz + 0.065, 0.25),
        (px + 0.09, py - 0.34, pz + 0.065, -0.20),
        (px - 0.09, py - 0.12, pz + 0.065, 0.10),
        (px + 0.09, py - 0.10, pz + 0.065, -0.30),
        (px - 0.09, py + 0.14, pz + 0.065, 0.35),
        (px + 0.09, py + 0.16, pz + 0.065, -0.15),
    ]
    for idx, (cx, cy, cz, cyaw) in enumerate(croissant_locs):
        create_croissant(f'Prop_Croissant_{idx+1}', (cx, cy, cz), cyaw, mats, scale=1.22)

    for idx, ty_off in enumerate([0.34, 0.44]):
        create_berry_tart(f'Prop_BerryTart_L_{idx}', (px - 0.09, py + ty_off, pz + 0.065), mats, scale=1.15)
        create_berry_tart(f'Prop_BerryTart_R_{idx}', (px + 0.09, py + ty_off, pz + 0.065), mats, scale=1.15)

    # Upper Tier: 4 Cute Cat-Ear Brioche Buns + 2 Berry Tarts
    for idx, by_off in enumerate([-0.34, -0.12, 0.12, 0.34]):
        create_cat_ear_bun(f'Prop_CatEarBun_{idx+1}', (px - 0.02, py + by_off, pz + 0.275), mats, scale=1.20)

    # ==========================================================================
    # 7. CHALKBOARD MENU SIGN ON LEFT WALL (menu_board_albedo.png)
    # ==========================================================================
    # Mounted flush with the front of the Apothecary Hutch bay (X = -5.45) and resting on LeftWall_MenuUnderShelf (Z = 1.25)
    mx, my, mz = -5.45, -0.58, 2.00
    mw, mh = 1.54, 1.38

    frame_objs = [
        create_box(
            'Menu_Frame_Outer',
            location=(mx, my, mz),
            dimensions=(0.06, mw + 0.12, mh + 0.12),
            material=oak_wood,
            bevel_width=0.010,
        ),
        create_box(
            'Menu_Frame_InnerTrim',
            location=(mx + 0.014, my, mz),
            dimensions=(0.04, mw + 0.04, mh + 0.04),
            material=oak_dark,
            bevel_width=0.005,
        ),
    ]
    join_objects(frame_objs, 'Prop_MenuBoard_Frame')

    menu_board = create_box(
        'Prop_MenuBoard',
        location=(mx + 0.028, my, mz),
        dimensions=(0.02, mw, mh),
        material=mats['menu_board'],
        bevel_width=0.002,
        uv_scale=None,
    )
    project_planar_uv(menu_board, plane='YZ', flip_u=False, flip_v=False, margin=0.0)

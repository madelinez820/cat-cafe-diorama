import math
import bpy
import bmesh
from mathutils import Vector
from materials import (
    create_sphere,
    create_cylinder,
    join_objects,
    set_smooth,
)


def bake_to_cat_space(obj):
    """
    Applies location, rotation, and scale on `obj` so `obj.location == (0,0,0)` and
    every vertex `v.co` is in exact cat-space coordinates.
    """
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def set_pivot_origin(obj, pivot_location):
    """Sets `obj` origin to `pivot_location` AFTER all sculpting and UV unwrapping are complete."""
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    saved_cursor = bpy.context.scene.cursor.location.copy()
    bpy.context.scene.cursor.location = Vector(pivot_location)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bpy.context.scene.cursor.location = saved_cursor


def apply_voxel_remesh_and_smooth(obj, voxel_size=0.0040, smooth_iters=20, smooth_factor=0.64):
    """
    Fuses overlapping anatomical primitives into a single watertight, ultra-smooth
    designer-toy vinyl manifold using Blender's Voxel Remesher + Corrective Smooth.
    """
    bake_to_cat_space(obj)

    remesh = obj.modifiers.new(name='VoxelRemesh', type='REMESH')
    remesh.mode = 'VOXEL'
    remesh.voxel_size = voxel_size
    remesh.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=remesh.name)

    csmooth = obj.modifiers.new(name='AnatomySmooth', type='CORRECTIVE_SMOOTH')
    csmooth.iterations = smooth_iters
    csmooth.factor = smooth_factor
    csmooth.smooth_type = 'SIMPLE'
    csmooth.use_only_smooth = True
    bpy.ops.object.modifier_apply(modifier=csmooth.name)

    set_smooth(obj, None)
    return obj


def sample_front_surface_y(head_obj, target_x, target_z, hy_center, search_r=0.022):
    """
    Finds the front-most (minimum `y`) vertex on the remeshed `head_obj` near `(target_x, target_z)`.
    Guarantees 3D eyes, closed eye arches, pink button nose, and `:3` smile sit flush on the face.
    """
    best_y = None
    r2 = search_r * search_r
    for v in head_obj.data.vertices:
        co = v.co
        if co.y < hy_center:
            d2 = (co.x - target_x) ** 2 + (co.z - target_z) ** 2
            if d2 <= r2:
                if best_y is None or co.y < best_y:
                    best_y = co.y
    if best_y is None:
        return hy_center - 0.132
    return best_y


def sculpt_chibi_head_details(head_obj, head_center, eyes_closed=False, eye_rx=0.032, eye_rz=0.034, eye_x_off=0.062):
    """
    Applies analytical high-poly vertex sculpting to the smooth designer-toy chibi head:
      1. Smooth concave inner ear cups aligned 1:1 with `cat_textures.py` (`ear_cx = +/-0.114, ear_cz = +0.114`)
      2. Smooth shallow recessed eye sockets for awake cats (`x = +/-eye_x_off, z = -0.008`)
    """
    hx, hy, hz = head_center
    mesh = head_obj.data

    # Pre-sample surface Y at eye centers before carving sockets
    eye_surf_y = {}
    for side in (-1.0, 1.0):
        eye_surf_y[side] = sample_front_surface_y(head_obj, hx + side * eye_x_off, hz - 0.008, hy, search_r=0.025)

    for v in mesh.vertices:
        co = v.co
        dx = co.x - hx
        dy = co.y - hy
        dz = co.z - hz

        # 1. Smooth Concave Inner Ear Cups (`ear_cx = +/-0.114, ear_cz = +0.114`, tilted `+/-0.42 rad`)
        if dz > 0.065 and dy < 0.022:
            for side in (-1.0, 1.0):
                ear_cx = side * 0.114
                ear_cz = 0.114
                ang = side * 0.42
                ca, sa = math.cos(ang), math.sin(ang)
                ex = (dx - ear_cx) * ca - (dz - ear_cz) * sa
                ez = (dx - ear_cx) * sa + (dz - ear_cz) * ca
                t_h = max(0.0, min(1.0, (ez + 0.030) / 0.068))
                half_w = max(0.006, 0.028 * (1.0 - 0.72 * (t_h ** 1.15)))
                d_ear = math.sqrt((ex / half_w) ** 2 + ((ez - 0.001) / 0.033) ** 2)
                if d_ear < 1.0 and dy < 0.010:
                    cup = (1.0 - d_ear * d_ear) ** 1.6
                    front_w = max(0.0, min(1.0, (0.010 - dy) / 0.030))
                    co.y += 0.016 * cup * front_w

        # 2. Smooth Shallow Eye Sockets for Awake Cats
        if not eyes_closed and dy < -0.040:
            for side in (-1.0, 1.0):
                ex = side * eye_x_off
                ez = -0.008
                d_eye = math.sqrt(((dx - ex) / (eye_rx * 1.05)) ** 2 + ((dz - ez) / (eye_rz * 1.05)) ** 2)
                if d_eye < 1.20:
                    if d_eye < 0.96:
                        socket = (1.0 - (d_eye / 0.96) ** 2)
                        target_y = eye_surf_y[side] + 0.009 * socket
                        if co.y < target_y:
                            co.y = target_y
                    else:
                        # Subtle smooth eyelid rim around the socket
                        rim = math.sin(((d_eye - 0.96) / 0.24) * math.pi)
                        co.y -= 0.0012 * rim

    mesh.calc_normals()


def decimate_for_realtime(obj, target_tris=4200):
    """
    Reduces ultra-dense voxel-remeshed cat geometry to an optimal real-time triangle count
    (~4,200 tris per part) while preserving sculpted ear cups, eye sockets, and paw grooves
    before analytical UV unwrapping runs.
    """
    curr_tris = len(obj.data.polygons) * 2
    if curr_tris <= target_tris:
        return obj
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    dec = obj.modifiers.new(name='RealtimeDecimate', type='DECIMATE')
    dec.decimate_type = 'COLLAPSE'
    dec.ratio = max(0.06, min(1.0, float(target_tris) / float(curr_tris)))
    bpy.ops.object.modifier_apply(modifier=dec.name)
    set_smooth(obj, None)
    obj.data.calc_normals()
    return obj


def unwrap_head_uvs(head_obj, head_center):
    """
    Maps the Option A Designer-Toy Chibi head onto the 2048x2048 Cat Coat Atlas,
    locked 1:1 to `head_metric_coords(U, V)` in `cat_textures.py`:
      - Front of head/face/ears (`cy - hy < 0.018`) -> `u = 0.25 + (dx / 0.195) * 0.22`
      - Back of head/neck/ears (`cy - hy >= 0.018`) -> `u = 0.75 + (dx / 0.195) * 0.22`
      - Vertical `v = 0.74 + ((dz - 0.025) / 0.185) * 0.22`
    """
    decimate_for_realtime(head_obj, target_tris=4600)
    hx, hy, hz = head_center
    mesh = head_obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name='UVMap')
    uv_layer = mesh.uv_layers.active.data

    for poly in mesh.polygons:
        cy = sum(mesh.vertices[vi].co.y for vi in poly.vertices) / len(poly.vertices)
        u_center = 0.25 if (cy - hy) < 0.018 else 0.75
        for loop_idx in poly.loop_indices:
            v_idx = mesh.loops[loop_idx].vertex_index
            co = mesh.vertices[v_idx].co
            dx = max(-1.0, min(1.0, (co.x - hx) / 0.195))
            dz = max(-1.0, min(1.0, ((co.z - hz) - 0.025) / 0.185))
            u = max(0.02, min(0.98, u_center + dx * 0.22))
            v = max(0.51, min(0.98, 0.74 + dz * 0.22))
            uv_layer[loop_idx].uv = (u, v)


def unwrap_body_uvs(body_obj, posture='sitting'):
    """
    Maps the remeshed chibi feline body (in exact cat-space where paws are at z=0.0) onto Region C:
      - `u` in [0.04, 0.80] (`u = 0.42` is dead-center front chest/belly)
      - `v` in [0.03, 0.46] (`v < 0.11` is paws/socks; `v in [0.20, 0.44]` is chest/dorsal back)
    """
    decimate_for_realtime(body_obj, target_tris=3800)
    mesh = body_obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name='UVMap')
    uv_layer = mesh.uv_layers.active.data

    zs = [v.co.z for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    z_min, z_max = min(zs), max(zs)
    y_min, y_max = min(ys), max(ys)
    y_span = max(1e-4, y_max - y_min)

    for poly in mesh.polygons:
        p_center = sum((mesh.vertices[vi].co for vi in poly.vertices), Vector((0.0, 0.0, 0.0))) / len(poly.vertices)
        dorsal_sign = 1.0 if p_center.x >= 0.0 else -1.0

        for loop_idx in poly.loop_indices:
            v_idx = mesh.loops[loop_idx].vertex_index
            co = mesh.vertices[v_idx].co

            ang = math.atan2(co.x, -co.y)
            if p_center.y > 0.02 and abs(co.x) < 0.025:
                ang = abs(ang) * dorsal_sign
            u = 0.42 + (ang / math.pi) * 0.36
            u = max(0.03, min(0.81, u))

            if co.z < 0.042:
                s_norm = max(0.0, co.z / 0.042) * 0.18
            else:
                if posture in ('sitting', 'walking'):
                    z_frac = (co.z - 0.042) / max(1e-4, z_max - 0.042)
                    s_norm = 0.18 + 0.82 * max(0.0, min(1.0, z_frac))
                elif posture == 'curled':
                    curl_angle = math.atan2(co.y + 0.03, co.x + 0.04)
                    c_frac = (curl_angle + 1.85) / 3.70
                    s_norm = 0.18 + 0.82 * max(0.0, min(1.0, c_frac))
                else:
                    y_frac = 1.0 - ((co.y - y_min) / y_span)
                    s_norm = 0.18 + 0.82 * max(0.0, min(1.0, y_frac))

            v = max(0.03, min(0.46, 0.03 + s_norm * 0.43))
            uv_layer[loop_idx].uv = (u, v)


def create_designer_toy_eyeball(name, loc, rx, ry, rz, rot, eye_mat):
    """
    Creates a large, smooth, glossy Pop Mart / Pixar designer-toy eyeball sphere
    mapped cleanly onto `cat_eye_*.png` with huge dark pupils and twin white catchlights.
    """
    eye = create_sphere(
        name,
        location=loc,
        radius=1.0,
        scale=(rx, ry, rz),
        rotation=rot,
        segments=32,
        rings=24,
        material=eye_mat,
    )
    mesh = eye.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name='UVMap')
    uv_layer = mesh.uv_layers.active.data

    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            v_idx = mesh.loops[loop_idx].vertex_index
            co = mesh.vertices[v_idx].co
            u = 0.5 + (co.x / (rx * 0.96)) * 0.46
            v = 0.5 + (co.z / (rz * 0.96)) * 0.46
            uv_layer[loop_idx].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v)))

    bake_to_cat_space(eye)
    return eye


def create_3d_curve_tube(name, pts_3d, radii, bevel_depth, mat):
    """Helper to build a smooth, capped 3D curve tube (for `:3` smile & happy `︵` closed eyes)."""
    curve_data = bpy.data.curves.new(name=f"{name}_Curve", type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.resolution_u = 16
    curve_data.bevel_depth = bevel_depth
    curve_data.bevel_resolution = 6
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new(type='NURBS')
    spline.points.add(len(pts_3d) - 1)
    for i, (pt, rad) in enumerate(zip(pts_3d, radii)):
        spline.points[i].co = (pt[0], pt[1], pt[2], 1.0)
        spline.points[i].radius = rad
    spline.use_endpoint_u = True
    spline.order_u = min(4, len(pts_3d))

    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target='MESH')
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name='UVMap')
    mesh.materials.append(mat)
    bake_to_cat_space(obj)
    set_smooth(obj, None)
    return obj


def create_pink_button_nose_and_smile(cat_name, head_organic, head_center, nose_mat, dark_mat):
    """
    Creates the signature Option A Designer-Toy 3D pastel-pink rounded-triangle button nose
    and 3D sculpted dark-brown `:3` (`w`) cat smile flush on the front of the remeshed head!
    """
    hx, hy, hz = head_center
    nose_z = hz - 0.020
    nose_y = sample_front_surface_y(head_organic, hx, nose_z, hy, search_r=0.018) - 0.0028

    # 1. 3D Pastel-Pink Rounded-Triangle Button Nose
    nose = create_sphere(
        f"{cat_name}_PinkNose",
        location=(hx, nose_y, nose_z),
        radius=1.0,
        scale=(0.0155, 0.0095, 0.0115),
        segments=24,
        rings=16,
        material=nose_mat,
    )
    # Taper bottom half of nose sphere into a cute soft inverted triangle
    for v in nose.data.vertices:
        dz = v.co.z
        if dz < 0.0:
            taper = max(0.35, 1.0 + (dz / 0.0115) * 0.58)
            v.co.x *= taper
        else:
            v.co.z *= 0.82
    nose.data.calc_normals()
    if not nose.data.uv_layers:
        nose.data.uv_layers.new(name='UVMap')
    bake_to_cat_space(nose)

    # 2. 3D Sculpted `:3` (`w`) Cat Smile directly beneath the nose
    smile_objs = []
    for side in (-1.0, 1.0):
        raw_xz = [
            (hx, nose_z - 0.006),
            (hx + side * 0.008, nose_z - 0.015),
            (hx + side * 0.016, nose_z - 0.017),
            (hx + side * 0.024, nose_z - 0.012),
            (hx + side * 0.029, nose_z - 0.005),
        ]
        pts_3d = []
        for px, pz in raw_xz:
            sy = sample_front_surface_y(head_organic, px, pz, hy, search_r=0.018) - 0.0020
            pts_3d.append((px, sy, pz))
        radii = [0.75, 0.95, 1.0, 0.90, 0.45]
        arc_obj = create_3d_curve_tube(
            f"{cat_name}_SmileArc_{side}",
            pts_3d=pts_3d,
            radii=radii,
            bevel_depth=0.0038,
            mat=dark_mat,
        )
        smile_objs.append(arc_obj)

    return [nose] + smile_objs


def create_happy_closed_eye_arches(cat_name, head_organic, head_center, dark_mat):
    """
    Creates the happy upward-curving crescent closed eye arches (`︵` / `^ ^`) for sleeping
    cats (#3 Earl Grey & #4 Chai), matching the 3rd cat in Option A!
    """
    hx, hy, hz = head_center
    eye_objs = []
    for side in (-1.0, 1.0):
        cx = hx + side * 0.062
        cz = hz - 0.008
        raw_xz = [
            (cx - side * 0.027, cz - 0.006),
            (cx - side * 0.014, cz + 0.006),
            (cx, cz + 0.010),
            (cx + side * 0.014, cz + 0.005),
            (cx + side * 0.027, cz - 0.008),
        ]
        pts_3d = []
        for px, pz in raw_xz:
            sy = sample_front_surface_y(head_organic, px, pz, hy, search_r=0.020) - 0.0024
            pts_3d.append((px, sy, pz))
        radii = [0.30, 0.88, 1.05, 0.88, 0.30]
        arc_obj = create_3d_curve_tube(
            f"{cat_name}_HappyClosedEye_{side}",
            pts_3d=pts_3d,
            radii=radii,
            bevel_depth=0.0045,
            mat=dark_mat,
        )
        eye_objs.append(arc_obj)
    return eye_objs


def create_cat_head(cat_name, head_center, head_rot, mats, cfg):
    """
    Constructs an Option A Designer-Toy / Pop Mart / Pixar Chibi feline head:
      - Wide, bottom-heavy mochi/peanut head (`rx ~ 0.175, ry ~ 0.145, rz ~ 0.138`) with plump lower cheeks
        and a smooth rounded front dome (ZERO protruding dog snout!).
      - Thick rounded triangular ears with sculpted concave pastel-pink inner ear cups.
      - Low-set kawaii facial layout (`z in [-0.036, +0.005]`):
        * Large glossy 3D designer-toy eyes (or smaller oval button eyes on Marmalade, or happy `︵` closed eye arches on Earl Grey & Chai)
        * 3D pastel-pink rounded-triangle button nose
        * 3D sculpted `:3` (`w`) cat smile
    """
    hx, hy, hz = head_center
    coat_mat = mats[cfg['coat_mat']]
    eye_mat = mats[cfg['eye_mat']]
    nose_mat = mats['cat_pink_nose']
    dark_mat = mats['cat_dark_feature']
    cheek_mult = cfg.get('cheek_mult', 1.0)
    eyes_closed = cfg.get('eyes_closed', False)
    button_eyes = cfg.get('button_eyes', False)

    eye_rx = 0.021 if button_eyes else 0.032
    eye_ry = 0.015 if button_eyes else 0.018
    eye_rz = 0.023 if button_eyes else 0.034
    eye_x_off = 0.058 if button_eyes else 0.062

    parts = []

    # 1. Wide, smooth chibi mochi cranium dome
    parts.append(create_sphere(
        f"{cat_name}_Cranium",
        location=(hx, hy, hz + 0.008),
        radius=0.142,
        scale=(1.22 * cheek_mult, 1.02, 0.96),
        segments=36,
        rings=28,
        material=coat_mat,
    ))
    # 2. Plump, bottom-heavy mochi cheeks / jowls (`z < 0` swollen smoothly outward)
    for side in (-1.0, 1.0):
        parts.append(create_sphere(
            f"{cat_name}_Cheek_{side}",
            location=(hx + side * 0.068 * cheek_mult, hy - 0.014, hz - 0.026),
            radius=0.104,
            scale=(1.16 * cheek_mult, 1.04, 0.84),
            segments=32,
            rings=24,
            material=coat_mat,
        ))
    # 3. Smooth lower front face bridge (creates a continuous gentle dome with zero snout protrusion)
    parts.append(create_sphere(
        f"{cat_name}_FrontDome",
        location=(hx, hy - 0.024, hz - 0.020),
        radius=0.122,
        scale=(1.16 * cheek_mult, 1.00, 0.88),
        segments=32,
        rings=24,
        material=coat_mat,
    ))

    # 4. Thick, smooth rounded triangular ears on the upper outer corners of the head
    for side in (-1.0, 1.0):
        bpy.ops.mesh.primitive_cone_add(
            vertices=32,
            radius1=0.062,
            radius2=0.018,
            depth=0.092,
            location=(hx + side * 0.110, hy - 0.004, hz + 0.112),
            rotation=(-0.05, side * 0.42, -side * 0.08),
        )
        ear = bpy.context.active_object
        ear.name = f"{cat_name}_Ear_{side}"
        ear.scale = (1.06, 0.68, 0.95)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        ear.data.materials.append(coat_mat)
        set_smooth(ear, None)
        parts.append(ear)

        # Rounded ear tip sphere + ear base blend sphere
        parts.append(create_sphere(
            f"{cat_name}_EarTip_{side}",
            location=(hx + side * 0.126, hy - 0.006, hz + 0.146),
            radius=0.018,
            scale=(1.0, 0.72, 0.90),
            segments=20,
            rings=14,
            material=coat_mat,
        ))
        parts.append(create_sphere(
            f"{cat_name}_EarBase_{side}",
            location=(hx + side * 0.095, hy, hz + 0.082),
            radius=0.052,
            scale=(1.0, 0.82, 0.82),
            segments=24,
            rings=16,
            material=coat_mat,
        ))

    head_organic = join_objects(parts, f"{cat_name}_HeadOrganic", pivot_location=None)
    apply_voxel_remesh_and_smooth(head_organic, voxel_size=0.0040, smooth_iters=22, smooth_factor=0.64)

    sculpt_chibi_head_details(
        head_organic,
        head_center,
        eyes_closed=eyes_closed,
        eye_rx=eye_rx,
        eye_rz=eye_rz,
        eye_x_off=eye_x_off,
    )
    unwrap_head_uvs(head_organic, head_center)

    head_children = [head_organic]
    if eyes_closed:
        closed_arcs = create_happy_closed_eye_arches(cat_name, head_organic, head_center, dark_mat)
        head_children.extend(closed_arcs)
    else:
        for side, tag in ((-1.0, "EyeL"), (1.0, "EyeR")):
            ex = hx + side * eye_x_off
            ez = hz - 0.008
            surf_y = sample_front_surface_y(head_organic, ex, ez, hy, search_r=0.018)
            ey = surf_y - 0.001
            eye_obj = create_designer_toy_eyeball(
                f"{cat_name}_{tag}",
                loc=(ex, ey, ez),
                rx=eye_rx,
                ry=eye_ry,
                rz=eye_rz,
                rot=(0.0, 0.0, side * 0.05),
                eye_mat=eye_mat,
            )
            head_children.append(eye_obj)

    nose_and_smile = create_pink_button_nose_and_smile(cat_name, head_organic, head_center, nose_mat, dark_mat)
    head_children.extend(nose_and_smile)

    neck_pivot = (hx, hy + 0.010, hz - 0.095)
    head_obj = join_objects(head_children, f"{cat_name}_Head", pivot_location=neck_pivot)
    set_smooth(head_obj, None)
    if head_rot != (0.0, 0.0, 0.0):
        head_obj.rotation_euler = head_rot
    return head_obj


def sculpt_paw_toe_grooves(body_obj, paw_centers):
    """
    Carves 2 cute vertical designer-toy toe-divider grooves into the front of each stubby paw,
    matching the 3-toed Pop Mart / Pixar paws in `cat_style_option_a_pixar_designer_toy_1792263588998.jpg`.
    """
    mesh = body_obj.data
    for v in mesh.vertices:
        co = v.co
        if co.z < 0.048:
            for (px, py, pz, yaw) in paw_centers:
                dx = co.x - px
                dy = co.y - py
                ca, sa = math.cos(yaw), math.sin(yaw)
                lx = dx * ca + dy * sa
                ly = -dx * sa + dy * ca
                # Front half of paw (`ly < -0.012`)
                if ly < -0.010 and abs(lx) < 0.036 and co.z < 0.042:
                    for gx in (-0.011, 0.011):
                        dg = abs(lx - gx)
                        if dg < 0.0055:
                            groove = (1.0 - (dg / 0.0055) ** 2)
                            front_w = max(0.0, min(1.0, (-0.010 - ly) / 0.024))
                            z_w = max(0.0, min(1.0, 1.0 - abs(co.z - 0.020) / 0.022))
                            indent = 0.0048 * groove * front_w * z_w
                            co.x += sa * indent
                            co.y += ca * indent
                            co.z -= 0.0015 * groove * front_w * z_w
    mesh.calc_normals()


def add_chibi_stubby_paw(parts, cat_name, tag, loc, paw_scale, coat_mat, yaw=0.0):
    """Adds a smooth, rounded designer-toy stubby paw pad."""
    px, py, pz = loc
    parts.append(create_sphere(
        f"{cat_name}_Paw_{tag}",
        location=(px, py, pz),
        radius=0.038,
        scale=paw_scale,
        rotation=(0.0, 0.0, yaw),
        segments=28,
        rings=20,
        material=coat_mat,
    ))


def create_cat_tail(cat_name, points, radii, mats, cfg):
    """
    Constructs a thick, smooth rounded designer-toy sausage tail with a hemispherical tip cap,
    UV-mapped onto the Tail strip (`u in [0.85, 0.97], v in [0.04, 0.46]`).
    """
    coat_mat = mats[cfg['coat_mat']]

    curve_data = bpy.data.curves.new(name=f"{cat_name}_TailCurve", type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.resolution_u = 24
    curve_data.bevel_depth = 1.0
    curve_data.bevel_resolution = 14
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new(type='NURBS')
    n_pts = len(points)
    spline.points.add(n_pts - 1)
    for i, (pt, rad) in enumerate(zip(points, radii)):
        spline.points[i].co = (pt[0], pt[1], pt[2], 1.0)
        spline.points[i].radius = rad
    spline.use_endpoint_u = True
    spline.order_u = min(4, n_pts)

    tail_curve_obj = bpy.data.objects.new(f"{cat_name}_TailCurveObj", curve_data)
    bpy.context.scene.collection.objects.link(tail_curve_obj)

    bpy.ops.object.select_all(action='DESELECT')
    tail_curve_obj.select_set(True)
    bpy.context.view_layer.objects.active = tail_curve_obj
    bpy.ops.object.convert(target='MESH')
    tail_curve_obj.data.materials.append(coat_mat)

    root_cap = create_sphere(
        f"{cat_name}_TailRootCap",
        location=points[0],
        radius=radii[0] * 0.98,
        segments=24,
        rings=18,
        material=coat_mat,
    )
    tip_cap = create_sphere(
        f"{cat_name}_TailTipCap",
        location=points[-1],
        radius=radii[-1] * 0.98,
        segments=24,
        rings=18,
        material=coat_mat,
    )

    tail_obj = join_objects([tail_curve_obj, root_cap, tip_cap], f"{cat_name}_Tail", pivot_location=None)
    apply_voxel_remesh_and_smooth(tail_obj, voxel_size=0.0055, smooth_iters=14, smooth_factor=0.60)
    decimate_for_realtime(tail_obj, target_tris=1200)

    mesh = tail_obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name='UVMap')
    uv_layer = mesh.uv_layers.active.data

    pts_vec = [Vector(p) for p in points]
    seg_lens = [max(1e-5, (pts_vec[i + 1] - pts_vec[i]).length) for i in range(n_pts - 1)]
    total_len = sum(seg_lens)
    cum_lens = [0.0]
    for sl in seg_lens:
        cum_lens.append(cum_lens[-1] + sl)

    def project_arc_t(co):
        best_d2 = 1e9
        best_t = 0.0
        for i in range(n_pts - 1):
            a = pts_vec[i]
            b = pts_vec[i + 1]
            ab = b - a
            ab_len2 = max(1e-8, ab.length_squared)
            frac = max(0.0, min(1.0, (co - a).dot(ab) / ab_len2))
            proj = a + ab * frac
            d2 = (co - proj).length_squared
            if d2 < best_d2:
                best_d2 = d2
                best_t = (cum_lens[i] + frac * seg_lens[i]) / total_len
        return best_t

    vert_ts = [project_arc_t(v.co) for v in mesh.vertices]
    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            v_idx = mesh.loops[loop_idx].vertex_index
            co = mesh.vertices[v_idx].co
            t = vert_ts[v_idx]
            u = 0.91 + max(-0.05, min(0.05, co.x * 0.25))
            v = 0.04 + t * 0.42
            uv_layer[loop_idx].uv = (u, v)

    set_pivot_origin(tail_obj, points[0])
    return tail_obj


def create_sitting_cat_body(cat_name, mats, cfg):
    """
    Option A Designer-Toy Chibi sitting body (`height ~ 0.21m` to shoulders, paired with a
    `~0.27m` chibi head at `z = 0.305` for the signature 1:1 Pop Mart / Pixar ratio):
      - Compact, chubby pear-shaped torso
      - Two short, stubby cylindrical front legs with rounded paws & 2 vertical toe grooves
      - Plump tucked rear haunches with side paws
    """
    coat_mat = mats[cfg['coat_mat']]
    plump = cfg.get('plump', 1.0)
    parts = []
    paw_centers = []

    # 1. Chubby pear-shaped lower belly & haunch base
    parts.append(create_sphere(
        f"{cat_name}_BellyBase",
        location=(0.0, 0.025, 0.092),
        radius=0.132 * plump,
        scale=(1.04, 1.04, 0.78),
        segments=32,
        rings=24,
        material=coat_mat,
    ))
    # 2. Compact mid-torso & chest bib
    parts.append(create_sphere(
        f"{cat_name}_TorsoMid",
        location=(0.0, -0.012, 0.158),
        radius=0.114 * plump,
        scale=(0.98, 0.94, 0.88),
        segments=32,
        rings=24,
        material=coat_mat,
    ))
    parts.append(create_sphere(
        f"{cat_name}_NeckCollar",
        location=(0.0, -0.020, 0.212),
        radius=0.088 * plump,
        scale=(0.95, 0.92, 0.75),
        segments=28,
        rings=20,
        material=coat_mat,
    ))

    # 3. Plump tucked rear haunches & cute side paws
    for side in (-1.0, 1.0):
        parts.append(create_sphere(
            f"{cat_name}_RearHaunch_{side}",
            location=(side * 0.088 * plump, 0.028, 0.076),
            radius=0.072 * plump,
            scale=(0.86, 1.08, 0.88),
            segments=28,
            rings=20,
            material=coat_mat,
        ))
        r_loc = (side * 0.098 * plump, -0.032, 0.022)
        add_chibi_stubby_paw(
            parts, cat_name, f"Rear_{side}",
            loc=r_loc,
            paw_scale=(0.88, 1.04, 0.58),
            coat_mat=coat_mat,
            yaw=-side * 0.15,
        )
        paw_centers.append((r_loc[0], r_loc[1], r_loc[2], -side * 0.15))

    # 4. Short, chubby vertical front legs & rounded paws with toe grooves
    for side in (-1.0, 1.0):
        parts.append(create_cylinder(
            f"{cat_name}_FrontLeg_{side}",
            location=(side * 0.052 * plump, -0.068, 0.088),
            radius=0.038,
            depth=0.130,
            rotation=(0.04, 0.0, -side * 0.04),
            material=coat_mat,
            bevel_width=0.010,
        ))
        f_loc = (side * 0.054 * plump, -0.082, 0.024)
        add_chibi_stubby_paw(
            parts, cat_name, f"Front_{side}",
            loc=f_loc,
            paw_scale=(0.96, 1.08, 0.62),
            coat_mat=coat_mat,
            yaw=0.0,
        )
        paw_centers.append((f_loc[0], f_loc[1], f_loc[2], 0.0))

    body_obj = join_objects(parts, f"{cat_name}_Body", pivot_location=None)
    apply_voxel_remesh_and_smooth(body_obj, voxel_size=0.0042, smooth_iters=18, smooth_factor=0.62)
    sculpt_paw_toe_grooves(body_obj, paw_centers)
    unwrap_body_uvs(body_obj, posture='sitting')

    if cfg.get('barista_apron', False):
        apron_mat = mats['boucle_terracotta']
        brass_mat = mats['brass']
        apron_parts = [
            # Cute curved barista apron front panel resting below the white tuxedo chest bib
            create_sphere(
                f"{cat_name}_ApronBib",
                location=(0.0, -0.104, 0.105),
                radius=1.0,
                scale=(0.058, 0.022, 0.046),
                rotation=(-0.18, 0.0, 0.0),
                segments=24,
                rings=16,
                material=apron_mat,
            ),
            # Waist tie band wrapping the sides
            create_cylinder(
                f"{cat_name}_ApronWaistBand",
                location=(0.0, -0.020, 0.132),
                radius=0.114,
                depth=0.016,
                vertices=32,
                scale=(1.02, 0.96, 1.0),
                material=apron_mat,
                bevel_width=0.004,
            ),
            # Gleaming brass barista pin on apron corner
            create_sphere(
                f"{cat_name}_ApronPin",
                location=(0.026, -0.122, 0.128),
                radius=0.009,
                segments=14,
                rings=10,
                material=brass_mat,
            ),
        ]
        for ap in apron_parts:
            bake_to_cat_space(ap)
        body_obj = join_objects([body_obj] + apron_parts, f"{cat_name}_Body", pivot_location=None)

    set_pivot_origin(body_obj, (0.0, 0.0, 0.12))
    return body_obj


def create_curled_sleeping_cat_body(cat_name, mats, cfg):
    """
    Option A 3rd Cat (Siamese in Donut Bed & Earl Grey on Right Cat Tree):
      - Smooth, plump body curving behind and to the right of the head
      - Two cute stubby front paws tucked side-by-side right under the chin (`y = -0.115, z = 0.025`)
      - Big chibi head rests right on top of the front paws facing the camera!
    """
    coat_mat = mats[cfg['coat_mat']]
    parts = []
    paw_centers = []

    parts.append(create_sphere(
        f"{cat_name}_SleepShoulder",
        location=(-0.020, -0.035, 0.086),
        radius=0.116,
        scale=(1.04, 1.00, 0.72),
        segments=32,
        rings=24,
        material=coat_mat,
    ))
    parts.append(create_sphere(
        f"{cat_name}_SleepBackMain",
        location=(0.055, 0.032, 0.092),
        radius=0.136,
        scale=(1.04, 1.12, 0.70),
        rotation=(0.0, 0.0, -0.25),
        segments=32,
        rings=24,
        material=coat_mat,
    ))
    parts.append(create_sphere(
        f"{cat_name}_SleepRump",
        location=(0.072, 0.092, 0.086),
        radius=0.120,
        scale=(1.04, 0.98, 0.68),
        segments=28,
        rings=20,
        material=coat_mat,
    ))

    # Two cute stubby front paws tucked right under the chin (Option A 3rd cat!)
    for tag, px, py, yaw in [("SleepPaw_L", -0.068, -0.112, 0.12), ("SleepPaw_R", -0.002, -0.116, -0.08)]:
        add_chibi_stubby_paw(
            parts, cat_name, tag,
            loc=(px, py, 0.025),
            paw_scale=(0.94, 1.08, 0.60),
            coat_mat=coat_mat,
            yaw=yaw,
        )
        paw_centers.append((px, py, 0.025, yaw))

    body_obj = join_objects(parts, f"{cat_name}_Body", pivot_location=None)
    apply_voxel_remesh_and_smooth(body_obj, voxel_size=0.0042, smooth_iters=18, smooth_factor=0.62)
    sculpt_paw_toe_grooves(body_obj, paw_centers)
    unwrap_body_uvs(body_obj, posture='curled')
    set_pivot_origin(body_obj, (0.0, 0.0, 0.08))
    return body_obj


def create_walking_cat_body(cat_name, mats, cfg):
    """
    Option A Designer-Toy Chibi walking body (used by Cat 6 Nutmeg Tortoiseshell):
      - Plump rounded pill torso with 4 cute stubby cylindrical legs in a mid-walk stride.
    """
    coat_mat = mats[cfg['coat_mat']]
    parts = []
    paw_centers = []

    parts.append(create_sphere(
        f"{cat_name}_WalkTorsoFront",
        location=(0.0, -0.048, 0.142),
        radius=0.112,
        scale=(0.94, 1.15, 0.84),
        segments=32,
        rings=24,
        material=coat_mat,
    ))
    parts.append(create_sphere(
        f"{cat_name}_WalkTorsoRear",
        location=(0.0, 0.058, 0.142),
        radius=0.110,
        scale=(0.94, 1.12, 0.84),
        segments=32,
        rings=24,
        material=coat_mat,
    ))

    leg_configs = [
        ('FL', -0.052, -0.088, -0.16),
        ('FR',  0.052, -0.062,  0.12),
        ('BL', -0.052,  0.068,  0.14),
        ('BR',  0.052,  0.095, -0.16),
    ]
    for lname, lx, ly, rot_x in leg_configs:
        parts.append(create_cylinder(
            f"{cat_name}_StubLeg_{lname}",
            location=(lx, ly, 0.075),
            radius=0.036,
            depth=0.115,
            rotation=(rot_x, 0.0, 0.0),
            material=coat_mat,
            bevel_width=0.010,
        ))
        paw_y = ly - math.sin(rot_x) * 0.045 - 0.008
        add_chibi_stubby_paw(
            parts, cat_name, lname,
            loc=(lx, paw_y, 0.023),
            paw_scale=(0.92, 1.06, 0.60),
            coat_mat=coat_mat,
            yaw=0.0,
        )
        paw_centers.append((lx, paw_y, 0.023, 0.0))

    body_obj = join_objects(parts, f"{cat_name}_Body", pivot_location=None)
    apply_voxel_remesh_and_smooth(body_obj, voxel_size=0.0042, smooth_iters=18, smooth_factor=0.62)
    sculpt_paw_toe_grooves(body_obj, paw_centers)
    unwrap_body_uvs(body_obj, posture='walking')
    set_pivot_origin(body_obj, (0.0, 0.0, 0.12))
    return body_obj


def create_lounging_cat_body(cat_name, mats, cfg):
    """
    Option A Designer-Toy Chibi lounging body (used by Cat 7 Yuzu Orange-and-White on Daybed Sofa):
      - Plump, smooth chibi body with two stubby white front paws resting forward on the cushion.
    """
    coat_mat = mats[cfg['coat_mat']]
    parts = []
    paw_centers = []

    parts.append(create_sphere(
        f"{cat_name}_LoungeBelly",
        location=(0.0, 0.020, 0.092),
        radius=0.138,
        scale=(1.04, 1.22, 0.70),
        segments=32,
        rings=24,
        material=coat_mat,
    ))
    parts.append(create_sphere(
        f"{cat_name}_LoungeChest",
        location=(0.0, -0.072, 0.112),
        radius=0.114,
        scale=(1.04, 0.96, 0.80),
        segments=32,
        rings=24,
        material=coat_mat,
    ))
    parts.append(create_sphere(
        f"{cat_name}_LoungeRump",
        location=(0.020, 0.105, 0.090),
        radius=0.118,
        scale=(1.02, 1.04, 0.72),
        segments=28,
        rings=20,
        material=coat_mat,
    ))
    for side in (-1.0, 1.0):
        parts.append(create_cylinder(
            f"{cat_name}_LoungeFrontLeg_{side}",
            location=(side * 0.052, -0.125, 0.040),
            radius=0.035,
            depth=0.110,
            rotation=(1.32, 0.0, side * 0.06),
            material=coat_mat,
            bevel_width=0.010,
        ))
        f_loc = (side * 0.055, -0.172, 0.025)
        add_chibi_stubby_paw(
            parts, cat_name, f"LoungeFront_{side}",
            loc=f_loc,
            paw_scale=(0.94, 1.08, 0.60),
            coat_mat=coat_mat,
            yaw=0.0,
        )
        paw_centers.append((f_loc[0], f_loc[1], f_loc[2], 0.0))

    body_obj = join_objects(parts, f"{cat_name}_Body", pivot_location=None)
    apply_voxel_remesh_and_smooth(body_obj, voxel_size=0.0042, smooth_iters=18, smooth_factor=0.62)
    sculpt_paw_toe_grooves(body_obj, paw_centers)
    unwrap_body_uvs(body_obj, posture='lounging')
    set_pivot_origin(body_obj, (0.0, 0.0, 0.09))
    return body_obj


def assemble_cat(cat_name, world_loc, yaw_deg, scale_xyz, body_fn, head_loc, head_rot, tail_pts, tail_radii, mats, cfg):
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0.0, 0.0, 0.0))
    parent = bpy.context.active_object
    parent.name = cat_name

    body_obj = body_fn(cat_name, mats, cfg)
    head_obj = create_cat_head(cat_name, head_loc, head_rot, mats, cfg)
    tail_obj = create_cat_tail(cat_name, tail_pts, tail_radii, mats, cfg)

    for child in (body_obj, head_obj, tail_obj):
        child.parent = parent

    parent.location = world_loc
    parent.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    parent.scale = scale_xyz
    return parent


def build_all_cats(mats):
    # ==========================================================================
    # CAT 1: Cat_1_Mochi_Tuxedo (Option A 1st Cat on front-left U-counter)
    # ==========================================================================
    assemble_cat(
        cat_name='Cat_1_Mochi_Tuxedo',
        world_loc=(-4.95, -2.35, 0.928),
        yaw_deg=32.0,
        scale_xyz=(1.22, 1.22, 1.22),
        body_fn=create_sitting_cat_body,
        head_loc=(0.0, -0.022, 0.305),
        head_rot=(-0.10, 0.0, -0.10),
        tail_pts=[
            (0.0, 0.12, 0.048),
            (-0.10, 0.14, 0.042),
            (-0.17, 0.06, 0.038),
            (-0.18, -0.03, 0.036),
        ],
        tail_radii=[0.034, 0.035, 0.036, 0.036],
        mats=mats,
        cfg={
            'coat_mat': 'cat_1_mochi',
            'eye_mat': 'cat_eye_amber',
            'plump': 1.00,
            'cheek_mult': 1.02,
            'barista_apron': True,
        },
    )

    # ==========================================================================
    # CAT 2: Cat_2_Marmalade_Ginger (Option A 2nd Cat on top of Left Cat Tree)
    # ==========================================================================
    assemble_cat(
        cat_name='Cat_2_Marmalade_Ginger',
        world_loc=(-1.15, 2.97, 2.145),
        yaw_deg=12.0,
        scale_xyz=(1.26, 1.26, 1.24),
        body_fn=create_sitting_cat_body,
        head_loc=(0.0, -0.022, 0.305),
        head_rot=(-0.06, 0.0, -0.06),
        tail_pts=[
            (0.0, 0.13, 0.048),
            (-0.12, 0.12, 0.042),
            (-0.19, 0.03, 0.038),
            (-0.20, -0.05, 0.036),
        ],
        tail_radii=[0.035, 0.036, 0.037, 0.037],
        mats=mats,
        cfg={
            'coat_mat': 'cat_2_marmalade',
            'eye_mat': 'cat_eye_button',
            'button_eyes': True,
            'plump': 1.06,
            'cheek_mult': 1.06,
        },
    )

    # ==========================================================================
    # CAT 3: Cat_3_EarlGrey_Tabby (Curled sleeping chibi cat with happy `︵` eyes on Right Cat Tree)
    # ==========================================================================
    assemble_cat(
        cat_name='Cat_3_EarlGrey_Tabby',
        world_loc=(2.72, 2.97, 1.695),
        yaw_deg=-8.0,
        scale_xyz=(1.28, 1.28, 1.24),
        body_fn=create_curled_sleeping_cat_body,
        head_loc=(-0.036, -0.068, 0.162),
        head_rot=(0.04, 0.12, 0.08),
        tail_pts=[
            (0.10, 0.11, 0.048),
            (0.16, 0.03, 0.042),
            (0.14, -0.06, 0.038),
            (0.08, -0.10, 0.036),
        ],
        tail_radii=[0.032, 0.034, 0.034, 0.033],
        mats=mats,
        cfg={
            'coat_mat': 'cat_3_earlgrey',
            'eye_mat': 'cat_eye_green',
            'eyes_closed': True,
            'cheek_mult': 1.04,
        },
    )

    # ==========================================================================
    # CAT 4: Cat_4_Chai_Siamese (Option A 3rd Cat: Sleeping Siamese with happy `︵` eyes in Donut Bed)
    # ==========================================================================
    assemble_cat(
        cat_name='Cat_4_Chai_Siamese',
        world_loc=(4.28, 1.29, 0.268),
        yaw_deg=-14.0,
        scale_xyz=(1.26, 1.26, 1.24),
        body_fn=create_curled_sleeping_cat_body,
        head_loc=(-0.036, -0.068, 0.162),
        head_rot=(0.04, 0.12, 0.08),
        tail_pts=[
            (0.10, 0.11, 0.048),
            (0.16, 0.03, 0.042),
            (0.14, -0.06, 0.038),
            (0.08, -0.10, 0.036),
        ],
        tail_radii=[0.032, 0.034, 0.034, 0.033],
        mats=mats,
        cfg={
            'coat_mat': 'cat_4_chai',
            'eye_mat': 'cat_eye_blue',
            'eyes_closed': True,
            'cheek_mult': 1.02,
        },
    )

    # ==========================================================================
    # CAT 5: Cat_5_Biscuit_Calico (Option A 4th Cat sitting by Table 1)
    # ==========================================================================
    assemble_cat(
        cat_name='Cat_5_Biscuit_Calico',
        world_loc=(-1.62, 0.78, 0.0),
        yaw_deg=28.0,
        scale_xyz=(1.24, 1.24, 1.22),
        body_fn=create_sitting_cat_body,
        head_loc=(0.0, -0.022, 0.305),
        head_rot=(-0.14, 0.0, -0.08),
        tail_pts=[
            (0.0, 0.12, 0.048),
            (0.10, 0.13, 0.042),
            (0.16, 0.04, 0.038),
            (0.15, -0.04, 0.036),
        ],
        tail_radii=[0.034, 0.035, 0.036, 0.036],
        mats=mats,
        cfg={
            'coat_mat': 'cat_5_biscuit',
            'eye_mat': 'cat_eye_amber',
            'plump': 1.02,
            'cheek_mult': 1.04,
        },
    )

    # ==========================================================================
    # CAT 6: Cat_6_Nutmeg_Tortie (Chubby designer-toy walking cat between Table 1 & Table 2)
    # ==========================================================================
    assemble_cat(
        cat_name='Cat_6_Nutmeg_Tortie',
        world_loc=(1.32, -0.64, 0.0),
        yaw_deg=-22.0,
        scale_xyz=(1.22, 1.22, 1.22),
        body_fn=create_walking_cat_body,
        head_loc=(0.0, -0.105, 0.255),
        head_rot=(-0.08, 0.0, 0.14),
        tail_pts=[
            (0.0, 0.12, 0.155),
            (0.0, 0.17, 0.245),
            (0.01, 0.19, 0.325),
            (0.02, 0.16, 0.365),
        ],
        tail_radii=[0.032, 0.033, 0.034, 0.034],
        mats=mats,
        cfg={
            'coat_mat': 'cat_6_nutmeg',
            'eye_mat': 'cat_eye_amber',
            'cheek_mult': 1.00,
        },
    )

    # ==========================================================================
    # CAT 7: Cat_7_Yuzu_OrangeWhite (Chubby designer-toy bicolor lounging on Daybed Sofa)
    # ==========================================================================
    assemble_cat(
        cat_name='Cat_7_Yuzu_OrangeWhite',
        world_loc=(4.82, -0.16, 0.48),
        yaw_deg=-52.0,
        scale_xyz=(1.24, 1.24, 1.22),
        body_fn=create_lounging_cat_body,
        head_loc=(0.0, -0.105, 0.215),
        head_rot=(-0.08, 0.0, 0.32),
        tail_pts=[
            (0.04, 0.14, 0.055),
            (0.14, 0.18, 0.048),
            (0.20, 0.09, 0.042),
            (0.18, -0.01, 0.038),
        ],
        tail_radii=[0.036, 0.038, 0.038, 0.036],
        mats=mats,
        cfg={
            'coat_mat': 'cat_7_yuzu',
            'eye_mat': 'cat_eye_amber',
            'cheek_mult': 1.05,
        },
    )

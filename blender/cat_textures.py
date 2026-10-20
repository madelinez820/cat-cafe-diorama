import os
import shutil
import numpy as np
from PIL import Image, ImageFilter

WORKSPACE_ROOT = "/Users/maddyz/.gemini/antigravity/scratch/cat-cafe-diorama"
TEXTURES_DIR = os.path.join(WORKSPACE_ROOT, "textures")
PUBLIC_TEXTURES_DIR = os.path.join(WORKSPACE_ROOT, "public", "textures")


def rgb(hex_str):
    h = hex_str.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32)


def make_coordinate_grids(size=2048):
    u = np.linspace(0.0, 1.0, size, dtype=np.float32)
    # Image row 0 is top (v = 1.0), row size-1 is bottom (v = 0.0)
    v = np.linspace(1.0, 0.0, size, dtype=np.float32)
    U, V = np.meshgrid(u, v)
    return U, V


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / np.maximum(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def soft_mask(dist, radius=1.0, aa=0.04):
    """Anti-aliased smooth mask: 1.0 inside `radius - aa`, 0.0 outside `radius + aa`."""
    return 1.0 - smoothstep(radius - aa, radius + aa, dist)


def pill_sdf(x, y, cx, cy, half_w, half_h, angle=0.0):
    """Signed distance to a rotated capsule/pill centered at (cx, cy)."""
    dx = x - cx
    dy = y - cy
    if angle != 0.0:
        ca, sa = np.cos(angle), np.sin(angle)
        rx = dx * ca + dy * sa
        ry = -dx * sa + dy * ca
    else:
        rx, ry = dx, dy
    if half_h >= half_w:
        seg = max(0.0, half_h - half_w)
        qy = np.abs(ry) - seg
        qx = np.abs(rx)
        r = half_w
    else:
        seg = max(0.0, half_w - half_h)
        qx = np.abs(rx) - seg
        qy = np.abs(ry)
        r = half_h
    return np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2) - r


def lerp_rgb(a, b, t):
    if b.ndim == 1:
        b = b[None, None, :]
    t3 = np.clip(t, 0.0, 1.0)[:, :, None]
    return a * (1.0 - t3) + b * t3


def head_metric_coords(U, V):
    """
    Converts front-head UV island (`U < 0.50, V > 0.50`) into exact cat-space metric
    offsets `(DX, DZ)` in meters relative to `head_center`, matching `unwrap_head_uvs` in `cats.py`:
      u = 0.25 + (dx / 0.195) * 0.22
      v = 0.74 + ((dz - 0.025) / 0.185) * 0.22
    """
    DX = ((U - 0.25) / 0.22) * 0.195
    DZ = ((V - 0.74) / 0.22) * 0.185 + 0.025
    front_mask = ((U < 0.50) & (V > 0.50)).astype(np.float32)
    return DX, DZ, front_mask


def paint_designer_toy_ears_and_blush(
    canvas,
    U,
    V,
    inner_ear_hex="#EAA09C",
    blush_hex="#F49298",
    blush_strength=0.26,
):
    """
    Paints:
      1. Smooth, crisp rounded-triangle pastel-pink inner ear conches aligned 1:1 with the
         3D sculpted concave ear cups at `dx = +/-0.114, dz = +0.114`, tilted outward `+/-0.42 rad`.
      2. Soft airbrushed rosy cheek blushes on the lower cheeks (`dx = +/-0.104, dz = -0.028`).
    """
    DX, DZ, front_mask = head_metric_coords(U, V)
    inner_ear_col = rgb(inner_ear_hex)
    blush_col = rgb(blush_hex)

    # 1. Left & Right Pastel-Pink Inner Ear Triangles
    for side in (-1.0, 1.0):
        ear_cx = side * 0.114
        ear_cz = 0.114
        ang = side * 0.42
        ca, sa = np.cos(ang), np.sin(ang)
        ex = (DX - ear_cx) * ca - (DZ - ear_cz) * sa
        ez = (DX - ear_cx) * sa + (DZ - ear_cz) * ca
        # Rounded triangle: wider at bottom (ez = -0.028), tapering smoothly to rounded apex (ez = +0.036)
        t_height = np.clip((ez + 0.030) / 0.068, 0.0, 1.0)
        half_w = 0.028 * (1.0 - 0.72 * (t_height ** 1.15))
        d_horiz = np.abs(ex) / np.maximum(0.004, half_w)
        d_vert = np.abs(ez - 0.002) / 0.033
        d_tri = np.maximum(d_horiz, d_vert)
        # Round corners
        d_ear = np.sqrt((ex / np.maximum(0.005, half_w)) ** 2 * 0.65 + ((ez - 0.001) / 0.033) ** 2 * 0.65)
        d_comb = 0.55 * d_tri + 0.45 * d_ear
        ear_m = soft_mask(d_comb, radius=0.92, aa=0.08) * front_mask
        # Subtle warm deeper pink shading inside the base of the ear cup
        ear_shade = np.clip(inner_ear_col * (0.92 + 0.10 * t_height[:, :, None]), 0, 255)
        canvas = lerp_rgb(canvas, ear_shade, ear_m)

    # 2. Soft Airbrushed Rosy Cheek Blushes (below outer corners of the eyes)
    for side in (-1.0, 1.0):
        bx = side * 0.102
        bz = -0.026
        bd = np.sqrt(((DX - bx) / 0.032) ** 2 + ((DZ - bz) / 0.020) ** 2)
        blush_m = soft_mask(bd, radius=0.75, aa=0.55) * front_mask
        canvas = lerp_rgb(canvas, blush_col, blush_m * blush_strength)

    return canvas


def generate_designer_toy_eye(
    iris_outer_hex="#5A341C",
    iris_inner_hex="#8C5630",
    rim_hex="#F7EFE4",
    pupil_radius=0.75,
    button_style=False,
    size=512,
):
    """
    Generates a glossy Pop Mart / Pixar designer-toy eye texture (`512x512`):
      - `button_style=False` (Mochi, Biscuit, Nutmeg, Yuzu):
        Delicate warm cream outer rim (`r > 0.90`) -> rich warm iris ring (`r in [0.75, 0.90]`)
        -> huge glossy dark espresso pupil (`r < 0.75`) -> large crisp upper-left white
        circular catchlight + small lower-right catchlight.
      - `button_style=True` (Marmalade):
        Deep glossy dark chocolate-amber oval button eye with a warm lower-iris crescent
        and a bright crisp upper-left white catchlight dot.
    """
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    nx = (x / (size - 1)) * 2.0 - 1.0
    ny = (y / (size - 1)) * 2.0 - 1.0
    r = np.sqrt(nx * nx + ny * ny)

    pupil_col = rgb("#120906")
    iris_out = rgb(iris_outer_hex)
    iris_in = rgb(iris_inner_hex)
    rim_col = rgb(rim_hex)

    canvas = np.zeros((size, size, 3), dtype=np.float32)

    if button_style:
        # Solid glossy dark espresso-chocolate button eye with warm amber lower glow
        canvas[:, :] = rgb("#221008")[None, None, :]
        lower_glow = np.clip((ny - 0.08) / 0.65, 0.0, 1.0) * soft_mask(r, radius=0.82, aa=0.15)
        canvas = lerp_rgb(canvas, rgb("#5E2E14"), lower_glow * 0.65)
        canvas = lerp_rgb(canvas, pupil_col, soft_mask(r, radius=0.56, aa=0.18) * 0.88)
        # Crisp bright white upper-left catchlight dot
        d_hl1 = np.sqrt((nx + 0.25) ** 2 + (ny + 0.26) ** 2)
        hl1_m = soft_mask(d_hl1, radius=0.22, aa=0.025)
        canvas = lerp_rgb(canvas, rgb("#FFFFFF"), hl1_m)
        # Tiny secondary lower-right catchlight dot
        d_hl2 = np.sqrt((nx - 0.26) ** 2 + (ny - 0.26) ** 2)
        hl2_m = soft_mask(d_hl2, radius=0.070, aa=0.020)
        canvas = lerp_rgb(canvas, rgb("#FFFFFF"), hl2_m * 0.85)
    else:
        # 1. Delicate warm cream outer sclera/eyelid rim (r > 0.90)
        canvas[:, :] = rim_col[None, None, :]
        border_m = soft_mask(r, radius=0.93, aa=0.025)
        canvas = lerp_rgb(canvas, rgb("#C8A888"), border_m)

        # 2. Rich warm iris ring (r < 0.90)
        iris_m = soft_mask(r, radius=0.90, aa=0.025)
        iris_t = np.clip((0.90 - r) / np.maximum(1e-4, 0.90 - pupil_radius), 0.0, 1.0)
        crescent = np.clip((ny + 0.15) * 0.65, 0.0, 1.0)
        iris_grad = iris_out[None, None, :] * (1.0 - 0.58 * crescent[:, :, None]) + iris_in[None, None, :] * (0.58 * crescent[:, :, None])
        iris_grad = iris_grad * (0.86 + 0.22 * iris_t[:, :, None])
        canvas = lerp_rgb(canvas, iris_grad, iris_m)

        # 3. Huge glossy dark espresso pupil (r < pupil_radius = 0.75)
        pupil_m = soft_mask(r, radius=pupil_radius, aa=0.025)
        canvas = lerp_rgb(canvas, pupil_col, pupil_m)

        # 4. Large crisp pure-white upper-left catchlight + small lower-right catchlight
        d_hl1 = np.sqrt((nx + 0.24) ** 2 + (ny + 0.24) ** 2)
        hl1_m = soft_mask(d_hl1, radius=0.205, aa=0.020)
        canvas = lerp_rgb(canvas, rgb("#FFFFFF"), hl1_m)

        d_hl2 = np.sqrt((nx - 0.26) ** 2 + (ny - 0.26) ** 2)
        hl2_m = soft_mask(d_hl2, radius=0.082, aa=0.018)
        canvas = lerp_rgb(canvas, rgb("#FFFFFF"), hl2_m)

    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def build_all_cat_textures():
    os.makedirs(TEXTURES_DIR, exist_ok=True)
    os.makedirs(PUBLIC_TEXTURES_DIR, exist_ok=True)

    size = 2048
    U, V = make_coordinate_grids(size)
    DX, DZ, front_mask = head_metric_coords(U, V)
    DX_back = ((U - 0.75) / 0.22) * 0.195
    back_mask = ((U >= 0.50) & (V > 0.50)).astype(np.float32)
    body_mask = ((U < 0.82) & (V <= 0.50)).astype(np.float32)
    tail_mask = ((U >= 0.82) & (V <= 0.50)).astype(np.float32)

    # Smooth subtle vertical gradient helper for designer-toy vinyl shading
    vinyl_grad = 0.97 + 0.05 * V[:, :, None]

    # ==========================================================================
    # 1. Cat_1_Mochi_Tuxedo (`cat_coat_1_mochi.png`)
    # Option A 1st Cat: Smooth matte charcoal (`#3A3B40`) + crisp snowy-white (`#FAF6F0`)
    # inverted-V muzzle blaze strictly between the eyes, white chest bib, and white paw socks!
    # ==========================================================================
    print("Synthesizing Option A cat_coat_1_mochi.png (Designer-Toy Tuxedo)...")
    c_charcoal = rgb("#3A3B40")
    c_white = rgb("#FAF6F0")
    c1 = np.broadcast_to(c_charcoal, (size, size, 3)).copy() * vinyl_grad

    # White paw socks on Body island (v < 0.115)
    sock_m = soft_mask(V, radius=0.112, aa=0.010) * body_mask
    c1 = lerp_rgb(c1, c_white, sock_m)

    # Crisp rounded snowy-white chest bib on Body island (centered at u=0.42, v=0.31)
    bib_d = np.sqrt(((U - 0.42) / 0.135) ** 2 + ((V - 0.31) / 0.135) ** 2)
    bib_m = soft_mask(bib_d, radius=1.0, aa=0.04) * body_mask
    c1 = lerp_rgb(c1, c_white, bib_m)

    # Crisp snowy-white inverted-V blaze & chin on Front Head island (leaving outer cheeks charcoal!)
    blaze_half_w = np.clip(0.008 + np.maximum(0.0, 0.022 - DZ) * 0.68, 0.006, 0.076)
    blaze_d = np.sqrt((DX / blaze_half_w) ** 2 + ((DZ + 0.058) / 0.082) ** 2)
    chin_d = np.sqrt((DX / 0.078) ** 2 + ((DZ + 0.072) / 0.048) ** 2)
    face_white_m = soft_mask(np.minimum(blaze_d, chin_d), radius=1.0, aa=0.045) * front_mask
    c1 = lerp_rgb(c1, c_white, face_white_m)
    c1 = paint_designer_toy_ears_and_blush(c1, U, V, inner_ear_hex="#E89A9E", blush_hex="#F28892", blush_strength=0.22)

    # ==========================================================================
    # 2. Cat_2_Marmalade_Ginger (`cat_coat_2_marmalade.png`)
    # Option A 2nd Cat: Smooth warm golden-orange (`#F29B4B`) with clean, rounded
    # darker-orange (`#D2641E`) pill stripes (3 vertical on forehead, 2 on each cheek,
    # stripes on flanks/legs/tail) and warm apricot-cream chin/belly!
    # ==========================================================================
    print("Synthesizing Option A cat_coat_2_marmalade.png (Designer-Toy Ginger Tabby)...")
    c_ginger = rgb("#F29B4B")
    c_ginger_stripe = rgb("#D2641E")
    c_apricot_light = rgb("#FAD29E")
    c2 = np.broadcast_to(c_ginger, (size, size, 3)).copy() * vinyl_grad

    # Soft warm apricot-cream shading on lower face/chin & center chest
    chin2_d = np.sqrt((DX / 0.095) ** 2 + ((DZ + 0.045) / 0.052) ** 2)
    c2 = lerp_rgb(c2, c_apricot_light, soft_mask(chin2_d, radius=0.85, aa=0.35) * front_mask * 0.45)
    chest2_d = np.sqrt(((U - 0.42) / 0.14) ** 2 + ((V - 0.26) / 0.15) ** 2)
    c2 = lerp_rgb(c2, c_apricot_light, soft_mask(chest2_d, radius=0.85, aa=0.35) * body_mask * 0.38)

    # 3 cute rounded vertical pill stripes on forehead (Option A 2nd cat!)
    forehead_pills = [
        (0.0, 0.092, 0.0085, 0.032, 0.0),      # Center vertical pill stripe
        (-0.028, 0.090, 0.0080, 0.027, 0.14),  # Left vertical pill stripe
        (0.028, 0.090, 0.0080, 0.027, -0.14),  # Right vertical pill stripe
    ]
    for px, pz, hw, hh, ang in forehead_pills:
        d_p = pill_sdf(DX, DZ, px, pz, hw, hh, angle=ang)
        c2 = lerp_rgb(c2, c_ginger_stripe, soft_mask(d_p, radius=0.0, aa=0.0025) * front_mask * 0.92)

    # 2 cute horizontal pill stripes on each outer cheek (Option A 2nd cat!)
    for side in (-1.0, 1.0):
        for cz, clen, cang in [(-0.002, 0.028, side * 0.10), (-0.028, 0.025, side * 0.16)]:
            d_p = pill_sdf(DX, DZ, side * 0.142, cz, clen, 0.0075, angle=cang)
            c2 = lerp_rgb(c2, c_ginger_stripe, soft_mask(d_p, radius=0.0, aa=0.0025) * front_mask * 0.92)

    # Clean rounded pill stripes on the back/flanks (`u` away from center chest `0.42`) & front leg cuffs
    flank_keep_clear = soft_mask(np.abs(U - 0.42), radius=0.11, aa=0.04)
    for sv in (0.19, 0.27, 0.35):
        for su in (0.18, 0.66):
            d_b = pill_sdf(U, V, su, sv, 0.11, 0.016, angle=0.08 if su < 0.42 else -0.08)
            c2 = lerp_rgb(c2, c_ginger_stripe, soft_mask(d_b, radius=0.0, aa=0.004) * body_mask * (1.0 - flank_keep_clear) * 0.90)
    # Cute horizontal leg stripe pairs on lower legs (`v = 0.085, 0.125`)
    for lv in (0.082, 0.118):
        d_leg = pill_sdf(U, V, 0.42, lv, 0.22, 0.009, angle=0.0)
        c2 = lerp_rgb(c2, c_ginger_stripe, soft_mask(d_leg, radius=0.0, aa=0.003) * body_mask * 0.88)

    # Clean rounded tail bands on Tail strip
    for tv in (0.12, 0.21, 0.30, 0.39):
        d_t = pill_sdf(U, V, 0.91, tv, 0.08, 0.018, angle=0.0)
        c2 = lerp_rgb(c2, c_ginger_stripe, soft_mask(d_t, radius=0.0, aa=0.004) * tail_mask * 0.90)

    c2 = paint_designer_toy_ears_and_blush(c2, U, V, inner_ear_hex="#F09A92", blush_hex="#F47E7E", blush_strength=0.25)

    # ==========================================================================
    # 3. Cat_3_EarlGrey_Tabby (`cat_coat_3_earlgrey.png`)
    # Smooth warm silver-grey (`#B6B4B2`) designer-toy tabby with clean rounded
    # charcoal (`#5E5D5C`) pill stripes on forehead, cheeks, curled back, and tail!
    # ==========================================================================
    print("Synthesizing Option A cat_coat_3_earlgrey.png (Designer-Toy Silver Tabby)...")
    c_silver = rgb("#B8B6B4")
    c_charcoal_stripe = rgb("#5A5958")
    c_silver_light = rgb("#DEDCD8")
    c3 = np.broadcast_to(c_silver, (size, size, 3)).copy() * vinyl_grad

    c3 = lerp_rgb(c3, c_silver_light, soft_mask(chin2_d, radius=0.85, aa=0.35) * front_mask * 0.50)

    for px, pz, hw, hh, ang in forehead_pills:
        d_p = pill_sdf(DX, DZ, px, pz, hw, hh, angle=ang)
        c3 = lerp_rgb(c3, c_charcoal_stripe, soft_mask(d_p, radius=0.0, aa=0.0025) * front_mask * 0.92)
    for side in (-1.0, 1.0):
        for cz, clen, cang in [(-0.002, 0.028, side * 0.10), (-0.028, 0.025, side * 0.16)]:
            d_p = pill_sdf(DX, DZ, side * 0.142, cz, clen, 0.0075, angle=cang)
            c3 = lerp_rgb(c3, c_charcoal_stripe, soft_mask(d_p, radius=0.0, aa=0.0025) * front_mask * 0.92)

    # Clean radial pill stripes across the curled back (`v` progresses along the C-curve!)
    for sv in (0.16, 0.23, 0.30, 0.37):
        d_b = pill_sdf(U, V, 0.42, sv, 0.32, 0.016, angle=0.0)
        c3 = lerp_rgb(c3, c_charcoal_stripe, soft_mask(d_b, radius=0.0, aa=0.004) * body_mask * 0.88)
    for tv in (0.12, 0.21, 0.30, 0.39):
        d_t = pill_sdf(U, V, 0.91, tv, 0.08, 0.018, angle=0.0)
        c3 = lerp_rgb(c3, c_charcoal_stripe, soft_mask(d_t, radius=0.0, aa=0.004) * tail_mask * 0.90)

    c3 = paint_designer_toy_ears_and_blush(c3, U, V, inner_ear_hex="#E69E9E", blush_hex="#F08A92", blush_strength=0.26)

    # ==========================================================================
    # 4. Cat_4_Chai_Siamese (`cat_coat_4_chai.png`)
    # Option A 3rd Cat: Smooth warm cream (`#F5E6CE`) with a soft-edged milk-chocolate
    # (`#5C3A28`) oval facial mask, chocolate ears, chocolate front paws, and chocolate tail!
    # ==========================================================================
    print("Synthesizing Option A cat_coat_4_chai.png (Designer-Toy Siamese)...")
    c_cream = rgb("#F5E6CE")
    c_choc = rgb("#5C3A28")
    c4 = np.broadcast_to(c_cream, (size, size, 3)).copy() * vinyl_grad

    # Chocolate front paws on Body island (v < 0.125)
    paw4_m = soft_mask(V, radius=0.118, aa=0.018) * body_mask
    c4 = lerp_rgb(c4, c_choc, paw4_m * 0.96)

    # Chocolate tail on Tail strip
    c4 = lerp_rgb(c4, c_choc, tail_mask * 0.96)

    # Smooth oval milk-chocolate facial mask on Front Head island (`DX=0, DZ=-0.016`)
    mask4_d = np.sqrt((DX / 0.112) ** 2 + ((DZ + 0.016) / 0.066) ** 2)
    mask4_m = soft_mask(mask4_d, radius=0.92, aa=0.14) * front_mask
    c4 = lerp_rgb(c4, c_choc, mask4_m * 0.96)

    # Milk-chocolate ears (front & back of ears where DZ > 0.068 and |DX| > 0.068)
    ear4_front_d = np.sqrt(((np.abs(DX) - 0.116) / 0.062) ** 2 + ((DZ - 0.118) / 0.062) ** 2)
    ear4_back_d = np.sqrt(((np.abs(DX_back) - 0.116) / 0.068) ** 2 + ((DZ - 0.118) / 0.068) ** 2)
    c4 = lerp_rgb(c4, c_choc, soft_mask(ear4_front_d, radius=0.95, aa=0.10) * front_mask * 0.96)
    c4 = lerp_rgb(c4, c_choc, soft_mask(ear4_back_d, radius=0.95, aa=0.10) * back_mask * 0.96)

    c4 = paint_designer_toy_ears_and_blush(c4, U, V, inner_ear_hex="#D68E8C", blush_hex="#E88288", blush_strength=0.20)

    # ==========================================================================
    # 5. Cat_5_Biscuit_Calico (`cat_coat_5_biscuit.png`)
    # Option A 4th Cat: Smooth snowy-white (`#FAF6F0`) with crisp rounded patches of
    # warm orange (`#EC8E3E` over left ear/eye/cheek and body spots) and rich
    # milk-chocolate (`#5A3826` over right ear/forehead, back, and tail)!
    # ==========================================================================
    print("Synthesizing Option A cat_coat_5_biscuit.png (Designer-Toy Calico)...")
    c_cal_orange = rgb("#EC8E3E")
    c_cal_brown = rgb("#5A3826")
    c5 = np.broadcast_to(c_white, (size, size, 3)).copy() * vinyl_grad

    # Left side of face (DX < 0): warm orange patch covering left ear, left forehead & left eye
    patch_face_orange_d = np.sqrt(((DX + 0.095) / 0.098) ** 2 + ((DZ - 0.045) / 0.115) ** 2)
    c5 = lerp_rgb(c5, c_cal_orange, soft_mask(patch_face_orange_d, radius=0.96, aa=0.05) * front_mask)

    # Right upper forehead & right ear (DX > 0, DZ > 0.015): rich milk-chocolate cap patch
    patch_face_brown_d = np.sqrt(((DX - 0.092) / 0.095) ** 2 + ((DZ - 0.088) / 0.092) ** 2)
    c5 = lerp_rgb(c5, c_cal_brown, soft_mask(patch_face_brown_d, radius=0.96, aa=0.05) * front_mask)

    # Back of head patches
    patch_back_orange_d = np.sqrt(((DX_back + 0.085) / 0.105) ** 2 + ((DZ - 0.065) / 0.115) ** 2)
    patch_back_brown_d = np.sqrt(((DX_back - 0.085) / 0.105) ** 2 + ((DZ - 0.075) / 0.110) ** 2)
    c5 = lerp_rgb(c5, c_cal_orange, soft_mask(patch_back_orange_d, radius=0.96, aa=0.06) * back_mask)
    c5 = lerp_rgb(c5, c_cal_brown, soft_mask(patch_back_brown_d, radius=0.96, aa=0.06) * back_mask)

    # Rounded designer-toy Calico spots on body & legs (matching Option A 4th cat!)
    calico_body_spots = [
        (0.14, 0.34, 0.095, 0.085, c_cal_brown),   # Left shoulder chocolate patch
        (0.15, 0.17, 0.090, 0.075, c_cal_orange),  # Left hip warm orange spot
        (0.49, 0.13, 0.055, 0.055, c_cal_orange),  # Right front leg cute orange spot (Option A!)
        (0.34, 0.14, 0.045, 0.050, c_cal_brown),   # Left front leg chocolate spot
        (0.68, 0.30, 0.110, 0.095, c_cal_orange),  # Right back orange patch
        (0.70, 0.16, 0.105, 0.085, c_cal_brown),   # Right haunch chocolate patch
    ]
    for su, sv, ru, rv, scol in calico_body_spots:
        sd = np.sqrt(((U - su) / ru) ** 2 + ((V - sv) / rv) ** 2)
        c5 = lerp_rgb(c5, scol, soft_mask(sd, radius=0.95, aa=0.05) * body_mask)

    # Chocolate & orange tail
    c5 = lerp_rgb(c5, c_cal_brown, soft_mask(np.abs(V - 0.30), radius=0.18, aa=0.04) * tail_mask)
    c5 = lerp_rgb(c5, c_cal_orange, soft_mask(np.abs(V - 0.12), radius=0.08, aa=0.03) * tail_mask)

    c5 = paint_designer_toy_ears_and_blush(c5, U, V, inner_ear_hex="#E89A9E", blush_hex="#F48A94", blush_strength=0.28)

    # ==========================================================================
    # 6. Cat_6_Nutmeg_Tortie (`cat_coat_6_nutmeg.png`)
    # Designer-toy tortoiseshell/calico: warm apricot-cream (`#F7E3C4`) lower face &
    # chest with rich cocoa-brown (`#4E3020`) and golden-orange (`#EC8E3E`) cap & body patches!
    # ==========================================================================
    print("Synthesizing Option A cat_coat_6_nutmeg.png (Designer-Toy Tortie)...")
    c_cocoa = rgb("#4E3020")
    c_warm_cream = rgb("#F7E6CE")
    c6 = np.broadcast_to(c_warm_cream, (size, size, 3)).copy() * vinyl_grad

    # Left forehead, left ear & left cheek: rich cocoa-brown patch
    tort_face_brown_d = np.sqrt(((DX + 0.088) / 0.095) ** 2 + ((DZ - 0.052) / 0.112) ** 2)
    c6 = lerp_rgb(c6, c_cocoa, soft_mask(tort_face_brown_d, radius=0.96, aa=0.05) * front_mask)
    # Right upper forehead & right ear: golden-orange patch
    tort_face_orange_d = np.sqrt(((DX - 0.092) / 0.095) ** 2 + ((DZ - 0.080) / 0.096) ** 2)
    c6 = lerp_rgb(c6, c_cal_orange, soft_mask(tort_face_orange_d, radius=0.96, aa=0.05) * front_mask)
    # Back of head cocoa & orange patches
    c6 = lerp_rgb(c6, c_cocoa, soft_mask(patch_back_orange_d, radius=0.96, aa=0.06) * back_mask)
    c6 = lerp_rgb(c6, c_cal_orange, soft_mask(patch_back_brown_d, radius=0.96, aa=0.06) * back_mask)

    tortie_body_spots = [
        (0.18, 0.30, 0.14, 0.12, c_cocoa),
        (0.66, 0.30, 0.14, 0.12, c_cocoa),
        (0.24, 0.18, 0.11, 0.09, c_cal_orange),
        (0.62, 0.17, 0.11, 0.09, c_cal_orange),
        (0.35, 0.12, 0.05, 0.05, c_cocoa),
        (0.49, 0.12, 0.05, 0.05, c_cal_orange),
        (0.91, 0.25, 0.09, 0.16, c_cocoa),
        (0.91, 0.38, 0.09, 0.08, c_cal_orange),
    ]
    for su, sv, ru, rv, scol in tortie_body_spots:
        sd = np.sqrt(((U - su) / ru) ** 2 + ((V - sv) / rv) ** 2)
        mask_zone = tail_mask if su > 0.82 else body_mask
        c6 = lerp_rgb(c6, scol, soft_mask(sd, radius=0.95, aa=0.05) * mask_zone)

    c6 = paint_designer_toy_ears_and_blush(c6, U, V, inner_ear_hex="#E69696", blush_hex="#F2888E", blush_strength=0.26)

    # ==========================================================================
    # 7. Cat_7_Yuzu_OrangeWhite (`cat_coat_7_yuzu.png`)
    # Smooth snowy-white (`#FAF6F0`) chest, paws, and wide inverted-V face blaze +
    # warm golden-orange (`#F29B4B`) cap/ears, 2 rounded back saddle patches & striped tail!
    # ==========================================================================
    print("Synthesizing Option A cat_coat_7_yuzu.png (Designer-Toy Orange & White)...")
    c7 = np.broadcast_to(c_white, (size, size, 3)).copy() * vinyl_grad

    # Warm orange cap over left & right upper head and ears, leaving wide snowy-white inverted-V blaze
    for side in (-1.0, 1.0):
        cap_d = np.sqrt(((DX - side * 0.095) / 0.092) ** 2 + ((DZ - 0.078) / 0.095) ** 2)
        c7 = lerp_rgb(c7, c_ginger, soft_mask(cap_d, radius=0.96, aa=0.05) * front_mask)
        cap_b_d = np.sqrt(((DX_back - side * 0.085) / 0.105) ** 2 + ((DZ - 0.075) / 0.110) ** 2)
        c7 = lerp_rgb(c7, c_ginger, soft_mask(cap_b_d, radius=0.96, aa=0.05) * back_mask)

    # 2 clean rounded golden-orange saddle patches on Yuzu's back (leaving front chest & legs snowy white)
    for su, sv, ru, rv in [(0.14, 0.30, 0.12, 0.11), (0.70, 0.28, 0.12, 0.11)]:
        sd = np.sqrt(((U - su) / ru) ** 2 + ((V - sv) / rv) ** 2)
        c7 = lerp_rgb(c7, c_ginger, soft_mask(sd, radius=0.95, aa=0.05) * body_mask)

    # Golden-orange tail with darker orange pill stripes & white tip
    c7 = lerp_rgb(c7, c_ginger, soft_mask(V, radius=0.38, aa=0.03) * tail_mask)
    for tv in (0.12, 0.22, 0.32):
        d_t = pill_sdf(U, V, 0.91, tv, 0.08, 0.016, angle=0.0)
        c7 = lerp_rgb(c7, c_ginger_stripe, soft_mask(d_t, radius=0.0, aa=0.004) * tail_mask * 0.85)

    c7 = paint_designer_toy_ears_and_blush(c7, U, V, inner_ear_hex="#F09A96", blush_hex="#F48A92", blush_strength=0.28)

    coat_files = [
        ("cat_coat_1_mochi.png", c1),
        ("cat_coat_2_marmalade.png", c2),
        ("cat_coat_3_earlgrey.png", c3),
        ("cat_coat_4_chai.png", c4),
        ("cat_coat_5_biscuit.png", c5),
        ("cat_coat_6_nutmeg.png", c6),
        ("cat_coat_7_yuzu.png", c7),
    ]
    for fname, arr in coat_files:
        img_out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        out_p = os.path.join(TEXTURES_DIR, fname)
        img_out.save(out_p, format="PNG")
        shutil.copyfile(out_p, os.path.join(PUBLIC_TEXTURES_DIR, fname))
        print(f"Saved {out_p}")

    print("Synthesizing glossy Option A designer-toy eye textures...")
    eye_specs = [
        ("cat_eye_green.png", "#3E2616", "#6E4628", False),
        ("cat_eye_amber.png", "#4C2A14", "#824C24", False),
        ("cat_eye_blue.png", "#2A4A78", "#4E7AB2", False),
        ("cat_eye_button.png", "#28140A", "#562C14", True),
    ]
    for efname, out_h, in_h, is_btn in eye_specs:
        eimg = generate_designer_toy_eye(out_h, in_h, button_style=is_btn, size=512)
        ep = os.path.join(TEXTURES_DIR, efname)
        eimg.save(ep, format="PNG")
        shutil.copyfile(ep, os.path.join(PUBLIC_TEXTURES_DIR, efname))
        print(f"Saved {ep}")

    print("All Option A Designer-Toy Chibi cat textures generated successfully!")


if __name__ == "__main__":
    build_all_cat_textures()

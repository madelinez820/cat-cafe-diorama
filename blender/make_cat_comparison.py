import os
from PIL import Image

OPTION_A_PATH = "/Users/maddyz/.gemini/antigravity/brain/7ab86115-f582-48d8-9aa3-03828d15d250/cat_style_option_a_pixar_designer_toy_1792263588998.jpg"
FINAL_PATH = "/Users/maddyz/.gemini/antigravity/scratch/cat-cafe-diorama/renders/blender_final.png"
OUT_PATH = "/Users/maddyz/.gemini/antigravity/scratch/cat-cafe-diorama/renders/cat_comparison_sheet.png"

# Top Row: Option A Designer-Toy Reference Crops (`cat_style_option_a_pixar_designer_toy_1792263588998.jpg`)
REF_CROPS = [
    (0.142, 0.540, 0.255),  # 1. Mochi (Option A 1st Cat: Tuxedo)
    (0.365, 0.540, 0.255),  # 2. Marmalade (Option A 2nd Cat: Ginger Tabby)
    (0.618, 0.550, 0.295),  # 3. Earl Grey (Option A 3rd Cat: Curled Sleeping with happy `︵` eyes)
    (0.618, 0.550, 0.295),  # 4. Chai (Option A 3rd Cat: Siamese Sleeping in Donut Bed)
    (0.858, 0.540, 0.255),  # 5. Biscuit (Option A 4th Cat: Calico)
    (0.858, 0.540, 0.255),  # 6. Nutmeg (Option A Chibi Style Reference)
    (0.365, 0.540, 0.255),  # 7. Yuzu (Option A Chibi Style Reference)
]

# Bottom Row: Our 7 Rendered Cats in `renders/blender_final.png`
OUR_CROPS = [
    (0.118, 0.620, 0.145),  # 1. Mochi
    (0.452, 0.252, 0.145),  # 2. Marmalade
    (0.668, 0.320, 0.145),  # 3. Earl Grey
    (0.774, 0.515, 0.155),  # 4. Chai
    (0.398, 0.550, 0.145),  # 5. Biscuit
    (0.578, 0.642, 0.155),  # 6. Nutmeg
    (0.826, 0.618, 0.165),  # 7. Yuzu
]


def crop_square(img, cx_frac, cy_frac, w_frac, out_sz=256):
    W, H = img.size
    side = int(W * w_frac)
    cx = int(W * cx_frac)
    cy = int(H * cy_frac)
    x0 = max(0, min(W - side, cx - side // 2))
    y0 = max(0, min(H - side, cy - side // 2))
    return img.crop((x0, y0, x0 + side, y0 + side)).resize((out_sz, out_sz), Image.Resampling.LANCZOS)


def main():
    ref_img = Image.open(OPTION_A_PATH).convert("RGB")
    our_img = Image.open(FINAL_PATH).convert("RGB")

    tile = 256
    pad = 8
    cols = 7
    sheet_w = cols * tile + (cols + 1) * pad
    sheet_h = 2 * tile + 3 * pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (24, 24, 26))

    for i, ((rcx, rcy, rw), (ocx, ocy, ow)) in enumerate(zip(REF_CROPS, OUR_CROPS)):
        r_tile = crop_square(ref_img, rcx, rcy, rw, tile)
        o_tile = crop_square(our_img, ocx, ocy, ow, tile)
        x = pad + i * (tile + pad)
        sheet.paste(r_tile, (x, pad))
        sheet.paste(o_tile, (x, 2 * pad + tile))

    sheet.save(OUT_PATH, format="PNG")
    print(f"Saved Option A 7-cat comparison sheet to {OUT_PATH}")


if __name__ == "__main__":
    main()

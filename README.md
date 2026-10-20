# 🐾 Le Petit Chaton — Interactive 3D Cat Café Diorama

An interactive golden-hour 3D architectural diorama of **Le Petit Chaton**, a cozy botanical cat café built with a procedural **Blender Python** asset pipeline and rendered in real time in the browser with **Three.js** and **Vite**.

![Master Overview — Interactive Three.js Cat Café Diorama](renders/threejs_final_master.png)

---

## 🚀 Quick Start — Running the Server

### Prerequisites
- **Node.js** `v18+` (tested with `v20.11.1`) and `npm`
- *(Optional, for regenerating the 3D `.glb` model from scratch)*: **Blender** (`/Applications/Blender.app/Contents/MacOS/Blender`)

### 1. Install Dependencies
```bash
cd /Users/maddyz/.gemini/antigravity/scratch/cat-cafe-diorama
npm install
```

### 2. Start the Development Server
```bash
npm run dev
```
Then open **[http://localhost:5173](http://localhost:5173)** in your browser.

### 3. Production Build & Preview
```bash
# Build static production bundle into dist/
npm run build

# Serve production preview on http://localhost:5173
npm run preview
```

### 4. Automated Browser Verification & Cinematic Tour Scripts
```bash
# Run headless Playwright verification to capture all camera views & check for 0 console errors
npm run verify

# Record the 1080p cinematic camera tour video (requires ffmpeg)
node scripts/record_cinematic_tour.mjs
```

### 5. (Optional) Regenerate the 3D Scene & `.glb` Model in Blender
The exported model (`public/models/cat_cafe.glb`) is already committed and ready to run. To rebuild the geometry, materials, and 7 cats from the Python scripts in `blender/`:
```bash
/Applications/Blender.app/Contents/MacOS/Blender -b -P blender/build_cat_cafe.py
```

---

## 🎬 Cinematic Walkthrough & Screenshots

### Cinematic Video Tour
- 🎥 **[Watch / Download the 1080p Cinematic Tour (`renders/cat_cafe_cinematic_tour.mp4`)](renders/cat_cafe_cinematic_tour.mp4)**

<video src="renders/cat_cafe_cinematic_tour.mp4" controls width="100%"></video>

---

### Interactive Three.js Browser Walkthrough

#### 1. Master Isometric Overview (Camera Preset `1`)
Full architectural cutaway showing the left barista zone, wood-and-glass partition wall with arched doorway, main cat lounge, custom wall art, hanging botanical greenery, and golden-hour sunbeams streaming through the right-hand windows.

![Three.js Master Overview](renders/threejs_final_master.png)

#### 2. Barista & Espresso Bar (Camera Preset `2`)
Close-up of the U-shaped honey-oak and fluted-tile barista counter, La Marzocco–style stainless espresso machine with rising steam particles, glass pastry display case with croissants, chalkboard menu (`menu_board_albedo.png`), and **Mochi** (Resident Cat #1) supervising from the counter corner.

![Barista & Espresso Bar View](renders/threejs_final_counter.png)

#### 3. Cat Trees & Botanical Back Wall (Camera Preset `3`)
Close-up of the twin multi-tier sisal cat trees with bridges and hammocks, custom framed cat illustrations (`wall_art_1..3`), glowing warm fairy lights (`FairyBulb_01..18`), **Marmalade** (#2) on the left tower, **Earl Grey** (#3) on the right tower, and **Chai** (#4) curled inside the plush floor donut bed.

![Cat Trees & Wall Art View](renders/threejs_final_cattrees.png)

#### 4. Sunlit Window Lounge & Dining Tables (Camera Preset `4`)
Volumetric golden-hour sunbeams and floating dust motes illuminating the right window daybed sofa where **Yuzu** (#7) sunbathes, while **Biscuit** (#5) sits beside Table 1 and **Nutmeg** (#6) strolls between the round café tables and bouclé poufs.

![Sunlit Window Lounge View](renders/threejs_final_window.png)

#### 5. Interactive Cat Biography Card & Petting Mode
Clicking any of the **7 resident cats** in the 3D scene (or selecting their pill in the top bar) smoothly flies the camera to that cat, opens their **Biography Card**, and lets you trigger synthesized WebAudio purrs and floating heart particles via **Pet & Hear Purr**.

![Interactive Cat Biography Card](renders/threejs_final_interaction.png)

#### 6. Real-Time Golden-Hour Lighting Studio
Clicking **🌅 Lighting** opens the interactive Lighting Studio with 4 mood presets (**Golden Hour**, **Sunlit Morning**, **Cozy Twilight**, **Soft Studio**) and 9 real-time sliders for sun intensity, color warmth (`3000K`), sun elevation/azimuth, volumetric sunbeam rays, sky bounce fill, ambient occlusion, café lamps, and AgX exposure.

![Interactive Golden-Hour Lighting Studio](renders/threejs_final_lighting_ui.png)

---

### Blender Procedural Source Renders

Below are the headless Blender verification renders produced directly from the procedural Python pipeline (`blender/build_cat_cafe.py`) before exporting `public/models/cat_cafe.glb`:

| Blender Master Render | Blender Cats Close-Up |
| :---: | :---: |
| ![Blender Final Render](renders/blender_final.png) | ![Blender Cats Close-Up](renders/blender_cats_closeup.png) |

#### All 7 Stylized Resident Cats — Coat & Pose Comparison Sheet
![7 Resident Cats Comparison Sheet](renders/cat_comparison_sheet.png)

---

## 🐱 Meet the 7 Resident Cats

| # | Name | Scene Node ID | Coat / Breed | Location in Café |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Mochi** | `Cat_1_Mochi_Tuxedo` | Black & White Tuxedo | Left Barista Counter Corner |
| **2** | **Marmalade** | `Cat_2_Marmalade_Ginger` | Ginger Striped Tabby | Top Platform of Left Cat Tree |
| **3** | **Earl Grey** | `Cat_3_EarlGrey_Tabby` | Silver Classic Tabby | Top Platform of Right Cat Tree |
| **4** | **Chai** | `Cat_4_Chai_Siamese` | Seal-Point Siamese | Curled in Top-Right Floor Donut Bed |
| **5** | **Biscuit** | `Cat_5_Biscuit_Calico` | Tri-Color Patched Calico | Sitting by Round Dining Table 1 |
| **6** | **Nutmeg** | `Cat_6_Nutmeg_Tortie` | Amber & Chocolate Tortoiseshell | Strolling Between Dining Tables 1 & 2 |
| **7** | **Yuzu** | `Cat_7_Yuzu_OrangeWhite` | Orange & Cream Bicolor | Sunbathing on Right Window Daybed Sofa |

---

## 🎮 Interactive Controls & Walkthrough Guide

- **Orbit / Pan / Zoom**:
  - **Left-Click + Drag**: Orbit around the diorama
  - **Right-Click + Drag**: Pan camera target
  - **Scroll Wheel**: Smoothly zoom in and out
- **Bottom Camera Preset Bar (`1`–`5`)**:
  - `1` — **Master Overview**
  - `2` — **Barista & Espresso Bar**
  - `3` — **Cat Trees & Wall Art**
  - `4` — **Sunlit Window Lounge**
  - `5` — **Center Dining & Cats**
- **Top HUD Actions**:
  - **Cat Selector Pills (`Mochi` .. `Yuzu`)**: Focuses camera on the selected cat and opens its biography card.
  - **🌅 Lighting**: Opens the real-time **Golden-Hour Lighting Studio** panel.
  - **✨ Brew Espresso**: Pulls a fresh espresso shot with burst steam particles and synthesized espresso machine audio.
  - **🔊 Audio Toggle**: Enables or mutes ambient café soundeffects and cat purrs.
  - **📷 Clean View Toggle**: Hides the HUD overlays for unobstructed screenshots.

---

## 📁 Project Structure

```text
cat-cafe-diorama/
├── index.html                      # Main application shell & glassmorphic HUD UI
├── package.json                    # Vite, Three.js, and Playwright scripts
├── PLAN.md                         # Multi-agent architecture & scene specification
├── blender/                        # Procedural Blender 2.91+ Python scene generator
│   ├── build_cat_cafe.py           # Entry-point script: builds scene, renders & exports GLB
│   ├── architecture.py             # Cutaway walls, plank floors, partition wall, windows
│   ├── barista_zone.py             # U-shaped counter, espresso machine, pastry display
│   ├── lounge_and_decor.py         # Cat trees, tables, poufs, sofa, plants, fairy lights
│   ├── cats.py                     # Procedural geometry & poses for all 7 resident cats
│   ├── cat_textures.py             # UV coat & eye texture generator for the 7 cats
│   ├── materials.py                # Principled BSDF material library
│   └── make_cat_comparison.py      # Renders the 7-cat comparison sheet
├── public/
│   ├── models/
│   │   └── cat_cafe.glb            # Exported 3D diorama model loaded by Three.js
│   └── textures/                   # Albedo, normal, fabric, wood & coat textures
├── renders/                        # Final Blender/Three.js screenshots & MP4 video tour
├── scripts/
│   ├── verify_threejs.mjs          # Automated Playwright screenshot & error verifier
│   └── record_cinematic_tour.mjs   # Automated 1080p MP4 tour recorder
└── src/                            # Three.js application source
    ├── main.js                     # Scene setup, GLB loader, raycasting, camera flights
    ├── style.css                   # UI styling, glass panels, responsive layout
    ├── effects/
    │   └── particles.js            # Rising coffee steam & golden sunbeam dust motes
    ├── interactions/
    │   └── audio.js                # WebAudio synthesized cat purrs & espresso steam
    ├── scene/
    │   ├── animations.js           # Procedural cat breathing, tail swish & plant sway
    │   ├── lighting.js             # Golden-hour sun, volumetric god-rays, AO & presets
    │   └── materials.js            # PBR material upgrades & transmissive glass shaders
    └── ui/
        └── catData.js              # Biographies, stats & camera offsets for the 7 cats
```

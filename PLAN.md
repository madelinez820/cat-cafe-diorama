# PLAN.md — Cat Cafe 3D Diorama (Parallel Multi-Subagent Blender + Three.js Pipeline with Visual Self-Correction Loops)

> [!IMPORTANT]
> **Locked-In Visual Target (Option C Hybrid Master Render)**
> - **Master Concept Render**: `/Users/maddyz/.gemini/antigravity/brain/dacfdb75-913b-4810-a56c-00869bbf4396/concept_render_option_c_master_v2_1792211306555.jpg`
> - **Original Floor Plan Sketch**: `/Users/maddyz/.gemini/antigravity/brain/dacfdb75-913b-4810-a56c-00869bbf4396/.user_uploaded/media_1792210735254_a71ce932.png`
> - **Secondary Concept References**:
>   - V1 Hero: `/Users/maddyz/.gemini/antigravity/brain/dacfdb75-913b-4810-a56c-00869bbf4396/concept_render_v1_hero_1792211024760.jpg`
>   - V2 Botanical: `/Users/maddyz/.gemini/antigravity/brain/dacfdb75-913b-4810-a56c-00869bbf4396/concept_render_v2_botanical_glow_1792211030529.jpg`
> - **Workspace Root**: `/Users/maddyz/.gemini/antigravity/scratch/cat-cafe-diorama`

![Locked-In Option C Master Reference Render](/Users/maddyz/.gemini/antigravity/brain/dacfdb75-913b-4810-a56c-00869bbf4396/concept_render_option_c_master_v2_1792211306555.jpg)

---

## 1. Multi-Subagent Roster & Self-Correcting Loop Architecture

The build is orchestrated across **dedicated, specialized subagents running in parallel**, where **both** the Blender Subagent and the Three.js Subagent execute mandatory **Render $\rightarrow$ Inspect (`view_file`) $\rightarrow$ Self-Critique $\rightarrow$ Correct** loops until their output accurately replicates the locked-in Option C Master Reference Render.

```mermaid
flowchart TD
    Orch["Lead Orchestrator Agent"] --> TexAgent["Subagent 1: Nano Banana Texture Generator (image-generator)"]
    TexAgent --> SharedContract["Shared Scene Contract & Textures (/textures/*.png + Node Naming Spec)"]

    SharedContract --> BlenderAgent["Subagent 2: Blender Cafe & Cats Builder (blender-architect)"]
    SharedContract --> ThreeAgent["Subagent 3: Three.js Browser Scene Builder (threejs-engineer)"]

    subgraph BlenderLoop["Blender Self-Correction Loop (Subagent 2)"]
        BCode["Write/Update Blender Python Scene & 7 Cats"] --> BRender["Render Headless Cycles/EEVEE (renders/blender_iter_N.png) + Export public/models/cat_cafe.glb"]
        BRender --> BView["Inspect Own Render via view_file vs. Option C Master Render"]
        BView --> BCheck{"Matches Option C Layout, Props, Textures & 7 Cats (>= 9.2/10)?"}
        BCheck -- "No: Self-correct geometry, UVs, cat poses, or materials" --> BCode
    end

    BlenderAgent --> BCode
    BCheck -- "Yes: Verified cat_cafe.glb Ready" --> GLBSync["Live GLB Handoff (public/models/cat_cafe.glb)"]

    subgraph ThreeLoop["Three.js Browser Self-Correction Loop (Subagent 3)"]
        TCode["Write/Update Three.js Scene, Lighting, Shaders, Animations & UI"] --> TRender["Launch Browser & Capture Playwright Screenshots (renders/threejs_iter_N.png)"]
        TRender --> TView["Inspect Own Browser Render via view_file vs. Option C Master Render + Check 0 Console Errors"]
        TView --> TCheck{"Visual Parity (>= 9.2/10) & Interactive Features Verified?"}
        TCheck -- "No: Self-correct shaders, shadows, sunbeams, camera, or materials" --> TCode
    end

    ThreeAgent --> TCode
    GLBSync --> TCode
    TCheck -- "Yes" --> FinalQA["Subagent 4 / Orchestrator Final Cross-Audit & Walkthrough"]
```

### Dedicated Subagent Roles (Defined via `define_subagent` / `invoke_subagent`)

1. **Subagent 1 — Nano Banana Texture & Art Generator (`image-generator`)**:
   - Invoked in parallel batches during **Milestone 1** to generate all 12 custom textures (`menu_board_albedo.png`, `wall_art_1..3.png`, `welcome_mat.png`, `rug_jute_circle.png`, `honey_oak_wood.png`, `honey_oak_planks.png`, `cream_plaster.png`, `boucle_sage.png`, `boucle_terracotta.png`, `sisal_rope.png`).
2. **Subagent 2 — Blender Cafe & Cats Architect (`blender-architect`, defined with write & command tools)**:
   - Responsible for building the entire Cat Cafe architectural cutaway, U-shaped barista counter, wood-and-glass partition wall, lounge furniture, botanical clutter, and all **7 stylized cats** in Blender 2.91.2 (`/Applications/Blender.app/Contents/MacOS/Blender`).
   - **Mandatory Visual Self-Correction Loop**:
     - Must **never** stop after a single blind script run.
     - After running `/Applications/Blender.app/Contents/MacOS/Blender -b -P blender/build_cat_cafe.py`, it must call `view_file` on both `renders/blender_iter_N.png` and `/Users/maddyz/.gemini/antigravity/brain/dacfdb75-913b-4810-a56c-00869bbf4396/concept_render_option_c_master_v2_1792211306555.jpg`.
     - It must explicitly list every visual discrepancy (camera angle, wall cutaway height, partition glass transparency, counter U-shape, cat tree proportions, top-right floor donut bed, table/pouf spacing, window sunbeams, or any of the 7 cats' positions/poses/coats), edit the Blender Python code to fix them, re-render `renders/blender_iter_{N+1}.png`, and re-export `public/models/cat_cafe.glb` over at least **3+ iterative passes** until scoring $\ge 9.2/10$.
3. **Subagent 3 — Three.js Browser Scene Engineer (`threejs-engineer`, defined with write & command tools)**:
   - Runs **in parallel** with `blender-architect` to scaffold and build the Vite + Three.js browser application in `/Users/maddyz/.gemini/antigravity/scratch/cat-cafe-diorama`.
   - Loads `public/models/cat_cafe.glb` (using a fallback/initial GLB while `blender-architect` iterates, then seamlessly hot-reloading the final verified `cat_cafe.glb`), sets up PBR material enhancements, golden-hour window sunbeams, soft shadows, post-processing (warm bloom, SSAO, tone mapping), procedural animations (breathing/tail-swishing for the 7 cats, swaying plants), coffee steam & golden dust particles, 5 smooth camera presets, and clickable cat biography cards + WebAudio purr/espresso interactions.
   - **Mandatory Browser Render-Inspect-Iterate Loop**:
     - Runs a headless Playwright script (`scripts/verify_threejs.mjs`) against the live Vite dev server to capture browser screenshots (`renders/threejs_iter_N_master.png` and preset views) and check for console/WebGL errors.
     - Calls `view_file` on its own captured browser screenshots alongside `concept_render_option_c_master_v2_1792211306555.jpg` and the Blender render.
     - Iteratively corrects its own Three.js lighting, shadow bias, glass opacity, bloom threshold, camera framing, particle placement, and UI over multiple passes until achieving $\ge 9.2/10$ visual parity and zero runtime errors.
4. **Subagent 4 — Independent Visual QA Critic (`visual-critic`)**:
   - Performs an independent side-by-side audit of the latest Blender render (`renders/blender_final.png`), the live Three.js browser screenshots (`renders/threejs_final_*.png`), the original Floor Plan Sketch, and the Option C Master Reference Render across the 10-point rubric. If any item scores below threshold, the Orchestrator sends targeted fix instructions back to `blender-architect` or `threejs-engineer` for another loop iteration.

---

## 2. Shared Scene Contract Between `blender-architect` & `threejs-engineer`

So that `blender-architect` and `threejs-engineer` can work concurrently without friction, both subagents adhere to this exact **GLB Node Naming & Coordinate Contract**:

### Coordinate & Scale Convention
- **Blender Scene Units**: Meters (`Z-up` in Blender $\rightarrow$ automatically exported as `Y-up` in `public/models/cat_cafe.glb` by Blender's glTF exporter).
- **Diorama Footprint**: `12.0m` wide (`X ∈ [-6.0, +6.0]`) × `7.6m` deep (`Y ∈ [-3.8, +3.8]` in Blender / `Z ∈ [-3.8, +3.8]` in Three.js) × `3.6m` wall height.
- **Master Camera Framing**:
  - Camera Position (Blender `X, Y, Z`): `(0.0, -13.8, 10.2)` looking at target `(0.0, 0.2, 1.15)` with `38mm`–`42mm` focal length (replicated identically in Three.js as `(0.0, 10.2, 13.8)` looking at `(0.0, 1.15, -0.2)`).

### Standardized Mesh / Empty Node Prefixes in `cat_cafe.glb`
`blender-architect` names top-level collections/objects with these exact prefixes so `threejs-engineer` can automatically bind animations, glass shaders, particles, and raycasting:
- `Cat_1_Mochi_Tuxedo` — Counter corner (`X = -5.15, Y = -2.25, Z = 0.95`)
- `Cat_2_Marmalade_Ginger` — Top of Left Cat Tree (`X = -1.15, Y = +3.10, Z = 2.10`)
- `Cat_3_EarlGrey_Tabby` — Top of Right Cat Tree (`X = +2.70, Y = +3.10, Z = 1.65`)
- `Cat_4_Chai_Siamese` — Curled inside Top-Right Floor Donut Bed (`X = +4.65, Y = +2.85, Z = 0.22`)
- `Cat_5_Biscuit_Calico` — Sitting on floor at upper-left of Table 1 (`X = -1.85, Y = +0.55, Z = 0.0`)
- `Cat_6_Nutmeg_Tortie` — Walking between Table 1 and Table 2 (`X = +1.45, Y = -0.85, Z = 0.0`)
- `Cat_7_Yuzu_OrangeWhite` — Sunbathing on Right Window Daybed Sofa (`X = +5.05, Y = -0.85, Z = 0.50`)
  - *(Each cat hierarchy includes child parts or vertex groups for `Head`, `Body`, `Tail` so `threejs-engineer` can drive smooth procedural breathing, tail-swishing, and head-tilt animations.)*
- `Interactive_EspressoMachine` — Stainless steel espresso machine (`X = -5.25, Y = +1.45, Z = 0.95`)
- `SteamEmitter_Espresso`, `SteamEmitter_Table1Cup1`, `SteamEmitter_Table2Cup1`, `SteamEmitter_Table2Cup2` — Positions where `threejs-engineer` spawns rising coffee steam particles
- `Glass_Partition`, `Glass_PastryCase`, `Glass_RightWindow` — Meshes upgraded to physical transmissive glass in Three.js
- `FairyBulb_01` .. `FairyBulb_18` — Emissive bulbs along the back wall (`Y = +3.75, Z ∈ [3.20, 3.45]`)
- `Plant_Hanging_Monstera`, `Plant_Hanging_Ivy` — Foliage meshes animated with gentle breeze sway in Three.js

---

## 3. Verified Environment & Blender 2.91.2 Technical Rules

- **Blender Executable**: `/Applications/Blender.app/Contents/MacOS/Blender` (**Blender 2.91.2**)
  - `Principled BSDF` inputs in Blender 2.91: `'Base Color'`, `'Subsurface'`, `'Subsurface Color'`, `'Metallic'`, `'Specular'`, `'Roughness'`, `'Transmission'`, `'Transmission Roughness'`, `'Emission'`, `'Emission Strength'`, `'Alpha'`, `'Normal'`.
  - Valid Blender 2.91 glTF export call:
    ```python
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
        export_colors=True,
        export_cameras=False,
        export_lights=False
    )
    ```
- **Node.js & Browser Tooling**: Node `v20.11.1`, Vite, Three.js (`three`), Playwright for headless browser rendering & automated screenshot inspection.

---

## 4. Detailed Milestones & Execution Plan

### Milestone 1: Workspace Setup & Parallel Nano Banana Texture Generation
- **Agent**: Lead Orchestrator + parallel `image-generator` subagents (Nano Banana).
- **Tasks**:
  1. Initialize `/Users/maddyz/.gemini/antigravity/scratch/cat-cafe-diorama` (`textures/`, `blender/`, `renders/`, `public/models/`, `src/`, `scripts/`).
  2. Invoke `image-generator` subagents in parallel to generate custom textures saved to `/Users/maddyz/.gemini/antigravity/scratch/cat-cafe-diorama/textures/`:
     - `menu_board_albedo.png` (dark chalkboard with white hand-lettered cafe menu)
     - `wall_art_1_grey_cat.png`, `wall_art_2_ginger_cat.png`, `wall_art_3_silhouette.png` (3 framed back-wall cat illustrations)
     - `welcome_mat.png` (coir doormat with crisp `"welcome"` text)
     - `rug_jute_circle.png` (braided concentric circular jute rug)
     - `honey_oak_wood.png` & `honey_oak_planks.png` (warm honey-oak furniture grain & plank flooring)
     - `cream_plaster.png` (warm cream Venetian plaster wall texture)
     - `boucle_sage.png`, `boucle_terracotta.png`, `sisal_rope.png` (tactile fabric & sisal textures)
  3. Define custom subagents `blender-architect`, `threejs-engineer`, and `visual-critic` via `define_subagent`.

---

### Milestone 2: Parallel Launch of `blender-architect` & `threejs-engineer`
- **Concurrency**: Launch `blender-architect` and `threejs-engineer` **simultaneously** via `invoke_subagent`:
  - **`blender-architect` Task**:
    - Build the complete modular Blender Python scene (`blender/build_cat_cafe.py` and sub-modules for architecture, U-counter & espresso bar, lounge furniture & cat trees, back-wall decor & plants, and all 7 distinct sculpted/subdivided cats) applying all Nano Banana textures from `textures/`.
    - Export an initial `public/models/cat_cafe.glb` and render `renders/blender_iter_1.png`.
  - **`threejs-engineer` Task**:
    - Scaffold the Vite + Three.js application (`package.json`, `index.html`, `src/main.js`, `src/scene/`, `src/effects/`, `src/interactions/`, `src/ui/`) and headless verification script (`scripts/verify_threejs.mjs`).
    - Implement the Golden-Hour lighting rig, volumetric right-window sunbeams, post-processing (`EffectComposer` with warm bloom, AO, and tone mapping), procedural animations for `Cat_1..7` and hanging plants, coffee steam & golden dust mote particles, 5 smooth camera presets, and clickable cat biography cards + WebAudio purr/espresso interactions.

---

### Milestone 3: `blender-architect` Visual Self-Correction Loop
- **Agent**: `blender-architect` (monitored by Lead Orchestrator).
- **Iterative Loop Protocol (Minimum 3 Render-Inspect-Fix Cycles or until Score $\ge 9.2/10$)**:
  1. Render `renders/blender_iter_N.png` via `/Applications/Blender.app/Contents/MacOS/Blender -b -P blender/build_cat_cafe.py`.
  2. Call `view_file` on `renders/blender_iter_N.png` and compare against `/Users/maddyz/.gemini/antigravity/brain/dacfdb75-913b-4810-a56c-00869bbf4396/concept_render_option_c_master_v2_1792211306555.jpg` across the **10-Point Visual Rubric**:
     - **(1) Cutaway & Framing**: Exact 3/4 isometric angle, thick cream walls, front entrance gap with `welcome` mat.
     - **(2) Partition Wall**: Full-height honey-oak & clear glass panes with hinged door at bottom-left.
     - **(3) Left Counter Zone**: True U-shaped wrap-around counter with inner cutout, espresso machine + cup + grinder at top-left, glass pastry display with croissants on right wing, chalkboard menu on left wall.
     - **(4) Back Wall & Cat Trees**: Left and right oak/sisal cat trees, 4 ascending wall steps, floating bookshelf with books, 3 framed cat prints, warm fairy lights, hanging monstera & ivy.
     - **(5) Top-Right Donut Bed**: Plush terracotta & cream donut bed resting **directly on the floor** in the top-right corner.
     - **(6) Center Dining Sets**: Two round oak pedestal tables on round braided jute rugs, each flanked by 1 sage green and 1 terracotta bouclé pouf stool, with coffee cups on top.
     - **(7) Right Window & Daybed Sofa**: Large multi-pane window casting diagonal golden-hour sunbeams across the sage-green daybed sofa (with top and bottom cylindrical bolster pillows).
     - **(8) All 7 Cats**: Exact positions, orientations, poses, and distinct coat patterns (#1 Tuxedo on counter, #2 Ginger tabby on left tree, #3 Grey tabby on right tree, #4 Siamese curled in floor donut bed, #5 Calico sitting by Table 1, #6 Tortoiseshell walking by Table 2, #7 Orange-and-white lounging on sofa).
     - **(9) Custom Nano Banana Textures**: Properly UV-mapped, crisp, unstretched menu board, 3 wall prints, welcome mat, jute rugs, oak planks, and bouclé fabrics.
     - **(10) Lighting & Material Tactility**: Warm golden-hour sunlight, cozy interior bounce, emissive fairy bulbs, and soft studio contact shadow.
  3. Modify the Blender Python script to fix any identified flaws, re-render `renders/blender_iter_{N+1}.png`, and re-export `public/models/cat_cafe.glb`.

---

### Milestone 4: `threejs-engineer` Browser Render-Inspect-Iterate Loop
- **Agent**: `threejs-engineer` (with live `public/models/cat_cafe.glb` from `blender-architect`).
- **Iterative Loop Protocol (Minimum 3 Browser Screenshot-Inspect-Fix Cycles or until Score $\ge 9.2/10$ & 0 Errors)**:
  1. Run `node scripts/verify_threejs.mjs` to start the Vite server, load the Three.js scene in headless Chromium (Playwright), verify **0 console/page/WebGL errors**, and capture high-res (`1920×1080`) screenshots:
     - `renders/threejs_iter_N_master.png` (Default Master Diorama View)
     - `renders/threejs_iter_N_counter.png` (Barista Counter & Tuxedo Cat Closeup)
     - `renders/threejs_iter_N_cattrees.png` (Cat Trees & Back Wall Art Closeup)
     - `renders/threejs_iter_N_window.png` (Sunlit Window Sofa & Floor Donut Bed Closeup)
     - `renders/threejs_iter_N_interaction.png` (Clicked Cat Biography Card Popup Active)
  2. Call `view_file` on each screenshot and compare directly against `concept_render_option_c_master_v2_1792211306555.jpg` and `renders/blender_final.png`.
  3. Self-correct Three.js camera FoV/target, shadow map bias/softness, window sunbeam god-ray opacity, glass refraction/opacity on the partition and pastry case, warm bloom intensity, cat material roughness, and UI placement.
  4. Re-run `node scripts/verify_threejs.mjs` and inspect `renders/threejs_iter_{N+1}_*.png` until visual parity $\ge 9.2/10$ and 100% interactive functionality are achieved.

---

### Milestone 5: Independent Final Visual QA Audit & Walkthrough Artifact
- **Agent**: `visual-critic` + Lead Orchestrator.
- **Tasks**:
  1. Conduct a final side-by-side inspection of the Original Floor Plan Sketch, the Locked-In Option C Master Reference Render, the Final Blender Cycles/EEVEE Render, and the Final Live Three.js Browser Screenshots.
  2. If any discrepancy remains, trigger a final targeted refinement loop with `blender-architect` and/or `threejs-engineer`.
  3. Keep the Vite dev server running (or document one-command start) and create a comprehensive visual `walkthrough.md` artifact with embedded before/after carousels, iteration progression, and interactive tour screenshots.

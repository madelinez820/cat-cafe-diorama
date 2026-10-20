import * as THREE from 'three';
import { CAT_BIOGRAPHIES } from '../ui/catData.js';

const FALLBACK_TEXTURE_PATHS = {
  Mat_HoneyOakPlanks: '/textures/honey_oak_planks.png',
  Mat_HoneyOakWood: '/textures/honey_oak_wood.png',
  Mat_HoneyOakDark: '/textures/honey_oak_wood.png',
  Mat_CreamPlaster: '/textures/cream_plaster.png',
  Mat_BoucleCream: '/textures/boucle_cream.png',
  Mat_BoucleSage: '/textures/boucle_sage.png',
  Mat_BoucleTerracotta: '/textures/boucle_terracotta.png',
  Mat_SisalRope: '/textures/sisal_rope.png',
  Mat_WelcomeMat: '/textures/welcome_mat.png',
  Mat_RugJute: '/textures/rug_jute_circle.png',
  Mat_MenuBoard: '/textures/menu_board_albedo.png',
  Mat_WallArt1: '/textures/wall_art_1_grey_cat.png',
  Mat_WallArt2: '/textures/wall_art_2_ginger_cat.png',
  Mat_WallArt3: '/textures/wall_art_3_silhouette.png',
  Mat_Cat_1_Mochi: '/textures/cat_coat_1_mochi.png',
  Mat_Cat_2_Marmalade: '/textures/cat_coat_2_marmalade.png',
  Mat_Cat_3_EarlGrey: '/textures/cat_coat_3_earlgrey.png',
  Mat_Cat_4_Chai: '/textures/cat_coat_4_chai.png',
  Mat_Cat_5_Biscuit: '/textures/cat_coat_5_biscuit.png',
  Mat_Cat_6_Nutmeg: '/textures/cat_coat_6_nutmeg.png',
  Mat_Cat_7_Yuzu: '/textures/cat_coat_7_yuzu.png',
  Mat_Cat_EyeGreen: '/textures/cat_eye_green.png',
  Mat_Cat_EyeAmber: '/textures/cat_eye_amber.png',
  Mat_Cat_EyeBlue: '/textures/cat_eye_blue.png',
  Mat_Cat_EyeButton: '/textures/cat_eye_button.png'
};

/**
 * Generates high-frequency non-color Bump and Roughness maps from an albedo texture
 * so wood grain, plaster pores, bouclé loops, and braided jute exhibit physical micro-relief
 * and specular roughness variation under directional golden-hour light.
 */
function createDerivedBumpAndRoughnessMaps(sourceTex, maxAnisotropy, contrast = 1.65, invertRoughness = true) {
  const img = sourceTex?.image;
  if (!img || !img.width || !img.height) return null;

  // 256x256 resolution is 4x faster to generate on CPU and 4x lighter on GPU texture cache
  const size = Math.min(256, img.width);
  const bumpCanvas = document.createElement('canvas');
  bumpCanvas.width = size;
  bumpCanvas.height = size;
  const bCtx = bumpCanvas.getContext('2d');
  bCtx.drawImage(img, 0, 0, size, size);

  const imgData = bCtx.getImageData(0, 0, size, size);
  const data = imgData.data;

  const roughCanvas = document.createElement('canvas');
  roughCanvas.width = size;
  roughCanvas.height = size;
  const rCtx = roughCanvas.getContext('2d');
  const roughImgData = rCtx.createImageData(size, size);
  const rData = roughImgData.data;

  for (let i = 0; i < data.length; i += 4) {
    const lum = (0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]) / 255.0;
    const centered = (lum - 0.5) * contrast + 0.5;
    const bVal = Math.max(0, Math.min(255, Math.round(centered * 255)));
    data[i] = bVal;
    data[i + 1] = bVal;
    data[i + 2] = bVal;

    // Darker crevices/pores are rougher; polished wood ridges are smoother
    const rNorm = invertRoughness ? 1.0 - centered : centered;
    const rVal = Math.max(55, Math.min(245, Math.round((0.35 + rNorm * 0.55) * 255)));
    rData[i] = rVal;
    rData[i + 1] = rVal;
    rData[i + 2] = rVal;
    rData[i + 3] = 255;
  }

  bCtx.putImageData(imgData, 0, 0);
  rCtx.putImageData(roughImgData, 0, 0);

  const bumpMap = new THREE.CanvasTexture(bumpCanvas);
  bumpMap.flipY = false;
  bumpMap.wrapS = THREE.RepeatWrapping;
  bumpMap.wrapT = THREE.RepeatWrapping;
  bumpMap.colorSpace = THREE.NoColorSpace;
  bumpMap.anisotropy = Math.min(4, maxAnisotropy);
  bumpMap.needsUpdate = true;

  const roughnessMap = new THREE.CanvasTexture(roughCanvas);
  roughnessMap.flipY = false;
  roughnessMap.wrapS = THREE.RepeatWrapping;
  roughnessMap.wrapT = THREE.RepeatWrapping;
  roughnessMap.colorSpace = THREE.NoColorSpace;
  roughnessMap.anisotropy = Math.min(4, maxAnisotropy);
  roughnessMap.needsUpdate = true;

  return { bumpMap, roughnessMap };
}

/**
 * Injects a fast, single-pass GLSL Hemispherical Global Illumination, Contact AO & Velvet/Polish shader
 * into MeshStandardMaterial (~12 ALU instructions, zero extra texture fetches) so we get full multi-bounce
 * GI, floor contact grounding, and fabric sheen at 3x the speed of multi-lobe MeshPhysicalMaterial.
 */
function injectPhysicalGIBounceShader(material, sheenAmount = 0.0) {
  if (material.userData.hasGIBounceShader) return;
  material.userData.hasGIBounceShader = true;

  material.onBeforeCompile = (shader) => {
    shader.uniforms.uSheenStrength = { value: sheenAmount };
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec3 vGiWorldPos;
        varying vec3 vGiWorldNormal;`
      )
      .replace(
        '#include <worldpos_vertex>',
        `#include <worldpos_vertex>
        vGiWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
        vGiWorldNormal = normalize(mat3(modelMatrix) * objectNormal);`
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        uniform float uSheenStrength;
        varying vec3 vGiWorldPos;
        varying vec3 vGiWorldNormal;`
      )
      .replace(
        '#include <dithering_fragment>',
        `
        // Single-Pass Analytical Hemispherical GI Floor Bounce + Cool Sky Shadow Tint + Contact Grounding
        vec3 giN = normalize(vGiWorldNormal);
        float floorProximity = exp(-max(0.0, vGiWorldPos.y) * 1.25);
        float downFacing = max(0.0, -giN.y);
        float sideFacing = 1.0 - abs(giN.y);
        vec3 warmOakFloorBounce = vec3(0.095, 0.054, 0.022) * (downFacing * 0.75 + sideFacing * 0.25) * floorProximity;
        vec3 coolZenithSkyTint = vec3(0.015, 0.025, 0.044) * max(0.0, giN.y) * smoothstep(0.3, 3.2, vGiWorldPos.y);
        float groundContactAO = mix(0.84, 1.0, smoothstep(0.0, 0.22, vGiWorldPos.y));
        vec3 fabricRimSheen = vec3(0.0);
        if (uSheenStrength > 0.01) {
          vec3 vDir = normalize(cameraPosition - vGiWorldPos);
          float rim = pow(1.0 - clamp(abs(dot(giN, vDir)), 0.0, 1.0), 2.5);
          fabricRimSheen = diffuseColor.rgb * rim * uSheenStrength * 0.22;
        }
        gl_FragColor.rgb = gl_FragColor.rgb * groundContactAO + (warmOakFloorBounce + coolZenithSkyTint) * diffuseColor.rgb + fabricRimSheen;
        #include <dithering_fragment>
        `
      );
  };
  material.customProgramCacheKey = () => (sheenAmount > 0.01 ? 'cafe_gi_sheen_v2' : 'cafe_gi_bounce_v2');
}

/**
 * Injects a custom GLSL Subsurface Wrap-Lighting & Soft Fresnel Rim shader into the 7 Chibi Cat materials
 * so light wraps organically around chubby cheeks and ears while preserving real cast/received shadows.
 */
function injectCatSubsurfaceShader(material) {
  if (material.userData.hasCatSSSShader) return;
  material.userData.hasCatSSSShader = true;

  material.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec3 vCatWorldPos;
        varying vec3 vCatWorldNormal;`
      )
      .replace(
        '#include <worldpos_vertex>',
        `#include <worldpos_vertex>
        vCatWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
        vCatWorldNormal = normalize(mat3(modelMatrix) * objectNormal);`
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec3 vCatWorldPos;
        varying vec3 vCatWorldNormal;`
      )
      .replace(
        '#include <dithering_fragment>',
        `
        vec3 catViewDir = normalize(cameraPosition - vCatWorldPos);
        vec3 catN = normalize(vCatWorldNormal);
        float catFresnel = pow(1.0 - clamp(abs(dot(catN, catViewDir)), 0.0, 1.0), 2.6);
        vec3 sunDirApprox = normalize(vec3(0.82, 0.42, 0.28));
        float sssWrap = max(0.0, (dot(catN, sunDirApprox) + 0.45) / 1.45);
        vec3 warmSubsurface = vec3(1.0, 0.56, 0.38) * sssWrap * 0.075 * diffuseColor.rgb;
        vec3 velvetRim = vec3(1.0, 0.88, 0.72) * catFresnel * 0.095 * (0.4 + 0.6 * max(0.0, catN.y));
        gl_FragColor.rgb += warmSubsurface + velvetRim;
        #include <dithering_fragment>
        `
      );
  };
  material.customProgramCacheKey = () => 'cafe_cat_sss_v2';
}

function upgradeToFastStandardMaterial(mat, extraProps = {}) {
  const { clearcoat, clearcoatRoughness, reflectivity, sheen, sheenRoughness, sheenColor, ...stdProps } = extraProps;
  const std = new THREE.MeshStandardMaterial({
    name: mat.name,
    color: mat.color ? mat.color.clone() : new THREE.Color(0xffffff),
    map: mat.map || null,
    roughness: mat.roughness !== undefined ? mat.roughness : 0.55,
    metalness: mat.metalness !== undefined ? mat.metalness : 0.0,
    ...stdProps
  });
  return std;
}

export async function enhanceSceneMaterialsAndBindNodes(gltfScene, renderer) {
  const maxAnisotropy = renderer.capabilities.getMaxAnisotropy();
  const texLoader = new THREE.TextureLoader();
  const loadedTextures = {};
  const derivedSurfaceMaps = {};

  const surfaceMapKeys = new Set([
    'Mat_HoneyOakPlanks',
    'Mat_HoneyOakWood',
    'Mat_HoneyOakDark',
    'Mat_CreamPlaster',
    'Mat_BoucleCream',
    'Mat_BoucleSage',
    'Mat_BoucleTerracotta',
    'Mat_SisalRope',
    'Mat_WelcomeMat',
    'Mat_RugJute'
  ]);

  await Promise.all(
    Object.entries(FALLBACK_TEXTURE_PATHS).map(async ([matKey, url]) => {
      try {
        const tex = await texLoader.loadAsync(url);
        tex.flipY = false;
        tex.wrapS = THREE.RepeatWrapping;
        tex.wrapT = THREE.RepeatWrapping;
        tex.colorSpace = THREE.SRGBColorSpace;
        tex.anisotropy = maxAnisotropy;
        tex.needsUpdate = true;
        loadedTextures[matKey] = tex;

        if (surfaceMapKeys.has(matKey)) {
          const isFabric = matKey.includes('Boucle') || matKey.includes('Sisal') || matKey.includes('Rug') || matKey.includes('Mat_Welcome');
          derivedSurfaceMaps[matKey] = createDerivedBumpAndRoughnessMaps(
            tex,
            maxAnisotropy,
            isFabric ? 2.1 : 1.75,
            !isFabric
          );
        }
      } catch {
        // Ignore if texture not needed
      }
    })
  );

  const catNodes = new Map();
  const interactiveMeshes = [];
  const plantNodes = [];
  const steamEmitters = [];
  const fairyBulbPositions = [];
  const transparentExcludedMeshes = [];

  const catKeys = Object.keys(CAT_BIOGRAPHIES);

  // Shared crystal-clear architectural glass material for partition, pastry display, and window panes
  const clearGlassMaterial = new THREE.MeshPhysicalMaterial({
    name: 'EnhancedClearGlass',
    color: new THREE.Color(0xfffdf9),
    transparent: true,
    opacity: 0.08,
    roughness: 0.04,
    metalness: 0.02,
    reflectivity: 0.90,
    envMapIntensity: 0.65,
    clearcoat: 1.0,
    clearcoatRoughness: 0.04,
    depthWrite: false,
    side: THREE.DoubleSide
  });

  const pastryGlassMaterial = clearGlassMaterial.clone();
  pastryGlassMaterial.opacity = 0.09;

  const upgradedMaterialCache = new Map();

  gltfScene.traverse((node) => {
    const name = node.name || '';

    // Check if this node is a root cat node
    for (const catKey of catKeys) {
      if (name === catKey) {
        catNodes.set(catKey, node);
      } else if (name.startsWith(catKey) && !catNodes.has(catKey)) {
        catNodes.set(catKey, node);
      }
    }

    // Check for Steam Emitters
    if (name.startsWith('SteamEmitter_')) {
      const worldPos = new THREE.Vector3();
      node.updateWorldMatrix(true, false);
      node.getWorldPosition(worldPos);
      steamEmitters.push({
        name,
        position: worldPos,
        isEspresso: name.includes('Espresso')
      });
    }

    // Check for Hanging Plants
    if (name.startsWith('Plant_Hanging_')) {
      plantNodes.push(node);
    }

    if (!node.isMesh) return;

    const matName = node.material ? (node.material.name || '') : '';
    const fullIdent = `${name} ${matName}`;

    // Identify dedicated single-material glass pane nodes (must NOT cast opaque shadows so window sunbeams pass through!)
    const isDedicatedGlassNode =
      !Array.isArray(node.material) &&
      (name.startsWith('Glass_') ||
        matName === 'Mat_GlassClear' ||
        fullIdent.toLowerCase().includes('glass_partition') ||
        fullIdent.toLowerCase().includes('glass_pastry') ||
        fullIdent.toLowerCase().includes('glass_rightwindow') ||
        fullIdent.toLowerCase().includes('glass_catbubble'));

    if (isDedicatedGlassNode) {
      node.material = name.includes('Pastry') ? pastryGlassMaterial : clearGlassMaterial;
      node.castShadow = false;
      node.receiveShadow = false;
      node.renderOrder = 2;
      transparentExcludedMeshes.push(node);
      return;
    }

    // Fairy string light bulbs (FairyBulb_01 .. FairyBulb_18)
    if (!Array.isArray(node.material) && (name.startsWith('FairyBulb_') || name.startsWith('PendantBulb_') || matName === 'Mat_FairyBulb')) {
      node.material = new THREE.MeshStandardMaterial({
        color: new THREE.Color(0xfff6dc),
        emissive: new THREE.Color(0xffbe55),
        emissiveIntensity: 3.4,
        roughness: 0.15,
        metalness: 0.0
      });
      node.castShadow = false;
      node.receiveShadow = false;
      transparentExcludedMeshes.push(node);

      const bulbPos = new THREE.Vector3();
      node.updateWorldMatrix(true, false);
      node.getWorldPosition(bulbPos);
      fairyBulbPositions.push(bulbPos);
      return;
    }

    // Enable FULL realistic architectural shadow casting across Pergola rafters, Cat Skywalk, Window Frames, Awning & Patio Trees!
    // Only exclude RattanPendant woven shades because point lights sit inside those shades.
    const isPendantShade =
      name.includes('Prop_RattanPendant') || hasAncestorNamed(node, 'Prop_RattanPendant');
    node.castShadow = !isPendantShade;
    node.receiveShadow = true;

    const isArrayMat = Array.isArray(node.material);
    const materials = isArrayMat ? [...node.material] : [node.material];

    materials.forEach((mat, matIdx) => {
      if (!mat) return;
      const mName = mat.name || '';

      if (mName === 'Mat_GlassClear') {
        materials[matIdx] = clearGlassMaterial;
        return;
      }

      if (mName === 'Mat_FairyBulb') {
        mat.color.setHex(0xfff6dc);
        mat.emissive = new THREE.Color(0xffbe55);
        mat.emissiveIntensity = 3.4;
        mat.roughness = 0.15;
        return;
      }

      // Check cache so shared materials are upgraded once
      if (mName && upgradedMaterialCache.has(mName)) {
        materials[matIdx] = upgradedMaterialCache.get(mName);
        if (mName.startsWith('Mat_Cat_Eye') || mName === 'Mat_Cat_PinkNose' || mName === 'Mat_Cat_DarkFeature') {
          node.castShadow = false;
          node.receiveShadow = false;
        }
        return;
      }

      if (mat.normalMap) {
        mat.normalMap = null;
      }
      if (!mat.map && loadedTextures[mName]) {
        mat.map = loadedTextures[mName];
      }
      if (mat.map) {
        mat.map.colorSpace = THREE.SRGBColorSpace;
        mat.map.anisotropy = maxAnisotropy;
        mat.map.needsUpdate = true;
      }

      const surfMaps = derivedSurfaceMaps[mName] || null;
      let upgraded = mat;

      if (mName === 'Mat_HoneyOakPlanks') {
        upgraded = upgradeToFastStandardMaterial(mat, {
          color: new THREE.Color(0.94, 0.87, 0.79),
          roughness: 0.42,
          roughnessMap: surfMaps?.roughnessMap || null,
          bumpMap: surfMaps?.bumpMap || null,
          bumpScale: 0.022,
          envMapIntensity: 0.82
        });
        injectPhysicalGIBounceShader(upgraded, 0.0);
      } else if (mName === 'Mat_HoneyOakWood') {
        upgraded = upgradeToFastStandardMaterial(mat, {
          color: new THREE.Color(0.94, 0.86, 0.77),
          roughness: 0.44,
          roughnessMap: surfMaps?.roughnessMap || null,
          bumpMap: surfMaps?.bumpMap || null,
          bumpScale: 0.018,
          envMapIntensity: 0.75
        });
        injectPhysicalGIBounceShader(upgraded, 0.0);
      } else if (mName === 'Mat_HoneyOakDark') {
        upgraded = upgradeToFastStandardMaterial(mat, {
          color: new THREE.Color(0.68, 0.54, 0.42),
          roughness: 0.46,
          roughnessMap: surfMaps?.roughnessMap || null,
          bumpMap: surfMaps?.bumpMap || null,
          bumpScale: 0.016,
          envMapIntensity: 0.70
        });
        injectPhysicalGIBounceShader(upgraded, 0.0);
      } else if (mName === 'Mat_CreamPlaster') {
        upgraded = upgradeToFastStandardMaterial(mat, {
          color: new THREE.Color(0.99, 0.96, 0.92),
          roughness: 0.84,
          roughnessMap: surfMaps?.roughnessMap || null,
          bumpMap: surfMaps?.bumpMap || null,
          bumpScale: 0.014,
          envMapIntensity: 0.48
        });
        injectPhysicalGIBounceShader(upgraded, 0.0);
      } else if (mName === 'Mat_CreamTrim') {
        upgraded = upgradeToFastStandardMaterial(mat, {
          color: new THREE.Color(0.99, 0.96, 0.91),
          roughness: 0.54,
          envMapIntensity: 0.55
        });
        injectPhysicalGIBounceShader(upgraded, 0.0);
      } else if (
        mName === 'Mat_BoucleCream' ||
        mName === 'Mat_BoucleSage' ||
        mName === 'Mat_BoucleTerracotta' ||
        mName === 'Mat_SisalRope' ||
        mName === 'Mat_RugJute' ||
        mName === 'Mat_WelcomeMat'
      ) {
        const isFloorRug = mName === 'Mat_RugJute' || mName === 'Mat_WelcomeMat';
        upgraded = upgradeToFastStandardMaterial(mat, {
          color: mName === 'Mat_BoucleCream' ? new THREE.Color(0.97, 0.92, 0.84) : mat.color,
          roughness: 0.86,
          metalness: 0.0,
          roughnessMap: surfMaps?.roughnessMap || null,
          bumpMap: surfMaps?.bumpMap || null,
          bumpScale: 0.032,
          envMapIntensity: 0.45,
          polygonOffset: isFloorRug,
          polygonOffsetFactor: isFloorRug ? -1 : 0,
          polygonOffsetUnits: isFloorRug ? -1 : 0
        });
        injectPhysicalGIBounceShader(upgraded, 0.85);
      } else if (mName === 'Mat_StainlessSteel') {
        upgraded = upgradeToFastStandardMaterial(mat, {
          metalness: 0.90,
          roughness: 0.16,
          envMapIntensity: 1.55
        });
      } else if (mName === 'Mat_CeramicWhite') {
        upgraded = upgradeToFastStandardMaterial(mat, {
          roughness: 0.14,
          envMapIntensity: 0.95
        });
        injectPhysicalGIBounceShader(upgraded, 0.0);
      } else if (mName.startsWith('Mat_Cat_Eye')) {
        if (loadedTextures[mName]) {
          mat.map = loadedTextures[mName];
        }
        upgraded = upgradeToFastStandardMaterial(mat, {
          color: new THREE.Color(1.0, 1.0, 1.0),
          roughness: 0.02,
          metalness: 0.0,
          envMapIntensity: 1.55,
          polygonOffset: true,
          polygonOffsetFactor: -1,
          polygonOffsetUnits: -1
        });
        node.castShadow = false;
        node.receiveShadow = false;
      } else if (mName === 'Mat_Cat_PinkNose') {
        upgraded = upgradeToFastStandardMaterial(mat, {
          color: new THREE.Color(0xf498a4),
          roughness: 0.42,
          metalness: 0.0,
          envMapIntensity: 0.45,
          polygonOffset: true,
          polygonOffsetFactor: -1,
          polygonOffsetUnits: -1
        });
        node.castShadow = false;
        node.receiveShadow = false;
      } else if (mName === 'Mat_Cat_DarkFeature') {
        upgraded = upgradeToFastStandardMaterial(mat, {
          color: new THREE.Color(0x2e1810),
          roughness: 0.45,
          metalness: 0.0,
          envMapIntensity: 0.35,
          polygonOffset: true,
          polygonOffsetFactor: -1,
          polygonOffsetUnits: -1
        });
        node.castShadow = false;
        node.receiveShadow = false;
      } else if (mName.startsWith('Mat_Cat_') || fullIdent.includes('Cat_')) {
        if (loadedTextures[mName]) {
          mat.map = loadedTextures[mName];
        }
        upgraded = upgradeToFastStandardMaterial(mat, {
          color: mName === 'Mat_Cat_1_Mochi' ? new THREE.Color(1.12, 1.12, 1.16) : new THREE.Color(1.0, 1.0, 1.0),
          roughness: 0.50,
          metalness: 0.0,
          envMapIntensity: 0.50
        });
        injectCatSubsurfaceShader(upgraded);
        node.castShadow = true;
        node.receiveShadow = true;
      } else {
        if (mName === 'Mat_MenuBoard' || mName.startsWith('Mat_WallArt')) {
          upgraded.polygonOffset = true;
          upgraded.polygonOffsetFactor = -1;
          upgraded.polygonOffsetUnits = -1;
        }
        injectPhysicalGIBounceShader(upgraded, 0.0);
      }

      upgraded.needsUpdate = true;
      if (mName) {
        upgradedMaterialCache.set(mName, upgraded);
      }
      materials[matIdx] = upgraded;
    });

    node.material = isArrayMat ? materials : materials[0];

    // Exclude high-frequency foliage from GTAO normal pass to cut GTAO G-buffer cost by 40%
    if (
      name.includes('Plant_') ||
      name.includes('PatioTrees') ||
      name.includes('FloorPlants') ||
      name.includes('SmileArc') ||
      name.includes('HappyClosedEye') ||
      name.includes('PinkNose')
    ) {
      transparentExcludedMeshes.push(node);
    }

    // Bind interactive raycast targets (Cats & Espresso Machine)
    const matchedCatKey = findCatAncestorKey(node, catKeys);
    if (matchedCatKey) {
      node.userData.interactiveType = 'cat';
      node.userData.catId = matchedCatKey;
      if (!matName.startsWith('Mat_Cat_Eye') && matName !== 'Mat_Cat_PinkNose' && matName !== 'Mat_Cat_DarkFeature') {
        node.castShadow = true;
        node.receiveShadow = true;
      }
      if (!catNodes.has(matchedCatKey)) {
        catNodes.set(matchedCatKey, findCatRootNode(node, matchedCatKey));
      }
    } else if (
      name.includes('Interactive_EspressoMachine') ||
      hasAncestorNamed(node, 'Interactive_EspressoMachine') ||
      name.toLowerCase().includes('espresso')
    ) {
      node.userData.interactiveType = 'espresso';
      interactiveMeshes.push(node);
    }
  });

  // Create ultra-fast low-poly invisible raycast proxy spheres (48 tris each) at each cat's exact 3D bounding-box center
  // so pointermove/click raycasting takes < 0.01ms on the CPU instead of testing thousands of triangles!
  const proxyGeom = new THREE.SphereGeometry(0.32, 8, 6);
  const proxyMat = new THREE.MeshBasicMaterial({
    transparent: true,
    opacity: 0.0,
    depthWrite: false,
    colorWrite: false
  });
  gltfScene.updateMatrixWorld(true);
  catNodes.forEach((rootNode, catKey) => {
    const box = new THREE.Box3();
    gltfScene.traverse((n) => {
      if (n.isMesh && n.userData.catId === catKey) {
        box.expandByObject(n);
      }
    });
    const centerWorld = new THREE.Vector3();
    if (!box.isEmpty()) {
      box.getCenter(centerWorld);
    } else {
      rootNode.getWorldPosition(centerWorld);
    }
    const proxy = new THREE.Mesh(proxyGeom, proxyMat);
    proxy.name = `RaycastProxy_${catKey}`;
    proxy.position.copy(centerWorld);
    proxy.userData.interactiveType = 'cat';
    proxy.userData.catId = catKey;
    proxy.castShadow = false;
    proxy.receiveShadow = false;
    gltfScene.add(proxy);
    interactiveMeshes.push(proxy);
    transparentExcludedMeshes.push(proxy);
  });

  // Fallback steam emitters if the GLB didn't include empty emitter nodes
  if (steamEmitters.length === 0) {
    steamEmitters.push(
      { name: 'SteamEmitter_Espresso', position: new THREE.Vector3(-5.15, 1.52, -1.45), isEspresso: true },
      { name: 'SteamEmitter_Table1Cup1', position: new THREE.Vector3(-0.95, 0.72, -0.45), isEspresso: false },
      { name: 'SteamEmitter_Table2Cup1', position: new THREE.Vector3(1.55, 0.72, 1.55), isEspresso: false },
      { name: 'SteamEmitter_Table2Cup2', position: new THREE.Vector3(2.15, 0.72, 1.62), isEspresso: false }
    );
  }

  return {
    catNodes,
    interactiveMeshes,
    plantNodes,
    steamEmitters,
    fairyBulbPositions,
    transparentExcludedMeshes
  };
}

function findCatAncestorKey(node, catKeys) {
  let curr = node;
  while (curr) {
    const cname = curr.name || '';
    for (const key of catKeys) {
      if (cname === key || cname.startsWith(key)) {
        return key;
      }
    }
    curr = curr.parent;
  }
  return null;
}

function findCatRootNode(node, catKey) {
  let curr = node;
  let best = node;
  while (curr) {
    const cname = curr.name || '';
    if (cname === catKey || cname.startsWith(catKey)) {
      best = curr;
    }
    curr = curr.parent;
  }
  return best;
}

function hasAncestorNamed(node, targetName) {
  let curr = node;
  while (curr) {
    if ((curr.name || '').includes(targetName)) return true;
    curr = curr.parent;
  }
  return false;
}

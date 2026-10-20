import * as THREE from 'three';

export const LIGHTING_PRESETS = {
  golden_hour: {
    id: 'golden_hour',
    label: '🌅 Golden Hour',
    sunIntensity: 2.75,
    warmth: 0.78,
    sunElevation: 22,
    sunAzimuth: 18,
    sunbeams: 1.00,
    ambientFill: 0.48,
    aoIntensity: 0.88,
    cafeLamps: 1.15,
    bloom: 0.12,
    exposure: 1.00
  },
  morning: {
    id: 'morning',
    label: '☀️ Sunlit Morning',
    sunIntensity: 2.55,
    warmth: 0.38,
    sunElevation: 35,
    sunAzimuth: 22,
    sunbeams: 0.75,
    ambientFill: 0.68,
    aoIntensity: 0.82,
    cafeLamps: 0.60,
    bloom: 0.09,
    exposure: 1.02
  },
  twilight: {
    id: 'twilight',
    label: '🕯️ Cozy Twilight',
    sunIntensity: 1.35,
    warmth: 0.94,
    sunElevation: 15,
    sunAzimuth: 14,
    sunbeams: 0.65,
    ambientFill: 0.34,
    aoIntensity: 0.95,
    cafeLamps: 1.80,
    bloom: 0.18,
    exposure: 0.96
  },
  studio: {
    id: 'studio',
    label: '🎨 Soft Studio',
    sunIntensity: 2.10,
    warmth: 0.52,
    sunElevation: 30,
    sunAzimuth: 24,
    sunbeams: 0.60,
    ambientFill: 0.72,
    aoIntensity: 0.78,
    cafeLamps: 0.95,
    bloom: 0.08,
    exposure: 1.00
  }
};

/**
 * Builds a physical Golden-Hour Sky + Oak Floor Bounce environment scene for PMREM IBL
 * so metallic surfaces, glass, wood clearcoat, and cat eyes reflect a cool twilight zenith sky
 * paired with a warm golden horizon on +X and warm oak bounce on -Y.
 */
function createGoldenHourPMREMEnvironment(renderer) {
  const pmremGenerator = new THREE.PMREMGenerator(renderer);
  pmremGenerator.compileCubemapShader();

  const envScene = new THREE.Scene();

  // Outer sky dome with custom vertex-colored gradient (Cool 6800K zenith -> Warm 3200K horizon -> Oak ground bounce)
  const domeGeom = new THREE.SphereGeometry(20, 32, 24);
  const posAttr = domeGeom.getAttribute('position');
  const colors = new Float32Array(posAttr.count * 3);
  const cZenith = new THREE.Color(0x88a4d0);     // Cool twilight blue-slate zenith sky bounce
  const cHorizon = new THREE.Color(0xf6d4a8);    // Warm ivory-gold horizon
  const cSunSide = new THREE.Color(0xffb868);    // Golden sun glow from +X right window
  const cGround = new THREE.Color(0x8e5c34);     // Warm honey-oak floor bounce below
  const tmpColor = new THREE.Color();

  for (let i = 0; i < posAttr.count; i++) {
    const x = posAttr.getX(i) / 20.0;
    const y = posAttr.getY(i) / 20.0;
    if (y >= 0) {
      tmpColor.copy(cHorizon).lerp(cZenith, Math.pow(y, 0.65));
      const sunWeight = Math.max(0, x) * (1.0 - Math.abs(y) * 0.65);
      tmpColor.lerp(cSunSide, sunWeight * 0.65);
    } else {
      tmpColor.copy(cHorizon).lerp(cGround, Math.min(1.0, Math.pow(-y, 0.55)));
    }
    colors[i * 3 + 0] = tmpColor.r;
    colors[i * 3 + 1] = tmpColor.g;
    colors[i * 3 + 2] = tmpColor.b;
  }
  domeGeom.setAttribute('color', new THREE.BufferAttribute(colors, 3));

  const domeMat = new THREE.MeshBasicMaterial({
    vertexColors: true,
    side: THREE.BackSide
  });
  envScene.add(new THREE.Mesh(domeGeom, domeMat));

  // Emissive area panels for crisp specular eye catchlights & espresso chrome highlights
  const sunPanel = new THREE.Mesh(
    new THREE.PlaneGeometry(7, 5),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(0xffe4b5).multiplyScalar(3.2), side: THREE.DoubleSide })
  );
  sunPanel.position.set(14, 5.5, 2.5);
  sunPanel.lookAt(0, 0, 0);
  envScene.add(sunPanel);

  const skyPanel = new THREE.Mesh(
    new THREE.PlaneGeometry(12, 10),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(0xdce8fa).multiplyScalar(1.3), side: THREE.DoubleSide })
  );
  skyPanel.position.set(-4, 15, 4);
  skyPanel.lookAt(0, 0, 0);
  envScene.add(skyPanel);

  const envTexture = pmremGenerator.fromScene(envScene, 0.035).texture;
  domeGeom.dispose();
  domeMat.dispose();
  pmremGenerator.dispose();
  return envTexture;
}

/**
 * Computes physically contrasted direct sunlight vs. indirect sky-dome shadow colors.
 * Crucial for real Global Illumination: warm direct sunlight (~3200K) MUST be paired with
 * cooler/neutral sky-dome ambient shadow fill (~6800K) + warm wood ground bounce so shadows
 * never look like a monochrome orange tint filter.
 */
function sampleWarmthPalette(warmth) {
  const w = THREE.MathUtils.clamp(warmth, 0, 1);

  // Direct Sun: Crisp Daylight (0.0) -> Warm Afternoon (0.5) -> Golden Hour Amber (1.0)
  const sunCool = new THREE.Color(0xfff8ee);
  const sunMid = new THREE.Color(0xffe0ac);
  const sunGold = new THREE.Color(0xffb45c);

  const spotCool = new THREE.Color(0xfff2de);
  const spotMid = new THREE.Color(0xffd088);
  const spotGold = new THREE.Color(0xffa244);

  // Indirect Sky Bounce: Cool-neutral sky dome so shadows have authentic cool/warm GI separation!
  const skyCool = new THREE.Color(0xdce9fa);
  const skyMid = new THREE.Color(0xd2e1f6);
  const skyGold = new THREE.Color(0xc6d8f2);

  // Upward Ground Bounce: Warm honey-oak floor reflection
  const groundCool = new THREE.Color(0xc9a882);
  const groundMid = new THREE.Color(0xb88656);
  const groundGold = new THREE.Color(0xa66c38);

  const sunColor = new THREE.Color();
  const spotColor = new THREE.Color();
  const skyColor = new THREE.Color();
  const groundColor = new THREE.Color();

  if (w < 0.5) {
    const t = w * 2.0;
    sunColor.lerpColors(sunCool, sunMid, t);
    spotColor.lerpColors(spotCool, spotMid, t);
    skyColor.lerpColors(skyCool, skyMid, t);
    groundColor.lerpColors(groundCool, groundMid, t);
  } else {
    const t = (w - 0.5) * 2.0;
    sunColor.lerpColors(sunMid, sunGold, t);
    spotColor.lerpColors(spotMid, spotGold, t);
    skyColor.lerpColors(skyMid, skyGold, t);
    groundColor.lerpColors(groundMid, groundGold, t);
  }

  return { sunColor, spotColor, skyColor, groundColor };
}

export function setupCafeLighting(scene, renderer) {
  // 1. Physical Golden-Hour Sky + Oak Bounce PMREM Environment
  scene.environment = createGoldenHourPMREMEnvironment(renderer);
  scene.environmentIntensity = 0.52;

  // 2. Clean Neutral Architectural Gallery Studio Background (zero artificial orange filter tint!)
  const bgCanvas = document.createElement('canvas');
  bgCanvas.width = 512;
  bgCanvas.height = 512;
  const bgCtx = bgCanvas.getContext('2d');
  const bgTex = new THREE.CanvasTexture(bgCanvas);
  bgTex.colorSpace = THREE.SRGBColorSpace;

  function drawStudioBackdrop() {
    const bgGrad = bgCtx.createRadialGradient(256, 250, 40, 256, 256, 300);
    bgGrad.addColorStop(0.0, '#c2b5a6');
    bgGrad.addColorStop(0.6, '#afa190');
    bgGrad.addColorStop(1.0, '#928372');
    bgCtx.fillStyle = bgGrad;
    bgCtx.fillRect(0, 0, 512, 512);
    bgTex.needsUpdate = true;
  }
  drawStudioBackdrop();
  scene.background = bgTex;

  const lightsGroup = new THREE.Group();
  lightsGroup.name = 'CafeLightingRig';
  scene.add(lightsGroup);

  // 3. Cool-Sky vs. Warm-Oak Hemisphere GI Bounce Light (absorbs top & studio fill into 1 light)
  const hemiLight = new THREE.HemisphereLight(0xcadbf4, 0xaa703c, 0.62);
  hemiLight.position.set(0, 10, 0);
  lightsGroup.add(hemiLight);

  // 4. Primary Golden-Hour Sun Directional Light (Single 2048x2048 cached PCFSoftShadowMap)
  const sunLight = new THREE.DirectionalLight(0xffbd6a, 3.15);
  sunLight.position.set(12.2, 5.1, 3.8);
  sunLight.target.position.set(0.0, 0.75, -0.5);
  sunLight.castShadow = true;

  sunLight.shadow.mapSize.width = 2048;
  sunLight.shadow.mapSize.height = 2048;
  sunLight.shadow.camera.near = 2.5;
  sunLight.shadow.camera.far = 24.5;
  const d = 7.25;
  sunLight.shadow.camera.left = -d;
  sunLight.shadow.camera.right = d;
  sunLight.shadow.camera.top = d;
  sunLight.shadow.camera.bottom = -d;
  sunLight.shadow.bias = -0.00028;
  sunLight.shadow.normalBias = 0.014;
  sunLight.shadow.radius = 2.0;

  lightsGroup.add(sunLight);
  lightsGroup.add(sunLight.target);

  // 5. Consolidated Interior Café Lamps (2 Analytic PointLights instead of 10+ PointLights/SpotLights!)
  const cafeLampLights = [];

  // Barista Zone & Rattan Pendants Analytic PointLight
  const baristaLight = new THREE.PointLight(0xffc97a, 2.35, 8.6, 1.35);
  baristaLight.position.set(-3.85, 2.45, 0.15);
  baristaLight.castShadow = false;
  baristaLight.userData.baseIntensity = 2.35;
  lightsGroup.add(baristaLight);
  cafeLampLights.push(baristaLight);

  // Back-Wall Fairy Lights & Lounge Warm Glow Analytic PointLight
  const loungeLampLight = new THREE.PointLight(0xffbe64, 1.95, 9.2, 1.35);
  loungeLampLight.position.set(0.85, 2.85, -1.65);
  loungeLampLight.castShadow = false;
  loungeLampLight.userData.baseIntensity = 1.95;
  lightsGroup.add(loungeLampLight);
  cafeLampLights.push(loungeLampLight);

  // 6. Smooth Feathered Contact Shadow Plane under the 12.0m x 7.6m Diorama Slab
  const shadowCanvas = document.createElement('canvas');
  shadowCanvas.width = 512;
  shadowCanvas.height = 512;
  const sCtx = shadowCanvas.getContext('2d');
  sCtx.clearRect(0, 0, 512, 512);
  sCtx.filter = 'blur(26px)';
  sCtx.fillStyle = 'rgba(36, 22, 12, 0.54)';
  sCtx.fillRect(58, 68, 396, 376);

  const shadowTex = new THREE.CanvasTexture(shadowCanvas);
  const backdropGeom = new THREE.PlaneGeometry(15.2, 10.2);
  const backdropMat = new THREE.MeshBasicMaterial({
    map: shadowTex,
    transparent: true,
    depthWrite: false
  });
  const backdropMesh = new THREE.Mesh(backdropGeom, backdropMat);
  backdropMesh.rotation.x = -Math.PI / 2;
  backdropMesh.position.set(-0.32, -0.168, 0.28);
  backdropMesh.name = 'StudioBackdropPlane';
  scene.add(backdropMesh);

  // Current live lighting state (starts at Golden Hour default)
  const currentState = { ...LIGHTING_PRESETS.golden_hour };

  function applyLightingSettings(partialState = {}) {
    Object.assign(currentState, partialState);

    const { sunColor, skyColor, groundColor } = sampleWarmthPalette(currentState.warmth);

    // Update sun color + intensity (scaled to account for consolidated single sun light)
    sunLight.color.copy(sunColor);
    sunLight.intensity = currentState.sunIntensity * 1.22;

    // Compute sun position from elevation (deg) and azimuth (deg)
    const elevRad = THREE.MathUtils.degToRad(THREE.MathUtils.clamp(currentState.sunElevation, 8, 68));
    const azimRad = THREE.MathUtils.degToRad(THREE.MathUtils.clamp(currentState.sunAzimuth, -40, 60));

    const sunDist = 13.8;
    const horizDist = sunDist * Math.cos(elevRad);
    const sx = horizDist * Math.cos(azimRad);
    const sy = Math.max(2.2, sunDist * Math.sin(elevRad));
    const sz = horizDist * Math.sin(azimRad);

    sunLight.position.set(sx, sy, sz);
    sunLight.target.position.set(0.0, 0.75, -0.5);
    sunLight.updateMatrixWorld();
    sunLight.target.updateMatrixWorld();

    // Update cool-sky vs. warm-ground hemisphere GI bounce
    hemiLight.color.copy(skyColor);
    hemiLight.groundColor.copy(groundColor);
    hemiLight.intensity = currentState.ambientFill * 1.32;

    scene.environmentIntensity = THREE.MathUtils.clamp(0.36 + currentState.ambientFill * 0.44, 0.26, 0.76);

    // Update interior café lamps & fairy lights
    cafeLampLights.forEach((light) => {
      light.intensity = light.userData.baseIntensity * currentState.cafeLamps;
    });

    // Request a single shadow map re-render whenever lighting parameters change
    if (renderer && renderer.shadowMap) {
      renderer.shadowMap.needsUpdate = true;
    }

    return { ...currentState };
  }

  // Initialize with Golden Hour default
  applyLightingSettings(LIGHTING_PRESETS.golden_hour);

  return {
    sunLight,
    hemiLight,
    baristaLight,
    loungeLampLight,
    cafeLampLights,
    backdropMesh,
    currentState,
    applyLightingSettings
  };
}

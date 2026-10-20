import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';

import { CAMERA_PRESETS, CAT_BIOGRAPHIES } from './ui/catData.js';
import { setupCafeLighting, LIGHTING_PRESETS } from './scene/lighting.js';
import { enhanceSceneMaterialsAndBindNodes } from './scene/materials.js';
import { CafeProceduralAnimator } from './scene/animations.js';
import { CafeAtmosphereEffects } from './effects/particles.js';
import { CafeAudioSynthesizer } from './interactions/audio.js';

class CatCafeDioramaApp {
  constructor() {
    this.container = document.getElementById('canvas-container');
    this.isLoaded = false;
    this.selectedCatId = null;
    this.interactiveMeshes = [];
    this.transparentExcludedMeshes = [];
    this.catNodes = new Map();

    // URL query flags
    const params = new URLSearchParams(window.location.search);
    if (params.get('screenshot') === '1' || params.get('hud') === 'clean') {
      document.body.classList.add('clean-hud');
    }

    this.initRendererAndScene();
    this.initPostProcessing();
    this.initControls();

    this.lighting = setupCafeLighting(this.scene, this.renderer);
    this.animator = new CafeProceduralAnimator();
    this.atmosphere = new CafeAtmosphereEffects(this.scene);
    this.audio = new CafeAudioSynthesizer();

    this.raycaster = new THREE.Raycaster();
    this.pointer = new THREE.Vector2();
    this.pointerDownPos = new THREE.Vector2();

    // Smooth camera transition state
    this.camTransition = null;

    this.bindUIEvents();
    this.applyLightingPreset('golden_hour', false);
    this.loadCafeModel();

    this.clock = new THREE.Clock();
    this.animate = this.animate.bind(this);
    requestAnimationFrame(this.animate);
  }

  initRendererAndScene() {
    this.scene = new THREE.Scene();

    const master = CAMERA_PRESETS.master;
    this.camera = new THREE.PerspectiveCamera(
      master.fov,
      window.innerWidth / window.innerHeight,
      0.35,
      48
    );
    this.camera.position.set(...master.position);

    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: 'high-performance',
      preserveDrawingBuffer: true
    });
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.shadowMap.autoUpdate = false;
    this.renderer.shadowMap.needsUpdate = true;
    this.renderer.toneMapping = THREE.AgXToneMapping;
    this.renderer.toneMappingExposure = 1.00;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;

    this.container.appendChild(this.renderer.domElement);
  }

  initPostProcessing() {
    const pixelRatio = this.renderer.getPixelRatio();
    const width = Math.round(window.innerWidth * pixelRatio);
    const height = Math.round(window.innerHeight * pixelRatio);

    const renderTarget = new THREE.WebGLRenderTarget(width, height, {
      samples: 2,
      type: THREE.HalfFloatType
    });

    this.composer = new EffectComposer(this.renderer, renderTarget);
    const renderPass = new RenderPass(this.scene, this.camera);
    this.composer.addPass(renderPass);

    // Half-resolution Ground-Truth Ambient Occlusion (GTAO) + Bilateral Poisson Denoiser
    // (6x-8x faster on Retina displays while preserving physical contact shadows & crevice GI)
    const aoWidth = Math.max(1, Math.floor(window.innerWidth * 0.55));
    const aoHeight = Math.max(1, Math.floor(window.innerHeight * 0.55));
    this.gtaoPass = new GTAOPass(this.scene, this.camera, aoWidth, aoHeight);
    this.gtaoPass.output = GTAOPass.OUTPUT.Default;
    this.gtaoPass.blendIntensity = 0.88;
    this.gtaoPass.updateGtaoMaterial({
      radius: 0.42,
      distanceExponent: 1.65,
      thickness: 1.15,
      scale: 1.15,
      samples: 6,
      distanceFallOff: 0.85
    });
    this.gtaoPass.updatePdMaterial({
      lumaPhi: 10,
      depthPhi: 2,
      normalPhi: 3,
      radius: 4,
      rings: 2,
      samples: 6
    });

    // Exclude transparent glass, foliage, steam sprites, fairy glow halos & volumetric rays from the GTAO G-buffer pass
    const origGtaoRender = this.gtaoPass.render.bind(this.gtaoPass);
    this.gtaoPass.render = (renderer, writeBuffer, readBuffer, deltaTime, maskActive) => {
      const hiddenList = [];
      const hideObj = (obj) => {
        if (obj && obj.visible) {
          obj.visible = false;
          hiddenList.push(obj);
        }
      };

      if (this.transparentExcludedMeshes) {
        for (const m of this.transparentExcludedMeshes) hideObj(m);
      }
      if (this.atmosphere) {
        hideObj(this.atmosphere.sunbeamGroup);
        hideObj(this.atmosphere.fairyGlowGroup);
        if (this.atmosphere.dustPoints) hideObj(this.atmosphere.dustPoints);
        for (const c of this.atmosphere.steamClouds) hideObj(c.group);
      }
      if (this.lighting) {
        hideObj(this.lighting.backdropMesh);
      }

      const prevBackground = this.scene.background;
      this.scene.background = null;

      origGtaoRender(renderer, writeBuffer, readBuffer, deltaTime, maskActive);

      this.scene.background = prevBackground;
      for (const obj of hiddenList) {
        obj.visible = true;
      }
    };

    this.composer.addPass(this.gtaoPass);

    // Half-res filmic bloom that highlights fairy bulbs & sunlit speculars without blowing out cream plaster
    this.bloomPass = new UnrealBloomPass(
      new THREE.Vector2(aoWidth, aoHeight),
      0.12, // strength
      0.40, // radius
      0.92  // high threshold
    );
    this.composer.addPass(this.bloomPass);

    const outputPass = new OutputPass();
    this.composer.addPass(outputPass);
  }

  initControls() {
    const master = CAMERA_PRESETS.master;
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.target.set(...master.target);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.065;
    this.controls.maxPolarAngle = Math.PI / 2 - 0.03;
    this.controls.minPolarAngle = 0.15;
    this.controls.minDistance = 2.0;
    this.controls.maxDistance = 26.0;
    this.controls.update();
  }

  loadCafeModel() {
    const loadingBar = document.getElementById('loading-bar-fill');
    const loadingStatus = document.getElementById('loading-status');
    const loadingOverlay = document.getElementById('loading-overlay');

    const loader = new GLTFLoader();
    const cacheBuster = `?t=${Date.now()}`;

    loader.load(
      `/models/cat_cafe.glb${cacheBuster}`,
      async (gltf) => {
        if (this.loadedRoot) {
          this.scene.remove(this.loadedRoot);
        }
        this.loadedRoot = gltf.scene;
        this.scene.add(this.loadedRoot);

        const bound = await enhanceSceneMaterialsAndBindNodes(this.loadedRoot, this.renderer);
        this.catNodes = bound.catNodes;
        this.interactiveMeshes = bound.interactiveMeshes;
        this.transparentExcludedMeshes = bound.transparentExcludedMeshes || [];

        this.animator.bindSceneNodes(bound.catNodes, bound.plantNodes);
        this.atmosphere.registerSteamEmitters(bound.steamEmitters);
        this.atmosphere.registerFairyBulbs(bound.fairyBulbPositions);

        // Render the static directional shadow map once now that all architecture & cats are in the scene
        this.renderer.shadowMap.needsUpdate = true;

        if (loadingBar) loadingBar.style.width = '100%';
        if (loadingStatus) loadingStatus.textContent = 'Welcome to Le Petit Chaton!';
        if (loadingOverlay) {
          loadingOverlay.classList.add('loaded');
          loadingOverlay.style.display = 'none';
        }

        this.isLoaded = true;
      },
      (xhr) => {
        if (xhr.total > 0 && loadingBar) {
          const pct = Math.min(95, Math.round((xhr.loaded / xhr.total) * 100));
          loadingBar.style.width = `${ Math.max(25, pct) }%`;
        }
      },
      (err) => {
        console.warn('Waiting for /models/cat_cafe.glb...', err);
        if (loadingStatus) {
          loadingStatus.textContent = 'Waiting for cat_cafe.glb export...';
        }
      }
    );
  }

  flyToCamera(position, target, fov = 30.5, immediate = false) {
    if (immediate) {
      this.camTransition = null;
      this.camera.position.set(...position);
      this.controls.target.set(...target);
      this.camera.fov = fov;
      this.camera.updateProjectionMatrix();
      this.controls.update();
      return;
    }

    this.camTransition = {
      startPos: this.camera.position.clone(),
      endPos: new THREE.Vector3(...position),
      startTarget: this.controls.target.clone(),
      endTarget: new THREE.Vector3(...target),
      startFov: this.camera.fov,
      endFov: fov,
      elapsed: 0,
      duration: 0.95
    };
  }

  setPreset(presetKey, immediate = false) {
    const preset = CAMERA_PRESETS[presetKey];
    if (!preset) return;

    document.querySelectorAll('.preset-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.preset === presetKey);
    });

    // Clear cat selection when returning to a room preset
    this.closeBiographyCard();
    this.flyToCamera(preset.position, preset.target, preset.fov, immediate);
  }

  selectCat(catId, immediate = false) {
    const bio = CAT_BIOGRAPHIES[catId];
    if (!bio) return;

    this.selectedCatId = catId;

    // Highlight active cat pill
    document.querySelectorAll('.cat-pill').forEach((pill) => {
      pill.classList.toggle('active', pill.dataset.catId === catId);
    });
    document.querySelectorAll('.preset-btn').forEach((btn) => {
      btn.classList.remove('active');
    });

    // Populate Cat Biography Modal
    const card = document.getElementById('cat-bio-card');
    const avatar = document.getElementById('bio-avatar');
    document.getElementById('bio-number-badge').textContent = `Resident Cat #${bio.number}`;
    document.getElementById('bio-name').textContent = bio.name;
    document.getElementById('bio-breed').textContent = bio.breed;
    document.getElementById('bio-spot').textContent = bio.spot;
    document.getElementById('bio-description').textContent = bio.description;
    document.getElementById('bio-treat').textContent = bio.treat;
    document.getElementById('bio-temperament').textContent = bio.temperament;
    document.getElementById('bio-hearts-count').textContent = `${bio.affection}%`;
    document.getElementById('bio-affection-fill').style.width = `${bio.affection}%`;

    avatar.className = `bio-avatar ${bio.coatClass}`;
    card.classList.remove('hidden');

    // Trigger purr + pet animation
    this.animator.triggerCatPetReaction(catId);
    this.audio.playPurrAndChime();

    // Determine dynamic target if node exists in scene, or fallback to preset coords
    let targetCoords = bio.cameraTarget;
    const catNode = this.catNodes.get(catId);
    if (catNode) {
      const box = new THREE.Box3().setFromObject(catNode);
      if (!box.isEmpty()) {
        const center = new THREE.Vector3();
        box.getCenter(center);
        targetCoords = [center.x, center.y + 0.05, center.z];
      }
    }

    this.flyToCamera(bio.cameraPos, targetCoords, 30, immediate);
  }

  closeBiographyCard() {
    this.selectedCatId = null;
    const card = document.getElementById('cat-bio-card');
    if (card) card.classList.add('hidden');
    document.querySelectorAll('.cat-pill').forEach((pill) => {
      pill.classList.remove('active');
    });
  }

  triggerEspresso() {
    this.atmosphere.triggerEspressoSteamBurst();
    this.audio.playEspressoSteam();
    this.showToast('☕ Fresh golden-crema espresso shot pulled!');
  }

  showToast(message) {
    const banner = document.getElementById('toast-banner');
    const text = document.getElementById('toast-text');
    if (!banner || !text) return;
    text.textContent = message;
    banner.classList.remove('hidden');
    clearTimeout(this.toastTimeout);
    this.toastTimeout = setTimeout(() => {
      banner.classList.add('hidden');
    }, 2400);
  }

  setCleanHud(clean) {
    document.body.classList.toggle('clean-hud', clean);
  }

  toggleLightingPanel(forceOpen) {
    const panel = document.getElementById('lighting-panel');
    const btn = document.getElementById('btn-lighting-toggle');
    if (!panel) return;
    const isOpen = typeof forceOpen === 'boolean' ? forceOpen : panel.classList.contains('hidden');
    panel.classList.toggle('hidden', !isOpen);
    if (btn) btn.classList.toggle('active', isOpen);
  }

  formatWarmthKelvin(warmth01) {
    const pct = Math.round(warmth01 * 100);
    const kelvin = Math.round(5800 - warmth01 * 3400);
    return `${pct}% · ${kelvin}K`;
  }

  syncLightingSlidersUI(state) {
    const setSlider = (id, valId, val, text) => {
      const input = document.getElementById(id);
      const badge = document.getElementById(valId);
      if (input) input.value = String(val);
      if (badge) badge.textContent = text;
    };

    const aoVal = state.aoIntensity !== undefined ? state.aoIntensity : 0.88;
    setSlider('ctrl-sun-intensity', 'val-sun-intensity', state.sunIntensity, state.sunIntensity.toFixed(2));
    setSlider('ctrl-warmth', 'val-warmth', Math.round(state.warmth * 100), this.formatWarmthKelvin(state.warmth));
    setSlider('ctrl-sun-elevation', 'val-sun-elevation', Math.round(state.sunElevation), `${Math.round(state.sunElevation)}°`);
    setSlider('ctrl-sun-azimuth', 'val-sun-azimuth', Math.round(state.sunAzimuth), `${Math.round(state.sunAzimuth)}°`);
    setSlider('ctrl-sunbeams', 'val-sunbeams', state.sunbeams, `${state.sunbeams.toFixed(2)}×`);
    setSlider('ctrl-ambient', 'val-ambient', state.ambientFill, state.ambientFill.toFixed(2));
    setSlider('ctrl-ao-intensity', 'val-ao-intensity', aoVal, aoVal.toFixed(2));
    setSlider('ctrl-cafe-lamps', 'val-cafe-lamps', state.cafeLamps, `${state.cafeLamps.toFixed(2)}×`);
    setSlider('ctrl-exposure', 'val-exposure', state.exposure, state.exposure.toFixed(2));
  }

  applyLightingState(partialState) {
    const updated = this.lighting.applyLightingSettings(partialState);
    if (this.atmosphere) {
      this.atmosphere.setSunbeamIntensity(updated.sunbeams);
      this.atmosphere.setFairyGlowIntensity(Math.max(0.25, updated.cafeLamps * 0.9));
    }
    if (this.gtaoPass) {
      const aoVal = updated.aoIntensity !== undefined ? updated.aoIntensity : 0.88;
      this.gtaoPass.blendIntensity = aoVal;
      this.gtaoPass.enabled = aoVal > 0.02;
    }
    if (this.bloomPass) {
      this.bloomPass.strength = updated.bloom;
    }
    if (this.renderer) {
      this.renderer.toneMappingExposure = updated.exposure;
    }
    this.syncLightingSlidersUI(updated);
    return updated;
  }

  applyLightingPreset(presetKey, notify = true) {
    const preset = LIGHTING_PRESETS[presetKey] || LIGHTING_PRESETS.golden_hour;
    document.querySelectorAll('.lighting-preset-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.lightPreset === preset.id);
    });
    this.applyLightingState(preset);
    if (notify) {
      this.showToast(`${preset.label} lighting applied`);
    }
  }

  updateLightingFromSliders() {
    const num = (id, fallback) => {
      const el = document.getElementById(id);
      return el ? parseFloat(el.value) : fallback;
    };

    const sunIntensity = num('ctrl-sun-intensity', 2.75);
    const warmth = num('ctrl-warmth', 78) / 100.0;
    const sunElevation = num('ctrl-sun-elevation', 22);
    const sunAzimuth = num('ctrl-sun-azimuth', 18);
    const sunbeams = num('ctrl-sunbeams', 1.00);
    const ambientFill = num('ctrl-ambient', 0.48);
    const aoIntensity = num('ctrl-ao-intensity', 0.88);
    const cafeLamps = num('ctrl-cafe-lamps', 1.15);
    const exposure = num('ctrl-exposure', 1.00);
    const bloom = THREE.MathUtils.clamp(0.08 + (exposure - 0.90) * 0.30 + warmth * 0.04, 0.04, 0.32);

    // Clear active preset highlight when manually customizing sliders
    document.querySelectorAll('.lighting-preset-btn').forEach((btn) => {
      btn.classList.remove('active');
    });

    this.applyLightingState({
      sunIntensity,
      warmth,
      sunElevation,
      sunAzimuth,
      sunbeams,
      ambientFill,
      aoIntensity,
      cafeLamps,
      bloom,
      exposure
    });
  }

  bindUIEvents() {
    window.addEventListener('resize', () => {
      this.camera.aspect = window.innerWidth / window.innerHeight;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(window.innerWidth, window.innerHeight);
      this.composer.setSize(window.innerWidth, window.innerHeight);
      const aoW = Math.max(1, Math.floor(window.innerWidth * 0.55));
      const aoH = Math.max(1, Math.floor(window.innerHeight * 0.55));
      if (this.gtaoPass) this.gtaoPass.setSize(aoW, aoH);
      if (this.bloomPass) this.bloomPass.setSize(aoW, aoH);
    });

    // Camera Preset Buttons
    document.querySelectorAll('.preset-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.setPreset(btn.dataset.preset, false);
      });
    });

    // Cat Quick-Select Pills
    document.querySelectorAll('.cat-pill').forEach((pill) => {
      pill.addEventListener('click', () => {
        this.selectCat(pill.dataset.catId, false);
      });
    });

    // Biography Card Buttons
    document.getElementById('bio-close-btn')?.addEventListener('click', () => {
      this.closeBiographyCard();
    });

    document.getElementById('btn-return-overview')?.addEventListener('click', () => {
      this.setPreset('master', false);
    });

    document.getElementById('btn-pet-cat')?.addEventListener('click', () => {
      if (this.selectedCatId) {
        const bio = CAT_BIOGRAPHIES[this.selectedCatId];
        bio.affection = Math.min(100, bio.affection + 1);
        document.getElementById('bio-hearts-count').textContent = `${bio.affection}%`;
        document.getElementById('bio-affection-fill').style.width = `${bio.affection}%`;
        this.animator.triggerCatPetReaction(this.selectedCatId);
        this.audio.playPurrAndChime();
        this.showToast(`🐾 ${bio.name} purrs happily!`);
      }
    });

    // Top bar actions
    document.getElementById('btn-lighting-toggle')?.addEventListener('click', () => {
      this.toggleLightingPanel();
    });

    document.getElementById('lighting-close-btn')?.addEventListener('click', () => {
      this.toggleLightingPanel(false);
    });

    document.querySelectorAll('.lighting-preset-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.applyLightingPreset(btn.dataset.lightPreset, true);
      });
    });

    document.getElementById('btn-lighting-reset')?.addEventListener('click', () => {
      this.applyLightingPreset('golden_hour', true);
    });

    const sliderIds = [
      'ctrl-sun-intensity',
      'ctrl-warmth',
      'ctrl-sun-elevation',
      'ctrl-sun-azimuth',
      'ctrl-sunbeams',
      'ctrl-ambient',
      'ctrl-ao-intensity',
      'ctrl-cafe-lamps',
      'ctrl-exposure'
    ];
    sliderIds.forEach((id) => {
      document.getElementById(id)?.addEventListener('input', () => {
        this.updateLightingFromSliders();
      });
    });

    document.getElementById('btn-brew-espresso')?.addEventListener('click', () => {
      this.triggerEspresso();
    });

    document.getElementById('btn-audio-toggle')?.addEventListener('click', () => {
      const muted = this.audio.toggleMute();
      const icon = document.getElementById('audio-icon');
      if (icon) icon.textContent = muted ? '🔇' : '🔊';
    });

    document.getElementById('btn-hud-toggle')?.addEventListener('click', () => {
      document.body.classList.toggle('clean-hud');
    });

    // 3D Raycasting on Canvas (Hover Tooltip & Click Selection)
    const canvas = this.renderer.domElement;
    const tooltip = document.getElementById('hover-tooltip');
    const tooltipTitle = document.getElementById('tooltip-title');
    const tooltipSub = document.getElementById('tooltip-sub');

    canvas.addEventListener('pointerdown', (e) => {
      this.pointerDownPos.set(e.clientX, e.clientY);
      // Cancel active camera fly transition if user manually orbits
      this.camTransition = null;
    });

    let lastHoverCheck = 0;
    canvas.addEventListener('pointermove', (e) => {
      if (this.interactiveMeshes.length === 0) return;
      if (e.buttons !== 0) {
        if (tooltip) tooltip.classList.add('hidden');
        return;
      }
      const now = performance.now();
      if (now - lastHoverCheck < 40) return;
      lastHoverCheck = now;

      this.pointer.x = (e.clientX / window.innerWidth) * 2 - 1;
      this.pointer.y = -(e.clientY / window.innerHeight) * 2 + 1;
      this.raycaster.setFromCamera(this.pointer, this.camera);

      const hits = this.raycaster.intersectObjects(this.interactiveMeshes, false);
      if (hits.length > 0) {
        const hitObj = hits[0].object;
        canvas.style.cursor = 'pointer';
        if (tooltip && tooltipTitle && tooltipSub) {
          tooltip.style.left = `${e.clientX}px`;
          tooltip.style.top = `${e.clientY}px`;
          if (hitObj.userData.interactiveType === 'cat') {
            const bio = CAT_BIOGRAPHIES[hitObj.userData.catId];
            tooltipTitle.textContent = bio ? `🐾 ${bio.name}` : 'Resident Cat';
            tooltipSub.textContent = bio ? `${bio.breed} · Click to meet` : 'Click to meet';
          } else {
            tooltipTitle.textContent = '☕ La Marzocco Espresso Bar';
            tooltipSub.textContent = 'Click to pull fresh espresso & steam';
          }
          tooltip.classList.remove('hidden');
        }
      } else {
        canvas.style.cursor = 'grab';
        if (tooltip) tooltip.classList.add('hidden');
      }
    });

    canvas.addEventListener('pointerup', (e) => {
      const moveDist = Math.hypot(
        e.clientX - this.pointerDownPos.x,
        e.clientY - this.pointerDownPos.y
      );
      if (moveDist > 6 || this.interactiveMeshes.length === 0) return;

      this.pointer.x = (e.clientX / window.innerWidth) * 2 - 1;
      this.pointer.y = -(e.clientY / window.innerHeight) * 2 + 1;
      this.raycaster.setFromCamera(this.pointer, this.camera);

      const hits = this.raycaster.intersectObjects(this.interactiveMeshes, false);
      if (hits.length > 0) {
        const hitObj = hits[0].object;
        if (hitObj.userData.interactiveType === 'cat' && hitObj.userData.catId) {
          this.selectCat(hitObj.userData.catId, false);
        } else if (hitObj.userData.interactiveType === 'espresso') {
          this.triggerEspresso();
        }
      }
    });
  }

  animate() {
    requestAnimationFrame(this.animate);

    const dt = Math.min(0.05, this.clock.getDelta());
    const elapsed = this.clock.elapsedTime;

    if (this.camTransition) {
      const tr = this.camTransition;
      tr.elapsed += dt;
      const rawT = Math.min(1.0, tr.elapsed / tr.duration);
      // Cubic ease-in-out
      const t = rawT < 0.5 ? 4 * rawT * rawT * rawT : 1 - Math.pow(-2 * rawT + 2, 3) / 2;

      this.camera.position.lerpVectors(tr.startPos, tr.endPos, t);
      this.controls.target.lerpVectors(tr.startTarget, tr.endTarget, t);
      this.camera.fov = THREE.MathUtils.lerp(tr.startFov, tr.endFov, t);
      this.camera.updateProjectionMatrix();

      if (rawT >= 1.0) {
        this.camTransition = null;
      }
    }

    this.controls.update();
    this.animator.update(dt, elapsed);
    this.atmosphere.update(dt, elapsed);

    this.composer.render();
  }
}

window.addEventListener('DOMContentLoaded', () => {
  window.__catCafeApp = new CatCafeDioramaApp();
});

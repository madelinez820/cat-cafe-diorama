import * as THREE from 'three';

function createSoftParticleTexture(innerColor, outerColor) {
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  const grad = ctx.createRadialGradient(64, 64, 4, 64, 64, 60);
  grad.addColorStop(0.0, innerColor);
  grad.addColorStop(0.45, outerColor);
  grad.addColorStop(1.0, 'rgba(255, 255, 255, 0.0)');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

const VOLUMETRIC_RAY_VERTEX_SHADER = /* glsl */ `
  varying vec2 vUv;
  varying vec3 vWorldPos;
  varying vec3 vWorldNormal;

  void main() {
    vUv = uv;
    vec4 worldPosition = modelMatrix * vec4(position, 1.0);
    vWorldPos = worldPosition.xyz;
    vWorldNormal = normalize(mat3(modelMatrix) * normal);
    gl_Position = projectionMatrix * viewMatrix * worldPosition;
  }
`;

const VOLUMETRIC_RAY_FRAGMENT_SHADER = /* glsl */ `
  uniform float uTime;
  uniform float uOpacity;
  uniform vec3 uRayColor;

  varying vec2 vUv;
  varying vec3 vWorldPos;
  varying vec3 vWorldNormal;

  void main() {
    // 1. Soft Gaussian cross-section falloff across UV width & length
    float across = smoothstep(0.0, 0.32, vUv.x) * smoothstep(1.0, 0.68, vUv.x);
    float along = smoothstep(0.0, 0.20, vUv.y) * pow(smoothstep(1.0, 0.04, vUv.y), 1.35);

    // 2. Subtle multi-frequency window-mullion & dust striation rays
    float striation = 0.78
      + 0.14 * sin(vUv.x * 18.84 + uTime * 0.25)
      + 0.08 * cos(vUv.x * 37.68 - vUv.y * 6.0);

    // 3. View-dependent Fresnel fade so the shaft never looks like a flat polygon edge
    vec3 viewDir = normalize(cameraPosition - vWorldPos);
    float facing = pow(clamp(abs(dot(normalize(vWorldNormal), viewDir)), 0.0, 1.0), 1.15);

    // 4. Physical distance attenuation from the right 3-bay window (x ~ 5.85) & floor fade
    float windowDistFade = smoothstep(1.4, 5.75, vWorldPos.x);
    float floorFade = smoothstep(0.08, 0.65, vWorldPos.y);

    float alpha = across * along * striation * facing * windowDistFade * floorFade * uOpacity;
    gl_FragColor = vec4(uRayColor, clamp(alpha, 0.0, 0.28));
  }
`;

export class CafeAtmosphereEffects {
  constructor(scene) {
    this.scene = scene;
    this.steamClouds = [];
    this.fairyGlowSprites = [];
    this.volumetricMaterials = [];
    this.dustPoints = null;
    this.sunbeamGroup = new THREE.Group();
    this.sunbeamGroup.name = 'GoldenHourSunbeams';
    this.scene.add(this.sunbeamGroup);

    this.fairyGlowGroup = new THREE.Group();
    this.fairyGlowGroup.name = 'FairyLightGlowHalos';
    this.scene.add(this.fairyGlowGroup);

    this.steamBoostTimer = 0;
    this.sunbeamIntensity = 1.0;
    this.fairyGlowIntensity = 1.0;
    this.steamTexture = createSoftParticleTexture(
      'rgba(255, 252, 246, 0.68)',
      'rgba(255, 248, 238, 0.22)'
    );
    this.dustTexture = createSoftParticleTexture(
      'rgba(255, 236, 178, 0.92)',
      'rgba(255, 198, 108, 0.24)'
    );
    this.fairyGlowTexture = createSoftParticleTexture(
      'rgba(255, 234, 168, 0.88)',
      'rgba(255, 184, 78, 0.28)'
    );

    this.initGoldenDustMotes();
    this.initVolumetricSunbeams();
  }

  setSunbeamIntensity(mult) {
    this.sunbeamIntensity = Math.max(0, mult);
    if (this.dustPoints && this.dustPoints.material) {
      this.dustPoints.material.opacity = Math.min(0.85, 0.56 * this.sunbeamIntensity);
      this.dustPoints.visible = this.sunbeamIntensity > 0.02;
    }
    this.sunbeamGroup.visible = this.sunbeamIntensity > 0.02;
  }

  setFairyGlowIntensity(mult) {
    this.fairyGlowIntensity = Math.max(0, mult);
    this.fairyGlowGroup.visible = this.fairyGlowIntensity > 0.02;
  }

  initGoldenDustMotes() {
    const count = 110;
    const positions = new Float32Array(count * 3);
    const phases = new Float32Array(count);

    for (let i = 0; i < count; i++) {
      // Concentrated in the right window sunbeam volume
      positions[i * 3 + 0] = 1.5 + Math.random() * 4.2;     // X: +1.5 to +5.7
      positions[i * 3 + 1] = 0.35 + Math.random() * 2.75;   // Y: +0.35 to +3.1
      positions[i * 3 + 2] = -3.0 + Math.random() * 5.6;    // Z: -3.0 to +2.6
      phases[i] = Math.random() * Math.PI * 2;
    }

    const geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    geom.setAttribute('aPhase', new THREE.BufferAttribute(phases, 1));

    const mat = new THREE.PointsMaterial({
      map: this.dustTexture,
      size: 0.072,
      transparent: true,
      opacity: 0.56,
      depthWrite: false,
      blending: THREE.AdditiveBlending
    });

    this.dustPoints = new THREE.Points(geom, mat);
    this.dustPoints.name = 'GoldenDustMotes';
    this.scene.add(this.dustPoints);
  }

  initVolumetricSunbeams() {
    // Custom GLSL Volumetric God-Ray shafts streaming from the 3 right-wall window bays
    // (No flat 2D floor decals — sunlit floor patches are produced physically by the shadow-casting sun & PBR wood clearcoat!)
    const bayZOffsets = [-1.45, 0.15, 1.75];
    bayZOffsets.forEach((zPos, i) => {
      const planeGeom = new THREE.PlaneGeometry(1.45, 4.35, 1, 1);

      const makeRayMat = (baseOp) => {
        const mat = new THREE.ShaderMaterial({
          vertexShader: VOLUMETRIC_RAY_VERTEX_SHADER,
          fragmentShader: VOLUMETRIC_RAY_FRAGMENT_SHADER,
          uniforms: {
            uTime: { value: 0 },
            uOpacity: { value: baseOp },
            uRayColor: { value: new THREE.Color(0xffe0a6) }
          },
          transparent: true,
          depthWrite: false,
          side: THREE.DoubleSide,
          blending: THREE.AdditiveBlending
        });
        mat.userData.baseOpacity = baseOp;
        this.volumetricMaterials.push(mat);
        return mat;
      };

      const beamA = new THREE.Mesh(planeGeom, makeRayMat(0.11 - i * 0.01));
      beamA.position.set(4.45, 1.72, zPos - 0.12);
      beamA.rotation.z = THREE.MathUtils.degToRad(38);
      beamA.rotation.y = THREE.MathUtils.degToRad(90 - 14);
      beamA.renderOrder = 3;
      this.sunbeamGroup.add(beamA);

      const beamB = new THREE.Mesh(planeGeom, makeRayMat(0.09 - i * 0.008));
      beamB.position.set(4.35, 1.66, zPos - 0.15);
      beamB.rotation.order = 'YXZ';
      beamB.rotation.y = THREE.MathUtils.degToRad(90 - 14);
      beamB.rotation.x = THREE.MathUtils.degToRad(54);
      beamB.rotation.z = THREE.MathUtils.degToRad(34);
      beamB.renderOrder = 3;
      this.sunbeamGroup.add(beamB);
    });
  }

  registerFairyBulbs(bulbPositions) {
    while (this.fairyGlowGroup.children.length > 0) {
      this.fairyGlowGroup.remove(this.fairyGlowGroup.children[0]);
    }
    this.fairyGlowSprites = [];

    bulbPositions.forEach((pos, idx) => {
      const mat = new THREE.SpriteMaterial({
        map: this.fairyGlowTexture,
        transparent: true,
        opacity: 0.62,
        depthWrite: false,
        blending: THREE.AdditiveBlending
      });
      const sprite = new THREE.Sprite(mat);
      sprite.position.copy(pos);
      sprite.position.z += 0.03;
      sprite.scale.set(0.24, 0.24, 1.0);
      sprite.userData.phase = idx * 0.55;
      this.fairyGlowGroup.add(sprite);
      this.fairyGlowSprites.push(sprite);
    });
  }

  registerSteamEmitters(emitterPositions) {
    this.steamClouds.forEach((c) => this.scene.remove(c.group));
    this.steamClouds = [];

    emitterPositions.forEach((item) => {
      const group = new THREE.Group();
      group.position.copy(item.position);
      this.scene.add(group);

      const puffs = [];
      const puffCount = item.isEspresso ? 20 : 9;
      for (let i = 0; i < puffCount; i++) {
        const mat = new THREE.SpriteMaterial({
          map: this.steamTexture,
          transparent: true,
          opacity: 0.0,
          depthWrite: false
        });
        const sprite = new THREE.Sprite(mat);
        const baseScale = item.isEspresso ? 0.25 : 0.14;
        sprite.scale.set(baseScale, baseScale, 1);
        group.add(sprite);
        puffs.push({
          sprite,
          progress: i / puffCount,
          speed: (item.isEspresso ? 0.36 : 0.26) + Math.random() * 0.08,
          driftX: (Math.random() - 0.5) * 0.15,
          driftZ: (Math.random() - 0.5) * 0.15,
          baseScale,
          maxHeight: item.isEspresso ? 0.92 : 0.46,
          maxOpacity: item.isEspresso ? 0.58 : 0.32
        });
      }

      this.steamClouds.push({
        name: item.name,
        isEspresso: item.isEspresso,
        group,
        puffs
      });
    });
  }

  triggerEspressoSteamBurst() {
    this.steamBoostTimer = 2.6;
  }

  update(dt, elapsed) {
    if (this.steamBoostTimer > 0) {
      this.steamBoostTimer = Math.max(0, this.steamBoostTimer - dt);
    }
    const boostMult = this.steamBoostTimer > 0 ? 1.85 : 1.0;

    // Update rising wispy coffee steam
    for (const cloud of this.steamClouds) {
      const mult = cloud.isEspresso ? boostMult : 1.0;
      for (const p of cloud.puffs) {
        p.progress = (p.progress + dt * p.speed * mult) % 1.0;
        const t = p.progress;
        const y = t * p.maxHeight * (cloud.isEspresso ? Math.min(1.35, mult) : 1.0);
        const swayX = Math.sin(elapsed * 1.8 + t * 5.0) * 0.045 + p.driftX * t;
        const swayZ = Math.cos(elapsed * 1.5 + t * 4.5) * 0.045 + p.driftZ * t;

        p.sprite.position.set(swayX, y, swayZ);
        const s = p.baseScale * (0.75 + t * 1.45);
        p.sprite.scale.set(s, s * 1.15, 1);

        const alpha = Math.sin(t * Math.PI) * (1.0 - t * 0.35) * p.maxOpacity * Math.min(1.5, mult);
        p.sprite.material.opacity = Math.max(0, Math.min(0.82, alpha));
      }
    }

    // Update floating golden dust motes
    if (this.dustPoints) {
      const posAttr = this.dustPoints.geometry.getAttribute('position');
      const phaseAttr = this.dustPoints.geometry.getAttribute('aPhase');
      for (let i = 0; i < posAttr.count; i++) {
        const phase = phaseAttr.getX(i);
        let x = posAttr.getX(i) + Math.sin(elapsed * 0.45 + phase) * 0.0008;
        let y = posAttr.getY(i) + Math.cos(elapsed * 0.35 + phase * 1.3) * 0.0007 + 0.0003;
        let z = posAttr.getZ(i) + Math.sin(elapsed * 0.4 + phase * 0.7) * 0.0008;
        if (y > 3.15) y = 0.35;
        posAttr.setXYZ(i, x, y, z);
      }
      posAttr.needsUpdate = true;
    }

    // Subtle warm twinkle on fairy bulb glow halos
    for (const sp of this.fairyGlowSprites) {
      sp.material.opacity =
        (0.58 + Math.sin(elapsed * 2.2 + sp.userData.phase) * 0.07) * this.fairyGlowIntensity;
    }

    // Update custom GLSL volumetric ray shaders
    this.volumetricMaterials.forEach((mat, idx) => {
      mat.uniforms.uTime.value = elapsed;
      mat.uniforms.uOpacity.value =
        (mat.userData.baseOpacity + Math.sin(elapsed * 0.7 + idx) * 0.01) * this.sunbeamIntensity;
    });
  }
}

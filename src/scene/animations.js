export class CafeProceduralAnimator {
  constructor() {
    this.catRigList = [];
    this.plantList = [];
    this.activePetCatId = null;
    this.petAnimTimer = 0;
  }

  bindSceneNodes(catNodesMap, plantNodesList) {
    this.catRigList = [];
    this.plantList = [];

    let idx = 0;
    catNodesMap.forEach((rootNode, catId) => {
      const heads = [];
      const tails = [];

      rootNode.traverse((child) => {
        if (child === rootNode) return;
        const n = (child.name || '').toLowerCase();
        if (n.includes('head')) {
          heads.push({
            node: child,
            baseRotX: child.rotation.x,
            baseRotY: child.rotation.y,
            baseRotZ: child.rotation.z
          });
        } else if (n.includes('tail')) {
          tails.push({
            node: child,
            baseRotX: child.rotation.x,
            baseRotY: child.rotation.y,
            baseRotZ: child.rotation.z
          });
        }
      });

      this.catRigList.push({
        catId,
        rootNode,
        basePos: rootNode.position.clone(),
        baseScale: rootNode.scale.clone(),
        baseRot: rootNode.rotation.clone(),
        heads,
        tails,
        phase: idx * 1.15
      });
      idx++;
    });

    plantNodesList.forEach((pNode, pIdx) => {
      this.plantList.push({
        node: pNode,
        baseRotX: pNode.rotation.x,
        baseRotZ: pNode.rotation.z,
        phase: pIdx * 1.7
      });
    });
  }

  triggerCatPetReaction(catId) {
    this.activePetCatId = catId;
    this.petAnimTimer = 1.8;
  }

  update(dt, elapsed) {
    if (this.petAnimTimer > 0) {
      this.petAnimTimer = Math.max(0, this.petAnimTimer - dt);
      if (this.petAnimTimer === 0) {
        this.activePetCatId = null;
      }
    }

    // 1. Animate all 7 cats (subtle breathing, head curiosity tilt, tail swish)
    for (const cat of this.catRigList) {
      const isPetted = cat.catId === this.activePetCatId && this.petAnimTimer > 0;
      const speedMult = isPetted ? 2.6 : 1.0;
      const ampMult = isPetted ? 1.9 : 1.0;

      const breath = Math.sin(elapsed * 2.1 * speedMult + cat.phase) * 0.016 * ampMult;
      cat.rootNode.scale.set(
        cat.baseScale.x * (1.0 + breath * 0.6),
        cat.baseScale.y * (1.0 + breath),
        cat.baseScale.z * (1.0 + breath * 0.6)
      );

      // Gentle whole-body micro-sway so even single-mesh or joined cats look alive
      cat.rootNode.rotation.y =
        cat.baseRot.y + Math.sin(elapsed * 0.9 * speedMult + cat.phase) * 0.025 * ampMult;

      for (const h of cat.heads) {
        h.node.rotation.y =
          h.baseRotY + Math.sin(elapsed * 1.1 * speedMult + cat.phase) * 0.08 * ampMult;
        h.node.rotation.z =
          h.baseRotZ + Math.cos(elapsed * 0.85 * speedMult + cat.phase) * 0.045 * ampMult;
      }

      for (const t of cat.tails) {
        t.node.rotation.z =
          t.baseRotZ + Math.sin(elapsed * 2.4 * speedMult + cat.phase) * 0.14 * ampMult;
        t.node.rotation.x =
          t.baseRotX + Math.cos(elapsed * 1.7 * speedMult + cat.phase) * 0.06 * ampMult;
      }
    }

    // 2. Animate hanging potted plants (Monstera & Ivy) with gentle warm breeze sway
    for (const plant of this.plantList) {
      plant.node.rotation.z =
        plant.baseRotZ + Math.sin(elapsed * 1.15 + plant.phase) * 0.022;
      plant.node.rotation.x =
        plant.baseRotX + Math.cos(elapsed * 0.95 + plant.phase) * 0.015;
    }
  }
}

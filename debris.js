// Crash debris for Terrain GP: flying car parts as Rapier bodies, synced to their meshes, faded out and removed.
// First draft by Antigravity (gemini-4-hydrogen-high) from the spec and the Node acceptance test in the
// 2026-12-14 crash-physics work (all 6 checks passed on the first round); reviewed and adopted unchanged by Claude.
// Loaded before game.js; game.js uses window.DebrisSystem (crashDamage / flyPart).
class DebrisSystem {
  constructor({
    THREE: ThreeLib,
    RAPIER,
    world,
    scene,
    maxPieces = 40,
    life = 4.0,
    fade = 1.0,
    group = 0x00020002
  } = {}) {
    const T = ThreeLib || (typeof THREE !== 'undefined' ? THREE : null);
    this.THREE = T;
    this.RAPIER = RAPIER;
    this.world = world;
    this.scene = scene;
    this.maxPieces = Number.isFinite(maxPieces) ? Math.max(0, Math.floor(maxPieces)) : 40;
    this.life = Number.isFinite(life) ? Math.max(0, life) : 4.0;
    this.fade = Number.isFinite(fade) ? Math.max(0, fade) : 1.0;
    this.group = group;
    this._pieces = [];
    this._tmpVec = new T.Vector3();
    this._tmpQuat = new T.Quaternion();
  }

  get count() {
    return this._pieces.length;
  }

  spawn(mesh, opts = {}) {
    if (!mesh || this.maxPieces <= 0 || !this.RAPIER || !this.world) {
      return null;
    }

    const o = opts || {};
    const shape = o.shape === 'cylinder' ? 'cylinder' : 'box';
    const lin = o.linvel;
    const ang = o.angvel;
    const half = o.half;

    const lx = lin && Number.isFinite(lin.x) ? lin.x : 0;
    const ly = lin && Number.isFinite(lin.y) ? lin.y : 0;
    const lz = lin && Number.isFinite(lin.z) ? lin.z : 0;

    const ax = ang && Number.isFinite(ang.x) ? ang.x : 0;
    const ay = ang && Number.isFinite(ang.y) ? ang.y : 0;
    const az = ang && Number.isFinite(ang.z) ? ang.z : 0;

    const hx = half && Number.isFinite(half.x) && half.x > 0 ? half.x : 0.2;
    const hy = half && Number.isFinite(half.y) && half.y > 0 ? half.y : 0.2;
    const hz = half && Number.isFinite(half.z) && half.z > 0 ? half.z : 0.2;

    const density = Number.isFinite(o.density) && o.density >= 0 ? o.density : 300;
    const restitution = Number.isFinite(o.restitution) ? o.restitution : 0.35;
    const friction = Number.isFinite(o.friction) && o.friction >= 0 ? o.friction : 0.8;
    const life = Number.isFinite(o.life) ? Math.max(0, o.life) : this.life;

    if (typeof mesh.updateMatrixWorld === 'function') {
      mesh.updateMatrixWorld(true);
    }

    const pos = this._tmpVec;
    const quat = this._tmpQuat;

    if (typeof mesh.getWorldPosition === 'function') {
      mesh.getWorldPosition(pos);
    } else if (mesh.position) {
      pos.copy(mesh.position);
    } else {
      pos.set(0, 0, 0);
    }

    if (typeof mesh.getWorldQuaternion === 'function') {
      mesh.getWorldQuaternion(quat);
    } else if (mesh.quaternion) {
      quat.copy(mesh.quaternion);
    } else {
      quat.set(0, 0, 0, 1);
    }

    if (
      !Number.isFinite(pos.x) || !Number.isFinite(pos.y) || !Number.isFinite(pos.z) ||
      !Number.isFinite(quat.x) || !Number.isFinite(quat.y) || !Number.isFinite(quat.z) || !Number.isFinite(quat.w)
    ) {
      return null;
    }

    if (quat.lengthSq() > 0) {
      quat.normalize();
    } else {
      quat.set(0, 0, 0, 1);
    }

    while (this._pieces.length >= this.maxPieces) {
      this.remove(this._pieces[0]);
    }

    if (this.scene && mesh.parent !== this.scene) {
      if (mesh.parent && typeof this.scene.attach === 'function') {
        this.scene.attach(mesh);
        if (typeof mesh.updateMatrixWorld === 'function') {
          mesh.updateMatrixWorld(true);
        }
        if (typeof mesh.getWorldPosition === 'function') {
          mesh.getWorldPosition(pos);
        }
        if (typeof mesh.getWorldQuaternion === 'function') {
          mesh.getWorldQuaternion(quat);
        }
        if (quat.lengthSq() > 0) {
          quat.normalize();
        } else {
          quat.set(0, 0, 0, 1);
        }
      } else {
        this.scene.add(mesh);
        if (mesh.position) mesh.position.copy(pos);
        if (mesh.quaternion) mesh.quaternion.copy(quat);
      }
    }

    const RAPIER = this.RAPIER;
    const bodyDesc = RAPIER.RigidBodyDesc.dynamic()
      .setTranslation(pos.x, pos.y, pos.z)
      .setRotation({ x: quat.x, y: quat.y, z: quat.z, w: quat.w })
      .setCcdEnabled(true)
      .setLinearDamping(0.5)
      .setAngularDamping(2.2);

    const body = this.world.createRigidBody(bodyDesc);
    body.setLinvel({ x: lx, y: ly, z: lz }, true);
    body.setAngvel({ x: ax, y: ay, z: az }, true);

    const colliderDesc = shape === 'cylinder'
      ? RAPIER.ColliderDesc.cylinder(hy, hx)
      : RAPIER.ColliderDesc.cuboid(hx, hy, hz);
    // Rapier's cylinder runs along local Y; opts.axis 'z' turns it onto Z (a car tyre: lathed, then rotated onto its axle)
    if (shape === 'cylinder' && o.axis === 'z') colliderDesc.setRotation({ x: Math.SQRT1_2, y: 0, z: 0, w: Math.SQRT1_2 });

    colliderDesc
      .setDensity(density)
      .setRestitution(restitution)
      .setFriction(friction)
      .setCollisionGroups(this.group);

    const collider = this.world.createCollider(colliderDesc, body);

    const piece = {
      mesh,
      body,
      collider,
      age: 0,
      life,
      fading: false,
      matEntries: null,
      removed: false
    };

    this._pieces.push(piece);
    return piece;
  }

  _beginFade(piece) {
    piece.fading = true;
    const entries = [];
    const clonedMap = new Map();

    const cloneMat = (m) => {
      if (!m || typeof m.clone !== 'function') return m;
      let entry = clonedMap.get(m);
      if (!entry) {
        const origOpacity = Number.isFinite(m.opacity) ? m.opacity : 1;
        const cloned = m.clone();
        cloned.transparent = true;
        cloned.opacity = origOpacity;
        cloned.needsUpdate = true;
        entry = { mat: cloned, origOpacity };
        clonedMap.set(m, entry);
        entries.push(entry);
      }
      return entry.mat;
    };

    const visit = (obj) => {
      if (!obj) return;
      if (obj.material) {
        if (Array.isArray(obj.material)) {
          const nextMats = new Array(obj.material.length);
          for (let i = 0; i < obj.material.length; i++) {
            nextMats[i] = cloneMat(obj.material[i]);
          }
          obj.material = nextMats;
        } else {
          obj.material = cloneMat(obj.material);
        }
      }
      if (obj.children && obj.children.length > 0) {
        for (let i = 0; i < obj.children.length; i++) {
          visit(obj.children[i]);
        }
      }
    };

    visit(piece.mesh);
    piece.matEntries = entries;
  }

  update(dt) {
    if (!Number.isFinite(dt) || dt <= 0) return;

    const fade = this.fade;
    for (let i = this._pieces.length - 1; i >= 0; i--) {
      const piece = this._pieces[i];
      piece.age += dt;

      const t = piece.body.translation();
      const r = piece.body.rotation();

      if (
        !Number.isFinite(t.x) || !Number.isFinite(t.y) || !Number.isFinite(t.z) ||
        !Number.isFinite(r.x) || !Number.isFinite(r.y) || !Number.isFinite(r.z) || !Number.isFinite(r.w)
      ) {
        this.remove(piece);
        continue;
      }

      if (piece.age >= piece.life || t.y < -50) {
        this.remove(piece);
        continue;
      }

      piece.mesh.position.set(t.x, t.y, t.z);
      piece.mesh.quaternion.set(r.x, r.y, r.z, r.w);

      if (fade > 0) {
        const remaining = piece.life - piece.age;
        const fadeDur = fade < piece.life ? fade : piece.life;
        if (fadeDur > 0 && remaining < fadeDur) {
          if (!piece.fading) {
            this._beginFade(piece);
          }
          const ratio = remaining / fadeDur;
          const alphaScale = ratio > 0 ? (ratio < 1 ? ratio : 1) : 0;
          const entries = piece.matEntries;
          for (let j = 0; j < entries.length; j++) {
            const entry = entries[j];
            entry.mat.opacity = entry.origOpacity * alphaScale;
          }
        }
      }
    }
  }

  remove(piece) {
    if (!piece || piece.removed) return;
    piece.removed = true;

    const idx = this._pieces.indexOf(piece);
    if (idx !== -1) {
      this._pieces.splice(idx, 1);
    }

    if (piece.body && this.world) {
      this.world.removeRigidBody(piece.body);
      piece.body = null;
    }
    piece.collider = null;

    if (piece.mesh && this.scene) {
      this.scene.remove(piece.mesh);
    }

    if (piece.matEntries) {
      for (let i = 0; i < piece.matEntries.length; i++) {
        const mat = piece.matEntries[i].mat;
        if (mat && typeof mat.dispose === 'function') {
          mat.dispose();
        }
      }
      piece.matEntries = null;
    }
  }

  clear() {
    while (this._pieces.length > 0) {
      this.remove(this._pieces[this._pieces.length - 1]);
    }
  }
}

if (typeof module !== 'undefined') module.exports = { DebrisSystem }; else window.DebrisSystem = DebrisSystem;

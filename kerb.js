/* Scooters parked in rows along the shop fronts, as they stand in every Taipei street. TGPKerb.build(ctx) for a new track,
   update(camera) hides the far ones. Drawn as instances in 100 m pieces, so only the rows in view cost anything.
   Nothing here is on a carriageway (ctx.free) or collides. */
window.TGPKerb = (() => {
  'use strict';
  const T = THREE; let A = null;
  const lin = h => new T.Color(h).convertSRGBToLinear(), rng = a => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  // mostly dark, white and grey, with the odd coloured one
  const COLORS = [0x17181a, 0x1d1f22, 0x26282b, 0x34373b, 0xd9dad6, 0xc9ccca, 0x8d9296, 0x6a6f74, 0x1b2638, 0x4a1518, 0x7d1d20, 0x20303f, 0x3b4a44, 0xb9b09a, 0x2b2422, 0x8a9aa3].map(lin);

  /* The scooter: models/riders/scooter.* (tools/people/scooter.py), nose to +x, wheels on y = 0, in levels of detail:
     near (about 3300 triangles, on its side stand), ride (the same with the stand up), mid (700), far (150). Vertex colours, white where the
     instance colour shows; aR: roughness, metalness, and 1 paint | 0 plain | -1 headlight | -2 tail lamp | -3 indicator. Loaded with the map;
     should the files be missing, scooter() gives seven boxes instead */
  const LOOK = { paint: [0xffffff, 0.3, 0.05, 1], plastic: [0x2b2c2e, 0.62, 0], rubber: [0x18181a, 0.9, 0], seat: [0x222122, 0.66, 0], metal: [0x7d8083, 0.38, 0.65], dark: [0x303236, 0.5, 0.2], mirror: [0xe6eaee, 0.06, 0.9], head: [0xa9b4bc, 0.1, 0.35, -1], amber: [0xb8641c, 0.2, 0, -3], tail: [0x5e0a0e, 0.16, 0, -2], plate: [0xe4e5e0, 0.5, 0], rim: [0x6f7275, 0.4, 0.5], glass: [0x14181c, 0.07, 0.2] };
  const DIR = 'models/riders/'; let KIT = null, LOW = null;
  const load = () => load.p || (load.p = Promise.all([['json', 'json'], ['bin', 'arrayBuffer']].map(([f, k]) => fetch(DIR + 'scooter.' + f).then(r => { if (!r.ok) throw new Error('scooter.' + f); return r[k](); }))).then(([j, b]) => { const K = {};
    for (const n in j.lod) { const { at, nv, ni } = j.lod[n], p = new Int16Array(b, at, nv * 4), q = new Int8Array(b, at + nv * 8, nv * 4), P = new Float32Array(nv * 3), N = new Int8Array(nv * 3), C = new Float32Array(nv * 3), A = new Float32Array(nv * 3);
      for (let i = 0; i < nv; i++) { const [h, ro, mt, z = 0] = LOOK[j.classes[p[i * 4 + 3]]], c = lin(h), s = (q[i * 4 + 3] & 255) / 255; for (let k = 0; k < 3; k++) { P[i * 3 + k] = p[i * 4 + k] * j.q; N[i * 3 + k] = q[i * 4 + k]; } C[i * 3] = c.r * s; C[i * 3 + 1] = c.g * s; C[i * 3 + 2] = c.b * s; A[i * 3] = ro; A[i * 3 + 1] = mt; A[i * 3 + 2] = z; }
      const g = K[n] = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(P, 3)); g.setAttribute('normal', new T.BufferAttribute(N, 3, true)); g.setAttribute('color', new T.BufferAttribute(C, 3)); g.setAttribute('aR', new T.BufferAttribute(A, 3)); g.setIndex(new T.BufferAttribute(new Uint16Array(b, at + nv * 12, ni), 1)); g.computeBoundingSphere(); g.computeBoundingBox(); }
    return KIT = K; }).catch(e => { console.warn('scooter', e); return null; }));
  function low() { if (LOW) return LOW; const P = [], N = [], C = [], A = []; for (const [x0, x1, y0, y1, w, k] of [[-0.8, -0.36, 0, 0.44, 0.05, 0.02], [0.4, 0.84, 0, 0.44, 0.05, 0.02], [-0.86, 0.02, 0.42, 0.76, 0.15, 1], [-0.74, 0, 0.76, 0.84, 0.13, 0.03], [-0.1, 0.42, 0.22, 0.32, 0.13, 0.03], [0.3, 0.54, 0.32, 0.94, 0.16, 1], [0.2, 0.32, 0.94, 1.06, 0.32, 0.03]]) {
      const V = (a, b, c) => [a ? x1 : x0, b ? y1 : y0, c ? w : -w]; for (const [n, q] of [[[1, 0, 0], [V(1, 0, 1), V(1, 0, 0), V(1, 1, 0), V(1, 1, 1)]], [[-1, 0, 0], [V(0, 0, 0), V(0, 0, 1), V(0, 1, 1), V(0, 1, 0)]], [[0, 1, 0], [V(0, 1, 1), V(1, 1, 1), V(1, 1, 0), V(0, 1, 0)]], [[0, 0, 1], [V(0, 0, 1), V(1, 0, 1), V(1, 1, 1), V(0, 1, 1)]], [[0, 0, -1], [V(1, 0, 0), V(0, 0, 0), V(0, 1, 0), V(1, 1, 0)]]]) for (const i of [0, 1, 2, 0, 2, 3]) { P.push(...q[i]); N.push(...n); C.push(k, k, k); A.push(0.5, 0, k === 1 ? 1 : 0); } }
    LOW = new T.BufferGeometry(); for (const [n, a] of [['position', P], ['normal', N], ['color', C], ['aR', A]]) LOW.setAttribute(n, new T.Float32BufferAttribute(a, 3)); LOW.computeBoundingSphere(); LOW.computeBoundingBox(); return LOW; }
  const scooter = (lod = 'near') => KIT ? KIT[lod] : low();
  // lamps: a ridden scooter, with an attribute iLamp per instance (0 dark, 1 lights on, 2 and braking); without it the lamps are off
  function material(lamps) {
    const m = new T.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 1, envMapIntensity: 0.9 }); m.customProgramCacheKey = () => 'scooter' + (lamps ? 1 : 0);
    m.onBeforeCompile = sh => { sh.vertexShader = 'attribute vec3 aR; varying vec3 vR;' + (lamps ? ' attribute float iLamp; varying float vLamp;' : '') + '\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvR = aR;' + (lamps ? ' vLamp = iLamp;' : '')).replace('#include <color_vertex>', 'vColor = color;\n#ifdef USE_INSTANCING_COLOR\nif (aR.z > 0.5) vColor *= instanceColor;\n#endif');
      sh.fragmentShader = 'varying vec3 vR;' + (lamps ? ' varying float vLamp; uniform float uNight;' : '') + '\n' + sh.fragmentShader.replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vR.x;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vR.y;');
      if (!lamps) return; sh.uniforms.uNight = window.TGPLife ? TGPLife.NIGHT : { value: 0 }; // the headlight burns by day as well, the tail lamp glows and flares up under the brake
      sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', 'if (vR.z < -0.5 && vLamp > 0.5) { if (vR.z > -1.5) totalEmissiveRadiance += vec3(1.0, 0.95, 0.86) * (0.3 + 2.0 * uNight); else if (vR.z > -2.5) totalEmissiveRadiance += vec3(1.0, 0.012, 0.008) * (0.04 + 0.16 * uNight + (vLamp > 1.5 ? 1.1 : 0.0)); }'); };
    return m;
  }
  const place = (list, H) => { const m = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler(), p = new T.Vector3(), one = new T.Vector3(1, 1, 1); return (im, i) => { const [x, z, yaw, c] = list[i]; e.set(-0.09, yaw, 0, 'YXZ'); q.setFromEuler(e); p.set(x, H(x, z), z); m.compose(p, q, one); im.setMatrixAt(i, m); im.setColorAt(i, COLORS[c]); }; }; // leaning on its stand, to the left
  function meshes(list, H, grp, mat) {
    const cells = new Map(), out = []; for (const s of list) { const k = Math.floor(s[0] / 100) + ',' + Math.floor(s[1] / 100); cells.has(k) ? cells.get(k).push(s) : cells.set(k, [s]); }
    for (const l of cells.values()) { const im = new T.InstancedMesh(scooter('mid'), mat, l.length), f = place(l, H); for (let i = 0; i < l.length; i++) f(im, i); im.receiveShadow = true; im.castShadow = true; TGPStreet.bound(im); im.userData.kerb = true; grp.add(im); out.push(im); } return out;
  }
  // ctx: W, grp, free(x, z, margin), shop(x, z, ox, oz) (a frontage behind), onDeck(k), H(x, z), trees [[x, z]], taken [{x, z}], coarse, extra (scooters placed at the crossings)
  function build(c) {
    const { W, free, shop, onDeck } = c, n = W.n, ds = W.ds, r = rng(n * 13 + 7), list = c.extra.map(s => [s[0], s[1], s[2], Math.floor(r() * COLORS.length)]), spots = [], T1 = new Set(), key = (x, z) => Math.round(x / 1.5) + ',' + Math.round(z / 1.5);
    for (const t of c.trees) for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) T1.add(key(t[0] + a * 0.9, t[1] + b * 0.9)); for (const s of c.taken) if (!s.overhead) for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) T1.add(key(s.x + a, s.z + b));
    for (const sd of [1, -1]) { const H = sd > 0 ? W.hwL : W.hwR, md = sd > 0 ? W.medL : W.medR; let on = false, left = 0, next = 0, bike = 0;
      for (let k = 0; k < n; k++) { if (onDeck(k) || (md && md.length === n && md[k])) { left = 0; continue; }
        for (let u = 0; u < ds; u += 0.05) { if ((left -= 0.05) <= 0) { on = r() < 0.6; left = on ? 8 + r() * 26 : 5 + r() * 16; bike = 0; } if (!on || (next -= 0.05) > 0) continue; next = 0.62 + r() * 0.16; if (r() < 0.12) { next += 0.7; continue; }
          const j = (k + 1) % n, f = u / ds, l = H[k] + 1.95, x = W.x[k] + (W.x[j] - W.x[k]) * f + W.lx[k] * sd * l, z = W.z[k] + (W.z[j] - W.z[k]) * f + W.lz[k] * sd * l, ox = W.lx[k] * sd, oz = W.lz[k] * sd;
          if (T1.has(key(x, z)) || !free(x, z, 0.95) || !shop(x, z, ox, oz)) continue; list.push([x, z, Math.atan2(oz, -ox) + (r() - 0.5) * 0.16 + (r() < 0.12 ? Math.PI : 0), Math.floor(r() * COLORS.length)]); spots.push({ kind: 'scooter_row', x, z }); } } }
    A = { ms: meshes(list, c.H, c.grp, material()), far: c.coarse ? 90 : 190, n: list.length }; return spots;
  }
  // the scooters the building tiles bring along: a mesh of far ones per tile (game.js, tileInstances). Those near the camera are taken out of it and drawn by two shared meshes
  const TL = { L: [], im: null, grp: null, x: 1e9, z: 1e9, n: -1, coarse: false }, m4 = new T.Matrix4(), cl = new T.Color(), NIL = new T.Matrix4().makeScale(0, 0, 0), LEAN = new T.Matrix4().makeRotationX(-0.09);
  const adopt = im => { im.name = 'scooter_tile'; im.userData.was = im.instanceMatrix.array.slice(); im.userData.out = []; TL.L.push(im); TL.x = 1e9; im.addEventListener('dispose', () => { TL.L = TL.L.filter(o => o !== im); }); return im; };
  const inScene = o => { while (o.parent) { if (!o.visible) return false; o = o.parent; } return o.isScene; };
  function near(cam, grp, coarse) { const x = cam.position.x, z = cam.position.z;
    if (TL.grp !== grp || TL.coarse !== coarse) { if (TL.im) for (const im of TL.im) { if (im.parent) im.parent.remove(im); im.dispose(); } TL.im = null; TL.grp = grp; TL.coarse = coarse; TL.x = 1e9; }
    const on = TL.L.filter(inScene), sum = on.reduce((a, o) => a + o.id, 0); if (Math.hypot(x - TL.x, z - TL.z) < 4 && sum === TL.n) return; TL.x = x; TL.z = z; TL.n = sum; const L = [], [r0, r1, c0, c1] = coarse ? [7, 20, 3, 14] : [12, 38, 10, 70];
    for (const im of TL.L) { const a = im.instanceMatrix.array, w = im.userData.was; if (im.userData.out.length) { for (const i of im.userData.out) for (let j = 0; j < 16; j++) a[i * 16 + j] = w[i * 16 + j]; im.userData.out.length = 0; im.instanceMatrix.needsUpdate = true; } }
    for (const im of on) { const w = im.userData.was; for (let i = 0; i < im.count; i++) { const d = Math.hypot(w[i * 16 + 12] - x, w[i * 16 + 14] - z); if (d < r1 && Math.abs(w[i * 16 + 13] - cam.position.y) < 30) L.push([d, im, i]); } } if (!L.length && !TL.im) return; L.sort((p, q) => p[0] - q[0]);
    if (!TL.im) { const mat = TL.mat || (TL.mat = material()); TL.im = ['near', 'mid'].map((k, q) => { const im = new T.InstancedMesh(scooter(k), mat, q ? c1 : c0); im.instanceColor = new T.InstancedBufferAttribute(new Float32Array((q ? c1 : c0) * 3), 3); im.name = 'scooter_tile'; im.frustumCulled = false; im.receiveShadow = true; im.userData.keep = im.userData.life = true; grp.add(im); return im; }); }
    let n = 0, k = 0; for (const [d, im, i] of L) { const q = d < r0 && n < c0 ? 0 : 1; if (q && k >= c1) break; const to = TL.im[q], j = q ? k++ : n++; to.setMatrixAt(j, m4.fromArray(im.userData.was, i * 16).multiply(LEAN)); im.getColorAt(i, cl); to.setColorAt(j, cl); im.userData.out.push(i); im.setMatrixAt(i, NIL); im.instanceMatrix.needsUpdate = true; }
    TL.im[0].count = n; TL.im[1].count = k; for (const im of TL.im) im.instanceMatrix.needsUpdate = im.instanceColor.needsUpdate = true; }
  function update(cam, grp, coarse) { if (grp && TL.L.length) near(cam, grp, coarse); if (!A) return; for (const m of A.ms) { const s = m.geometry.boundingSphere; m.visible = Math.hypot(cam.position.x - s.center.x, cam.position.z - s.center.z) - s.radius < A.far; } }
  return { load, build, clear() { A = null; }, update, adopt, scooter, material, COLORS, get stats() { return A && { n: A.n, pieces: A.ms.length, tris: scooter('mid').index ? scooter('mid').index.count / 3 : 70 }; } };
})();

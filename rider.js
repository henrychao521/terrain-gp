/* People on scooters, for the traffic (life.js, roam.js). TGPRider.load(), then R = TGPRider.make(grp, { coarse, cap }) and in every frame
   R.begin(camX, camZ), R.put(o) for each scooter, R.end(). o: { x, y (road surface), z, yaw (atan2(tx, tz)), lean (rad, + to the right of travel),
   pitch (rad, + nose up), kind (int), col (THREE.Color of the body), stop (0 riding .. 1 standing, the left foot on the road; no lean then),
   brake, pillion (somebody on the back seat) }. Nothing here moves by itself or collides.
   Riders: Microsoft Rocketbox avatars (MIT) put on the scooter by tools/people/riders.py, in three still poses; the scooter is kerb.js's.
   Which one is drawn in full, light or plain is a matter of the distance to the camera: the nearest first, as far as the pools go. */
window.TGPRider = (() => {
  'use strict';
  const T = THREE, DIR = 'models/riders/', lin = h => new T.Color(h).convertSRGBToLinear(); let DATA = null;
  const HELM = [0xe9e9e4, 0x17181b, 0xe9e9e4, 0x8d9398, 0x2b3a56, 0x9c1f24, 0x1d1f22, 0xcfc4ae, 0x4f7f86, 0xd9a9a6].map(lin), CLOTH = [0x1d2430, 0x5d6166, 0x24262a, 0xa9bccb, 0xc9c2b2, 0x7c2a2c, 0x4c5a45, 0xb9b9b4, 0x2f4a68, 0x8a7f96, 0x3b3f46].map(lin);
  const N = 6, KINDS = 60, rnd = (i, q) => { let t = Math.imul(i * 7 + q * 131 + 11 ^ 0x5bd1e995, 0x6D2B79F5); t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  // kind: whose body (six of them), the helmet, and what is worn: their own top, the same in another colour, or a jacket pulled over the arms as well. A guess, all of it
  const LOOKS = Array.from({ length: KINDS }, (_, i) => { const g = rnd(i, 3); return { a: i % N, h: HELM[Math.floor(rnd(i, 1) * HELM.length)], c: CLOTH[Math.floor(rnd(i, 2) * CLOTH.length)], w: g < 0.34 ? 0 : g < 0.62 ? 1 : 2 }; });
  const OWN = [0x7f9bb8, 0x77766f, 0x1e1f24, 0x22241f, 0xb3aca4, 0x7b7364].map(lin); // their own tops, for the light bodies that are not theirs
  const COLORS = window.TGPKerb ? TGPKerb.COLORS : [lin(0x26282b)];

  /* ---- bodies. aS, aP: standing and pillion pose, aK: made of (0 the picture, 1 helmet, 2 dark, 3 visor, 4 mask, 5 top, 6 skin), gain of the top's cloth (0: not cloth), bare arm, shade */
  const geo = (o, idx) => { const g = new T.BufferGeometry(); for (const k in o) g.setAttribute(k, o[k]); if (idx) g.setIndex(idx); return g; };
  function load() {
    return load.p || (load.p = Promise.all([window.TGPKerb && TGPKerb.load ? TGPKerb.load() : null, ...[['json', 'json'], ['bin', 'arrayBuffer']].map(([f, k]) => fetch(DIR + 'riders.' + f).then(r => { if (!r.ok) throw new Error('riders.' + f); return r[k](); })),
      new Promise((ok, no) => new T.TextureLoader().load(DIR + 'riders.webp', ok, undefined, () => no(new Error('riders.webp'))))]).then(([, j, b, map]) => { map.encoding = T.sRGBEncoding; map.flipY = false; map.anisotropy = 4; const D = { map, near: [], mid: [], far: [] };
      for (const r of j.riders) { const n = r.nv, P = r.pos.map(at => { const a = new Int16Array(b, at, n * 3), f = new Float32Array(n * 3); for (let i = 0; i < f.length; i++) f[i] = a[i] * j.q; return new T.BufferAttribute(f, 3); }), Q = r.nor.map(at => new T.InterleavedBufferAttribute(new T.InterleavedBuffer(new Int8Array(b, at, n * 4), 4), 3, 0, true));
        const k = new Uint8Array(b, r.k, n * 4), K = new Float32Array(n * 4), gain = 1 / Math.pow(r.lum, 2.2); for (let i = 0; i < n; i++) { K[i * 4] = Math.round(k[i * 4] / 40); K[i * 4 + 1] = k[i * 4 + 1] ? gain : 0; K[i * 4 + 2] = k[i * 4 + 2] / 255; K[i * 4 + 3] = k[i * 4 + 3] / 255; }
        const g = geo({ position: P[0], normal: Q[0], uv: new T.BufferAttribute(new Uint16Array(b, r.uv, n * 2), 2, true), aS: P[1], aP: P[2], aNS: Q[1], aNP: Q[2], aK: new T.BufferAttribute(K, 4) }, new T.BufferAttribute(new Uint16Array(b, r.idx, r.ni), 1)); g.userData.girl = r.girl; D[r.lod].push(g); }
      return DATA = D; }).catch(e => { console.warn('riders', e); return null; }));
  }
  let PLAIN = null; // without the files: a figure of boxes
  function plain() { if (PLAIN) return PLAIN; const P = [], Q = [], K = [];
    for (const [x, y, z, a, b, c, k, lean] of [[-0.2, 1.1, 0, 0.11, 0.27, 0.19, 5, 0.06], [-0.13, 1.52, 0, 0.14, 0.14, 0.12, 1, 0], [-0.02, 0.8, 0.12, 0.22, 0.08, 0.08, 2, 0], [-0.02, 0.8, -0.12, 0.22, 0.08, 0.08, 2, 0], [0.12, 0.52, 0.12, 0.06, 0.25, 0.06, 2, 0], [0.12, 0.52, -0.12, 0.06, 0.25, 0.06, 2, 0], [0.05, 1.15, 0.24, 0.22, 0.05, 0.05, 5, -0.6], [0.05, 1.15, -0.24, 0.22, 0.05, 0.05, 5, -0.6]]) { const co = Math.cos(lean), si = Math.sin(lean);
      for (const [n, u, v] of [[[1, 0, 0], [0, 1, 0], [0, 0, 1]], [[0, 1, 0], [0, 0, 1], [1, 0, 0]], [[0, 0, 1], [1, 0, 0], [0, 1, 0]]]) for (const s of [1, -1]) for (const [p, q] of s > 0 ? [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]] : [[-1, -1], [1, 1], [1, -1], [-1, -1], [-1, 1], [1, 1]]) { const X = (n[0] * s + u[0] * p + v[0] * q) * a, Y = (n[1] * s + u[1] * p + v[1] * q) * b, Z = (n[2] * s + u[2] * p + v[2] * q) * c; P.push(x + X * co - Y * si, y + X * si + Y * co, z + Z); Q.push(n[0] * s * co - n[1] * s * si, n[0] * s * si + n[1] * s * co, n[2] * s); K.push(k, 0, 0, 1); } }
    const p = new T.Float32BufferAttribute(P, 3), q = new T.Float32BufferAttribute(Q, 3), back = new T.Float32BufferAttribute(P.map((v, i) => i % 3 ? i % 3 === 1 ? v + 0.05 : v : v - 0.33), 3); return PLAIN = geo({ position: p, normal: q, uv: new T.Float32BufferAttribute(new Float32Array(P.length / 3 * 2), 2), aS: p, aP: back, aNS: q, aNP: q, aK: new T.Float32BufferAttribute(K, 4) }); }

  let MAT = null; // one material for all riders: the picture, cloth in the colour of the instance, helmet, visor and mask in plain colours
  function mats() {
    if (MAT) return MAT; const white = new T.DataTexture(new Uint8Array([255, 255, 255]), 1, 1, T.RGBFormat); white.needsUpdate = true;
    const POSE = 'attribute vec3 aS, aP, aNS, aNP; attribute float aPose;\n', AT = 'vec3 transformed = aPose > 1.5 ? aP : mix(position, aS, aPose);';
    const m = new T.MeshStandardMaterial({ map: DATA ? DATA.map : white, roughness: 0.88, metalness: 0, envMapIntensity: 0.9, side: T.DoubleSide }); m.customProgramCacheKey = () => 'rider';
    m.onBeforeCompile = sh => { sh.vertexShader = POSE + 'attribute vec4 aK, iTop; attribute vec3 iHelm; varying vec4 vK, vTop; varying vec3 vHelm;\n' + sh.vertexShader.replace('#include <beginnormal_vertex>', 'vec3 objectNormal = aPose > 1.5 ? aNP : normalize(mix(normal, aNS, aPose));').replace('#include <begin_vertex>', AT + ' vK = aK; vTop = iTop; vHelm = iHelm;');
      sh.fragmentShader = 'varying vec4 vK, vTop; varying vec3 vHelm;\n' + sh.fragmentShader.replace('#include <map_fragment>', `vec3 rc = mapTexelToLinear(texture2D(map, vUv)).rgb; float rk = floor(vK.x + 0.5), rough = 0.88;
        if (rk < 0.5) { if (vTop.a > 0.5 && vK.y > 0.01) rc = vTop.rgb * clamp(0.25 + 0.75 * dot(rc, vec3(0.3, 0.59, 0.11)) * vK.y, 0.4, 1.5); else if (vTop.a > 1.5 && vK.z > 0.5) rc = vTop.rgb * 0.95; }
        else if (rk < 1.5) { rc = vHelm; rough = 0.2; } else if (rk < 2.5) { rc = vec3(0.022); rough = 0.6; } else if (rk < 3.5) { if (mod(floor(gl_FragCoord.x) + floor(gl_FragCoord.y), 2.0) < 0.5) discard; rc = vec3(0.016, 0.018, 0.021); rough = 0.06; } /* smoked, the face shows through: every other pixel, no sorting needed */ else if (rk < 4.5) rc = vec3(0.42, 0.55, 0.63); else if (rk < 5.5) rc = vTop.rgb; else rc = vec3(0.45, 0.26, 0.17);
        diffuseColor.rgb *= rc * vK.w;`).replace('#include <roughnessmap_fragment>', 'float roughnessFactor = rough;'); };
    const d = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking }); d.customProgramCacheKey = () => 'riderD'; d.onBeforeCompile = sh => { sh.vertexShader = POSE + sh.vertexShader.replace('#include <begin_vertex>', AT); };
    return MAT = { body: m, depth: d, scooter: window.TGPKerb ? TGPKerb.material(true) : null };
  }
  let BLOB = null; // soft contact shade under the wheels, sun or not
  function blob() { if (BLOB) return BLOB; const cv = document.createElement('canvas'); cv.width = 128; cv.height = 64; const g2 = cv.getContext('2d'); for (const [x, y, w, h, a] of [[64, 32, 60, 27, 0.75], [103, 32, 15, 9, 0.9], [25, 32, 15, 9, 0.9]]) { const gr = g2.createRadialGradient(0, 0, 0, 0, 0, 1); gr.addColorStop(0, `rgba(0,0,0,${a})`); gr.addColorStop(0.5, `rgba(0,0,0,${a * 0.6})`); gr.addColorStop(1, 'rgba(0,0,0,0)'); g2.setTransform(w, 0, 0, h, x, y); g2.fillStyle = gr; g2.fillRect(-1, -1, 2, 2); } // the body, and a darker spot at each wheel
    const g = new T.PlaneGeometry(2.2, 1.0); g.rotateX(-Math.PI / 2); return BLOB = { g, m: new T.MeshBasicMaterial({ map: new T.CanvasTexture(cv), transparent: true, opacity: 0.85, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -12 }) }; }

  /* ---- the pools of one world */
  function make(grp, { coarse = false, cap = 40 } = {}) {
    const NR = coarse ? 11 : 26, MR = coarse ? 34 : 80, cn = Math.min(cap, coarse ? 3 : 14), cm = Math.min(cap, coarse ? 12 : 44), F = 16; // o: x, y, z, yaw, lean, pitch, kind, r, g, b, stop, lamp, pillion, distance
    const Z = new Float32Array(cap * F), ord = new Uint16Array(cap), S = {}, B = { near: [], mid: [], far: [] }, all = []; let n = 0, cx = 0, cz = 0, built = false, drawn = [0, 0, 0];
    const own = (g, m, c, name, sh) => { const im = new T.InstancedMesh(g, m, c); im.name = name; im.count = 0; im.frustumCulled = false; im.castShadow = sh; im.receiveShadow = true; im.userData.keep = im.userData.life = true; im.instanceMatrix.setUsage(T.DynamicDrawUsage); grp.add(im); all.push(im); return im; };
    const inst = (g, k, c, w) => { const a = new T.InstancedBufferAttribute(new Float32Array(c * w), w); a.setUsage(T.DynamicDrawUsage); g.setAttribute(k, a); return a; }, copy = g => { const o = new T.BufferGeometry(); for (const k in g.attributes) o.setAttribute(k, g.attributes[k]); o.setIndex(g.index); return o; }; // the vertices are shared, what belongs to an instance is not
    function build() { built = true; const M = mats(), K = window.TGPKerb;
      for (const [k, l, c, sh] of [['near', 'ride', cn, true], ['mid', 'mid', cm, !coarse], ['far', 'far', cap, false]]) if (K) { const g = copy(K.scooter(l)); S[k] = own(g, M.scooter, c, 'rider_scooter', sh); S[k].instanceColor = new T.InstancedBufferAttribute(new Float32Array(c * 3), 3); S[k].lamp = inst(g, 'iLamp', c, 1); }
      const D = DATA || { near: [], mid: [], far: [plain()] }; for (const [k, c, sh] of [['near', cn * 2, true], ['mid', cm * 2, !coarse], ['far', cap * 2, false]]) for (const q of D[k]) { const g = copy(q), im = own(g, M.body, c, 'rider', sh); im.customDepthMaterial = M.depth; im.girl = q.userData.girl; im.pose = inst(g, 'aPose', c, 1); im.top = inst(g, 'iTop', c, 4); im.helm = inst(g, 'iHelm', c, 3); B[k].push(im); }
      const b = blob(); S.blob = own(b.g, b.m, cap, 'rider_shade', false); S.blob.receiveShadow = false; S.blob.renderOrder = 1; }
    const m4 = new T.Matrix4(), q4 = new T.Quaternion(), eu = new T.Euler(0, 0, 0, 'YZX'), ps = new T.Vector3(), one = new T.Vector3(1, 1, 1);
    function person(k, kind, pose) { const L = LOOKS[kind], l = B[k]; let im = l[L.a % l.length]; if (k === 'mid') im = l.find(o => o.girl === (L.a & 1)) || im; const i = im.count++; im.setMatrixAt(i, m4); im.pose.setX(i, pose); const c = L.w || k === 'near' ? L.c : OWN[L.a]; im.top.setXYZW(i, c.r, c.g, c.b, k === 'near' ? L.w : L.w || 1); im.helm.setXYZ(i, L.h.r, L.h.g, L.h.b); }
    return {
      begin(x, z) { cx = x; cz = z; n = 0; if (!built && (DATA || load.done)) build(); },
      put(o) { if (n >= cap) return; const a = n * F, c = o.col || COLORS[0]; Z[a] = o.x; Z[a + 1] = o.y; Z[a + 2] = o.z; Z[a + 3] = o.yaw; Z[a + 4] = o.lean || 0; Z[a + 5] = o.pitch || 0; Z[a + 6] = ((o.kind | 0) % KINDS + KINDS) % KINDS; Z[a + 7] = c.r; Z[a + 8] = c.g; Z[a + 9] = c.b; Z[a + 10] = Math.min(1, Math.max(0, o.stop || 0)); Z[a + 11] = o.brake ? 2 : 1; Z[a + 12] = o.pillion ? 1 : 0; const d = Z[a + 13] = Math.hypot(o.x - cx, o.z - cz);
        let i = n++; while (i > 0 && Z[ord[i - 1] * F + 13] > d) { ord[i] = ord[i - 1]; i--; } ord[i] = a / F; }, // kept in order of the distance
      end() { if (!built) return; for (const im of all) im.count = 0; drawn[0] = drawn[1] = drawn[2] = 0;
        for (let q = 0; q < n; q++) { const a = ord[q] * F, d = Z[a + 13], N0 = B.near.length > 0, k = N0 && d < NR && drawn[0] < cn ? 'near' : N0 && d < MR && drawn[1] < cm ? 'mid' : 'far'; drawn[k === 'near' ? 0 : k === 'mid' ? 1 : 2]++;
          const st = Z[a + 10], le = Z[a + 4] * (1 - st); ps.set(Z[a], Z[a + 1] + Math.abs(Math.sin(le)) * 0.027, Z[a + 2]); eu.set(le, Z[a + 3] - Math.PI / 2, Z[a + 5]); q4.setFromEuler(eu); m4.compose(ps, q4, one); // over the flat of the tyre
          const s = S[k]; if (s) { const i = s.count++; s.setMatrixAt(i, m4); s.instanceColor.setXYZ(i, Z[a + 7], Z[a + 8], Z[a + 9]); s.lamp.setX(i, Z[a + 11]); } person(k, Z[a + 6], st); if (Z[a + 12]) person(k, (Z[a + 6] * 7 + 13) % KINDS, 2);
          eu.set(0, Z[a + 3] - Math.PI / 2, Z[a + 5]); q4.setFromEuler(eu); ps.y = Z[a + 1] + 0.02; m4.compose(ps, q4, one); S.blob.setMatrixAt(S.blob.count++, m4); }
        for (const im of all) { if (!im.count) continue; im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; if (im.lamp) im.lamp.needsUpdate = true; if (im.pose) im.pose.needsUpdate = im.top.needsUpdate = im.helm.needsUpdate = true; } },
      dispose() { for (const im of all) { if (im.parent) im.parent.remove(im); im.dispose(); } all.length = 0; built = false; n = 0; }, get stats() { return { near: drawn[0], mid: drawn[1], far: drawn[2] }; }, get meshes() { return all; },
    };
  }
  const go = () => load().then(() => { load.done = true; });
  return { load: go, make(grp, o) { go(); return make(grp, o); }, KINDS, COLORS, get data() { return DATA; } };
})();

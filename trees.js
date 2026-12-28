/* Street trees: a branching trunk plus alpha-cut leaf sprays, built in code at load time (one set per species group).
   Leaf and bark pictures: models/props/leaves/*.webp (AI generated, see tools/trees). TGPTrees.load(renderer) resolves to
   { parts: { tree_camphor: [{ g, m }, ...], ... }, atlas: { tex, cols, size } }; the atlas holds side views of the same
   models, photographed once by the renderer, for the crossed cards that stand in for them far away. */
(function () {
  'use strict';
  const T = THREE, DIR = 'models/props/leaves/';
  // h: height of the model (game.js scales by the surveyed height); base: where the crown starts; r: crown radius; n: sprays; s: spray size (m)
  const KINDS = {
    tree_camphor: { tex: 'leaf_camphor', h: 9.5, base: 2.9, r: 4.5, n: 160, s: 2.35, trunk: 0.19, bark: [0.50, 0.45, 0.39], limbs: 8, leaf: [0.60, 0.62, 0.58], seed: 11 },
    tree_banyan: { tex: 'leaf_banyan', h: 8.5, base: 2.5, r: 4.9, n: 200, s: 2.5, trunk: 0.30, bark: [0.47, 0.44, 0.40], limbs: 9, leaf: [0.78, 0.78, 0.76], seed: 23 },
    tree_luan: { tex: 'leaf_luan', h: 9.0, base: 2.8, r: 3.9, n: 130, s: 2.3, trunk: 0.16, bark: [0.45, 0.40, 0.34], limbs: 7, leaf: [0.66, 0.68, 0.64], seed: 37 },
    tree_palm: { tex: 'frond_palm', h: 9.8, palm: true, trunk: 0.135, bark: [0.47, 0.45, 0.41], leaf: [0.8, 0.82, 0.76], seed: 41 },
    tree_tall: { tex: 'leaf_tall', h: 10.5, base: 3.4, r: 3.5, n: 150, s: 2.4, trunk: 0.18, bark: [0.48, 0.45, 0.40], limbs: 8, leaf: [0.66, 0.68, 0.64], seed: 53 },
  };
  const rng = a => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  class Geo {
    constructor() { this.p = []; this.n = []; this.u = []; this.c = []; this.i = []; }
    v(p, n, u, v, c) { this.p.push(p.x, p.y, p.z); this.n.push(n.x, n.y, n.z); this.u.push(u, v); this.c.push(c[0], c[1], c[2]); return this.p.length / 3 - 1; }
    done() {
      const g = new T.BufferGeometry(), f = (a, k) => new T.Float32BufferAttribute(a, k);
      g.setAttribute('position', f(this.p, 3)); g.setAttribute('normal', f(this.n, 3)); g.setAttribute('uv', f(this.u, 2)); g.setAttribute('color', f(this.c, 3)); g.setIndex(this.i); g.computeBoundingSphere(); return g;
    }
  }
  function tube(G, pts, rad, seg, col) { // pts: centre line, rad: radius at each point
    const V = T.Vector3, a = new V(), b = new V(), d = new V(), ref = new V(1, 0, 0.3).normalize(); let last = null, len = 0;
    pts.forEach((p, k) => {
      d.copy(pts[Math.min(k + 1, pts.length - 1)]).sub(pts[Math.max(k - 1, 0)]).normalize(); a.crossVectors(d, ref).normalize(); b.crossVectors(d, a); if (k) len += p.distanceTo(pts[k - 1]);
      const ring = []; for (let s = 0; s <= seg; s++) { const t = s / seg * Math.PI * 2, n = new V().addScaledVector(a, Math.cos(t)).addScaledVector(b, Math.sin(t)), c = typeof col === 'function' ? col(k, p) : col; ring.push(G.v(p.clone().addScaledVector(n, rad[k]), n, s / seg * Math.max(1, Math.round(rad[0] * 5)), len / 1.3, c)); }
      if (last) for (let s = 0; s < seg; s++) G.i.push(last[s], last[s + 1], ring[s], ring[s], last[s + 1], ring[s + 1]);
      last = ring;
    });
  }
  function broadleaf(K) {
    const V = T.Vector3, r = rng(K.seed), wood = new Geo(), leaf = new Geo(), cy = (K.base + K.h) / 2 + 0.2, ry = (K.h - K.base) / 2, C = new V(0, cy, 0);
    const lean = new V((r() - 0.5) * 0.5, 0, (r() - 0.5) * 0.5), fork = K.base * 0.86, top = new V(lean.x, fork, lean.z);
    tube(wood, [new V(0, -0.3, 0), new V(0, 0.25, 0), new V(lean.x * 0.3, fork * 0.45, lean.z * 0.3), top], [K.trunk * 1.75, K.trunk * 1.15, K.trunk, K.trunk * 0.92], 8, (k) => k < 1 ? [0.7, 0.7, 0.7] : [1, 1, 1]);
    const tips = [];
    for (let i = 0; i < K.limbs; i++) { // limbs fan out from the fork, the last one goes straight up
      const up = i === K.limbs - 1, t = i / (K.limbs - 1) * Math.PI * 2 + r() * 0.7, reach = up ? 0.12 : 0.62 + r() * 0.16, e = new V(Math.cos(t) * K.r * reach, up ? K.h * 0.88 : cy + (r() - 0.35) * ry * 0.9, Math.sin(t) * K.r * reach);
      const m = top.clone().lerp(e, 0.5); m.y += up ? 0 : ry * 0.12; m.x *= 0.85; m.z *= 0.85;
      tube(wood, [top.clone().add(new V(0, -0.2, 0)), m, e], [K.trunk * 0.62, K.trunk * 0.4, K.trunk * 0.12], 5, [0.8, 0.8, 0.8]); tips.push(e);
      for (let j = 0; j < 2; j++) { const q = m.clone().lerp(e, 0.2 + 0.4 * j), w = new V(q.x + (r() - 0.5) * K.r, q.y + r() * ry * 0.6, q.z + (r() - 0.5) * K.r); tube(wood, [q, w], [K.trunk * 0.26, K.trunk * 0.07], 4, [0.7, 0.7, 0.7]); tips.push(w); }
    }
    // the crown is a handful of overlapping lobes around the limb tips, not one ball: gaps of sky stay between them
    const lobes = tips.map(p => ({ p: p.clone().lerp(C, 0.12), s: K.r * (0.34 + r() * 0.16) })), N = new V(), X = new V(), Y = new V(), P = new V();
    for (let i = 0; i < K.n; i++) {
      const L = lobes[i % lobes.length], u = r() * 2 - 1, t = r() * Math.PI * 2, q = Math.sqrt(1 - u * u); N.set(q * Math.cos(t), u * 0.9 + 0.1, q * Math.sin(t)).normalize();
      P.copy(L.p).addScaledVector(N, L.s * (0.45 + 0.55 * r())); P.y = Math.max(P.y, K.base + 0.35 * r()); P.y = Math.min(P.y, K.h - 0.3);
      const face = N.clone().add(new V((r() - 0.5) * 1.1, (r() - 0.3) * 0.9, (r() - 0.5) * 1.1)).normalize(); X.set(-face.z, 0, face.x); if (X.lengthSq() < 0.01) X.set(1, 0, 0); X.normalize(); Y.crossVectors(face, X).normalize();
      const roll = (r() - 0.5) * 1.6, x = X.clone().multiplyScalar(Math.cos(roll)).addScaledVector(Y, Math.sin(roll)), y = Y.clone().multiplyScalar(Math.cos(roll)).addScaledVector(X, -Math.sin(roll)), s = K.s * (0.38 + r() * 0.24), flip = r() < 0.5 ? 1 : 0, id = [];
      const out = P.clone().sub(C); out.set(out.x / K.r, out.y / ry, out.z / K.r); const depth = Math.min(1, out.length()), under = T.MathUtils.clamp((P.y - K.base) / (K.h - K.base), 0, 1);
      const sh = (0.42 + 0.58 * depth * depth) * (0.62 + 0.38 * under), v = 0.88 + r() * 0.24, col = [K.leaf[0] * sh * v * (0.95 + r() * 0.12), K.leaf[1] * sh * v, K.leaf[2] * sh * v]; // darker inside and underneath
      for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { const p = P.clone().addScaledVector(x, a * s).addScaledVector(y, b * s), n = p.clone().sub(C); n.set(n.x / K.r, n.y / ry * 1.1 + 0.35, n.z / K.r).normalize().lerp(N, 0.35).normalize(); id.push(leaf.v(p, n, (a + 1) / 2 * (1 - 2 * flip) + flip, (b + 1) / 2, col)); }
      leaf.i.push(id[0], id[1], id[2], id[1], id[3], id[2]);
    }
    return { wood: wood.done(), leaf: leaf.done() };
  }
  function palm(K) { // royal palm: smooth pale ringed trunk, a green crownshaft, arching fronds
    const V = T.Vector3, r = rng(K.seed), wood = new Geo(), leaf = new Geo(), hT = 7.0, green = [0.42, 0.62, 0.26];
    const ys = [-0.3, 0.2, 1.4, 3.2, 5.2, hT], rs = [1.5, 1.2, 1.0, 1.16, 1.0, 0.72], pt = ys.map(y => new V(Math.sin(y * 0.25) * 0.06, y, 0));
    tube(wood, pt, rs.map(k => k * K.trunk), 10, k => k < 1 ? [0.75, 0.72, 0.68] : [1, 1, 1]);
    const at = pt[pt.length - 1]; tube(wood, [at, at.clone().add(new V(0, 0.5, 0)), at.clone().add(new V(0, 1.25, 0))], [K.trunk * 0.82, K.trunk * 0.74, K.trunk * 0.34], 8, green);
    const top = at.clone().add(new V(0, 1.1, 0)), F = 16;
    for (let i = 0; i < F; i++) {
      const t = i * 2.39996 + r() * 0.3, rise = 1.25 - 1.5 * (i / F) + (r() - 0.5) * 0.2, L = 3.3 + r() * 0.5, W = 0.66, seg = 5, d = new V(Math.cos(t), 0, Math.sin(t)), side = new V(-d.z, 0, d.x), p = top.clone(), sh = 0.62 + 0.38 * (1 - i / F), v = 0.9 + r() * 0.2; let ang = rise, last = null;
      for (let s = 0; s <= seg; s++) {
        const dir = d.clone().multiplyScalar(Math.cos(ang)).add(new V(0, Math.sin(ang), 0)), up = d.clone().multiplyScalar(-Math.sin(ang)).add(new V(0, Math.cos(ang), 0)), row = [], c = [sh * v * K.leaf[0], sh * v * K.leaf[1], sh * v * K.leaf[2]];
        for (const a of [-1, 0, 1]) { const q = p.clone().addScaledVector(side, a * W).addScaledVector(up, a ? -0.24 : 0.04), n = up.clone().addScaledVector(side, a * 0.45); n.y += 0.4; row.push(leaf.v(q, n.normalize(), (a + 1) / 2, s / seg, c)); }
        if (last) for (let a = 0; a < 2; a++) leaf.i.push(last[a], last[a + 1], row[a], row[a], last[a + 1], row[a + 1]);
        last = row; p.addScaledVector(dir, L / seg); ang -= 0.34 + 0.06 * s;
      }
    }
    return { wood: wood.done(), leaf: leaf.done() };
  }
  // leaves: lit the same from both sides, with some light coming through against the sun
  function leafMaterial(map) {
    const m = new T.MeshLambertMaterial({ map, vertexColors: true, alphaTest: 0.4, side: T.DoubleSide });
    m.onBeforeCompile = sh => {
      sh.fragmentShader = sh.fragmentShader.replace(/\( gl_FrontFacing \) \? vLightFront : vLightBack/g, '(vLightFront + 0.45 * vLightBack)').replace(/\( gl_FrontFacing \) \? vIndirectFront : vIndirectBack/g, 'vIndirectFront');
    };
    m.userData.depth = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, map, alphaTest: 0.4, side: T.DoubleSide }); m.userData.prop = true; return m;
  }
  function photograph(renderer, parts, names) { // side views for the far cards: colour only, the cards are lit in the world
    const S = 256, rt = new T.WebGLRenderTarget(S * names.length, S, { format: T.RGBAFormat, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, generateMipmaps: true }); rt.texture.encoding = T.sRGBEncoding; rt.texture.anisotropy = 4;
    const sc = new T.Scene(), size = {}, old = { rt: renderer.getRenderTarget(), c: renderer.getClearColor(new T.Color()), a: renderer.getClearAlpha(), ac: renderer.autoClear, sh: renderer.shadowMap.autoUpdate };
    renderer.shadowMap.autoUpdate = false; renderer.setRenderTarget(rt); renderer.setClearColor(new T.Color(0.05, 0.08, 0.03), 0); renderer.clear(); renderer.autoClear = false;
    names.forEach((k, i) => {
      const box = new T.Box3(); for (const { g } of parts[k]) { g.computeBoundingBox(); box.union(g.boundingBox); } const w = 2 * Math.max(box.max.x, -box.min.x, box.max.z, -box.min.z), s = size[k] = Math.max(w, box.max.y) * 1.02;
      const cam = new T.OrthographicCamera(-s / 2, s / 2, s, 0, 0.1, 100); cam.position.set(0, 0, 40); const ms = parts[k].map(({ g, m }) => { const o = new T.Mesh(g, new T.MeshBasicMaterial({ map: m.map, color: m.color, vertexColors: true, alphaTest: m.alphaTest, side: T.DoubleSide, toneMapped: false, fog: false })); sc.add(o); return o; });
      rt.viewport.set(i * S, 0, S, S); rt.scissor.set(i * S, 0, S, S); rt.scissorTest = true; renderer.setRenderTarget(rt); renderer.render(sc, cam); ms.forEach(o => { sc.remove(o); o.material.dispose(); });
    });
    renderer.setRenderTarget(old.rt); renderer.setClearColor(old.c, old.a); renderer.autoClear = old.ac; renderer.shadowMap.autoUpdate = old.sh; rt.viewport.set(0, 0, S * names.length, S); rt.scissorTest = false;
    return { tex: rt.texture, cols: names.length, size };
  }
  // a crown in the street photos is a greyer, bluer green than single leaves (CIELAB b* 2 against 23)
  function muted(t) { const im = t.image, c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d'); x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, c.width, c.height), p = d.data;
    for (let i = 0; i < p.length; i += 4) { const y = 0.3 * p[i] + 0.59 * p[i + 1] + 0.11 * p[i + 2]; p[i] += (y * 0.94 - p[i]) * 0.5; p[i + 1] += (y * 1.02 - p[i + 1]) * 0.5; p[i + 2] += (y * 0.88 - p[i + 2]) * 0.55; } x.putImageData(d, 0, 0); return new T.CanvasTexture(c); }
  function load(renderer) {
    const L = new T.TextureLoader(), get = (n, rep) => new Promise((ok, no) => L.load(DIR + n + '.webp', t => { if (/^(leaf|frond)/.test(n)) t = muted(t); t.encoding = T.sRGBEncoding; t.anisotropy = 4; if (rep) t.wrapS = t.wrapT = T.RepeatWrapping; ok(t); }, undefined, () => no(new Error(n))));
    const names = Object.keys(KINDS);
    return Promise.all([get('bark_tree', true), ...names.map(k => get(KINDS[k].tex))]).then(([bark, ...tx]) => {
      const parts = {};
      names.forEach((k, i) => {
        const K = KINDS[k], G = K.palm ? palm(K) : broadleaf(K), wm = new T.MeshLambertMaterial({ map: K.palm ? null : bark, color: (K.palm ? new T.Color(...K.bark).convertSRGBToLinear() : new T.Color(1.25, 1.4, 1.5)), vertexColors: true }); wm.userData.prop = true;
        parts[k] = [{ g: G.leaf, m: leafMaterial(tx[i]) }, { g: G.wood, m: wm }];
      });
      return { parts, atlas: photograph(renderer, parts, names) };
    });
  }
  window.TGPTrees = { load, KINDS };
})();

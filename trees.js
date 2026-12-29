/* Street trees: a branching trunk plus alpha-cut leaf sprays, built in code at load time (one set per species group).
   Leaf sprays: pieces of real crowns from Mapillary street photos, 2 x 2 to a picture (tools/trees/photo_leaves.py, CC BY-SA 4.0,
   models/props/leaves/CREDITS.md); bark and palm frond are AI generated (tools/trees). TGPTrees.load(renderer) resolves to
   { parts: { tree_camphor: [{ g, m }, ...], ... }, atlas: { tex, cols, size } }; the atlas holds side views of the same
   models, photographed once by the renderer, for the crossed cards that stand in for them far away. */
(function () {
  'use strict';
  const T = THREE, DIR = 'models/props/leaves/';
  // h, r: height and crown radius of the finished model (game.js scales by the surveyed ones: NATIVE_H, NATIVE_R); base: where the
  // crown starts; tiers: flat layers up a straight stem, else limbs fanning from a fork; n: leaf sprays a clump; s: spray size (m); flat: clump height / width
  const KINDS = {
    tree_camphor: { tex: 'spray_camphor', h: 9.5, base: 4.6, r: 4.9, w: 4.9, n: 5, s: 1.75, flat: 0.62, trunk: 0.17, bark: [0.42, 0.40, 0.38], limbs: 8, leaf: [0.370, 0.400, 0.380], seed: 11 },
    tree_banyan: { tex: 'spray_banyan', h: 8.5, base: 4.1, r: 5.3, w: 5.3, n: 6, s: 1.9, flat: 0.7, trunk: 0.27, bark: [0.42, 0.41, 0.39], limbs: 8, leaf: [0.340, 0.370, 0.360], seed: 23 },
    tree_luan: { tex: 'spray_luan', h: 9.0, base: 4.5, r: 4.3, w: 4.3, n: 5, s: 1.7, flat: 0.6, trunk: 0.14, bark: [0.40, 0.37, 0.34], limbs: 7, leaf: [0.400, 0.420, 0.370], seed: 37 },
    tree_palm: { tex: 'frond_palm', h: 9.8, palm: true, trunk: 0.105, bark: [0.40, 0.41, 0.41], leaf: [0.340, 0.360, 0.440], seed: 41 },
    tree_tall: { tex: 'spray_tall', h: 10.5, base: 5.2, r: 3.9, w: 3.9, n: 5, s: 1.6, flat: 0.42, tiers: 5, trunk: 0.16, bark: [0.42, 0.41, 0.39], leaf: [0.360, 0.400, 0.390], seed: 53 },
  };
  const rng = a => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  class Geo {
    constructor() { this.p = []; this.n = []; this.u = []; this.c = []; this.o = []; this.i = []; }
    v(p, n, u, v, c, ox = 0, oy = 0) { this.p.push(p.x, p.y, p.z); this.o.push(ox, oy); this.n.push(n.x, n.y, n.z); this.u.push(u, v); this.c.push(c[0], c[1], c[2]); return this.p.length / 3 - 1; }
    done() {
      const g = new T.BufferGeometry(), f = (a, k) => new T.Float32BufferAttribute(a, k);
      g.setAttribute('position', f(this.p, 3)); g.setAttribute('normal', f(this.n, 3)); g.setAttribute('uv', f(this.u, 2)); g.setAttribute('color', f(this.c, 3)); g.setAttribute('aOff', f(this.o, 2)); g.setIndex(this.i); g.computeBoundingSphere(); return g;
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
    const V = T.Vector3, r = rng(K.seed), wood = new Geo(), leaf = new Geo(), top = K.h - 0.7, R = K.r * 0.8, clumps = [], dark = [0.62, 0.62, 0.62];
    const wob = a => (r() - 0.5) * a;
    const bough = (a, b, r0, r1, sag, seg) => { // a limb that bends: out first, then up to the light
      const pts = [], rad = []; for (let i = 0; i <= 4; i++) { const t = i / 4, p = a.clone().lerp(b, t); p.y -= Math.sin(t * Math.PI) * sag; if (i && i < 4) { p.x += wob(0.28); p.y += wob(0.2); p.z += wob(0.28); } pts.push(p); rad.push(r0 + (r1 - r0) * Math.pow(t, 0.8)); }
      tube(wood, pts, rad, seg, dark); return pts;
    };
    const fy = K.tiers ? top : K.base * 0.85, lean = K.tiers ? 0.25 : 0.55, stem = [new V(0, -0.3, 0), new V(0, 0.2, 0)], sr = [K.trunk * 1.7, K.trunk * 1.15], dx = wob(lean * 2), dz = wob(lean * 2);
    for (let i = 1; i <= 5; i++) { const t = i / 5; stem.push(new V(dx * t + wob(0.12), 0.2 + (fy - 0.2) * t, dz * t + wob(0.12))); sr.push(K.trunk * (K.tiers ? 1 - 0.85 * t : 1 - 0.18 * t)); }
    tube(wood, stem, sr, 8, k => k < 1 ? [0.6, 0.6, 0.6] : [0.9, 0.9, 0.9]);
    const at = y => { for (let i = 1; i < stem.length; i++) if (stem[i].y >= y) return stem[i - 1].clone().lerp(stem[i], (y - stem[i - 1].y) / (stem[i].y - stem[i - 1].y)); return stem[stem.length - 1].clone(); };
    if (K.tiers) for (let l = 0; l < K.tiers; l++) { // whorls of level branches with sky between the layers
      const f = l / (K.tiers - 1), y = K.base + (top - K.base) * f, w = R * (1 - 0.62 * f * f), k = l === K.tiers - 1 ? 2 : 5 - (l >> 1), t0 = r() * 6.28;
      for (let i = 0; i < k; i++) { const t = t0 + i / k * Math.PI * 2 + wob(0.6), q = w * (0.72 + r() * 0.3), e = new V(Math.cos(t) * q, y + 0.35 + wob(0.5), Math.sin(t) * q), pts = bough(at(y - 0.25), e, K.trunk * 0.34 * (1 - 0.5 * f), 0.02, 0.15, 4); clumps.push({ p: e, s: 1.25 - 0.3 * f }, { p: pts[2].clone().add(new V(wob(0.5), 0.3, wob(0.5))), s: 1.1 - 0.25 * f }); }
    } else {
      const fork = stem[stem.length - 1], ry = top - K.base, dome = (t, u, k) => new V(Math.cos(t) * R * Math.sqrt(1 - u * u) * k, K.base + 0.5 + ry * 0.92 * (1 - Math.pow(1 - u, 1.6)) * k, Math.sin(t) * R * Math.sqrt(1 - u * u) * k); // points on a half ellipsoid
      for (let i = 0; i < K.limbs; i++) {
        const t = i * 2.39996 + wob(0.5), u = 0.12 + 0.8 * ((i + 0.5) / K.limbs), e = dome(t, u, 0.62 + r() * 0.12), pts = bough(at(fy * (0.8 + 0.2 * r())), e, K.trunk * (0.42 + 0.14 * r()), K.trunk * 0.14, 0.15, 5); clumps.push({ p: e, s: K.r * 0.36 });
        for (let j = 0; j < 4; j++) { const w = dome(t + (j - 1.5) * 0.42 + wob(0.3), T.MathUtils.clamp(u + wob(0.7), 0.02, 0.97), 0.86 + r() * 0.2); bough(pts[2 + j % 3], w, K.trunk * 0.17, 0.012, 0.1, 3); clumps.push({ p: w, s: K.r * (0.24 + r() * 0.1) }); }
      }
    }
    // each clump: small sprays over a flattened shell. A spray is a point plus a corner offset (aOff) that the shader lays out facing the eye
    const N = new V(), P = new V(), S = new V();
    let sOld = 0, sNew = 0; for (const c of clumps) for (let i = 0; i < K.n; i++) {
      const u = r() * 1.75 - 0.75, t = r() * Math.PI * 2, q = Math.sqrt(1 - u * u), d = 0.3 + 1.25 * Math.sqrt(r()) * (0.75 + 0.5 * r()); N.set(q * Math.cos(t), u, q * Math.sin(t));
      P.set(c.p.x + N.x * c.s * d, Math.max(K.base - 0.1, c.p.y + N.y * c.s * K.flat * d), c.p.z + N.z * c.s * d);
      const h = T.MathUtils.clamp((P.y - K.base) / (top - K.base), 0, 1), rim = Math.min(1, Math.hypot(P.x, P.z) / R), lit = 0.5 + 0.4 * u; // light falls on the top of a clump and the rim of the crown
      // a crown in the street photos is dark inside and underneath, with whole clumps lit at the top and the rim (L* spread 15 to 17, ours had 11)
      const old = (0.8 + 0.2 * lit) * (0.66 + 0.34 * h) * (0.76 + 0.24 * rim), sh = (0.8 + 0.2 * lit) * (0.45 + 0.55 * h) * (0.66 + 0.34 * rim); sOld += old; sNew += sh; const cu = r() < 0.5 ? 0 : 0.5, cv = r() < 0.5 ? 0 : 0.5, v = 0.86 + r() * 0.28, warm = 0.95 + r() * 0.12, s = K.s * 0.75 * (0.36 + r() * 0.26), a = wob(1.7), ca = Math.cos(a) * s, sa = Math.sin(a) * s, flip = r() < 0.5 ? 1 : 0, id = [];
      S.set(P.x / K.r + N.x * 0.45, 0.5 + N.y * 0.35 + h * 0.4, P.z / K.r + N.z * 0.45).normalize();
      for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { const ox = x * ca - y * sa, oy = x * sa + y * ca, g = sh * v * (1 + 0.22 * oy / s); id.push(leaf.v(P, S, cu + 0.5 * ((x + 1) / 2 * (1 - 2 * flip) + flip), cv + 0.25 * (y + 1), [K.leaf[0] * g * warm, K.leaf[1] * g, K.leaf[2] * g], ox, oy)); }
      leaf.i.push(id[0], id[1], id[2], id[1], id[3], id[2]);
    }
    { const k = GAIN * sOld / sNew; for (let i = 0; i < leaf.c.length; i++) leaf.c[i] *= k; } // the light overall as before (GAIN: what the eye at street level sees is the darker underside), only the spread grows
    let mx = 0, my = 0; for (let i = 0; i < leaf.p.length; i += 3) { mx = Math.max(mx, Math.hypot(leaf.p[i], leaf.p[i + 2])); my = Math.max(my, leaf.p[i + 1]); } // to the size game.js counts on
    const kx = ((K.w || K.r) - K.s * 0.4) / mx, ky = (K.h - K.s * 0.4) / my; for (const G of [wood, leaf]) for (let i = 0; i < G.p.length; i += 3) { G.p[i] *= kx; G.p[i + 1] *= ky; G.p[i + 2] *= kx; }
    return { wood: wood.done(), leaf: leaf.done(), pad: K.s * 0.6 };
  }
  function palm(K) { // royal palm: smooth pale ringed trunk, a green crownshaft, arching fronds
    const V = T.Vector3, r = rng(K.seed), wood = new Geo(), leaf = new Geo(), hT = 7.6, green = [0.42, 0.62, 0.26];
    const ys = [-0.3, 0.2, 1.4, 3.2, 5.2, hT], rs = [1.5, 1.2, 1.0, 1.16, 1.0, 0.72], pt = ys.map(y => new V(Math.sin(y * 0.25) * 0.06, y, 0));
    tube(wood, pt, rs.map(k => k * K.trunk), 10, k => k < 1 ? [0.75, 0.72, 0.68] : [1, 1, 1]);
    const at = pt[pt.length - 1]; tube(wood, [at, at.clone().add(new V(0, 0.5, 0)), at.clone().add(new V(0, 1.25, 0))], [K.trunk * 0.82, K.trunk * 0.74, K.trunk * 0.34], 8, green);
    const top = at.clone().add(new V(0, 1.1, 0)), F = 11;
    for (let i = 0; i < F; i++) {
      const t = i * 2.39996 + r() * 0.3, rise = 1.25 - 1.5 * (i / F) + (r() - 0.5) * 0.2, L = 2.3 + r() * 0.5, W = 0.55, seg = 5, d = new V(Math.cos(t), 0, Math.sin(t)), side = new V(-d.z, 0, d.x), p = top.clone(), sh = 0.62 + 0.38 * (1 - i / F), v = 0.9 + r() * 0.2; let ang = rise, last = null;
      for (let s = 0; s <= seg; s++) {
        const dir = d.clone().multiplyScalar(Math.cos(ang)).add(new V(0, Math.sin(ang), 0)), up = d.clone().multiplyScalar(-Math.sin(ang)).add(new V(0, Math.cos(ang), 0)), row = [], c = [sh * v * K.leaf[0], sh * v * K.leaf[1], sh * v * K.leaf[2]];
        for (const a of [-1, 0, 1]) { const q = p.clone().addScaledVector(side, a * W).addScaledVector(up, a ? -0.24 : 0.04), n = up.clone().addScaledVector(side, a * 0.45); n.y += 0.4; row.push(leaf.v(q, n.normalize(), (a + 1) / 2, s / seg, c)); }
        if (last) for (let a = 0; a < 2; a++) leaf.i.push(last[a], last[a + 1], row[a], row[a], last[a + 1], row[a + 1]);
        last = row; p.addScaledVector(dir, L / seg); ang -= 0.4 + 0.06 * s;
      }
    }
    return { wood: wood.done(), leaf: leaf.done() };
  }
  // leaf sprays always face the eye (or the sun, in the shadow pass), so none is ever seen edge-on as a streak or a loose sliver
  function facing(sh) {
    sh.vertexShader = 'attribute vec2 aOff;\n' + sh.vertexShader.replace('#include <defaultnormal_vertex>', '#include <defaultnormal_vertex>\n transformedNormal = normalize(normalize(transformedNormal) + vec3(aOff * 0.5, 0.0));')
      .replace('#include <project_vertex>', `#include <project_vertex>
        { vec2 k = vec2(1.0);
        #ifdef USE_INSTANCING
          k = vec2(length(instanceMatrix[0].xyz), length(instanceMatrix[1].xyz));
        #endif
        mvPosition.xy += aOff * k; gl_Position = projectionMatrix * mvPosition; }`)
      .replace('#include <worldpos_vertex>', `#include <worldpos_vertex>
        #if defined( USE_SHADOWMAP ) && ! defined( DEPTH_PACKING )
          worldPosition.xyz += transpose(mat3(viewMatrix)) * vec3(aOff, 0.0); // each corner looks up its own shade
        #endif`);
  }
  // the leaf sprays go half way to a grey that barely leans blue (1.1 turned the trees slate blue under an overcast, rain and dusk sky; trees in the 66 views: chroma 13.4, a* -7.8, b* 9.5; in the photos 6 to 8.5,
  // -3 to -4, 3). In the shader, not on a canvas copy of the picture: that loses the colour under the transparent pixels and every
  // leaf gets a dark fringe (measured: L* 26 -> 21.6, detail 15.9 -> 19.9). uMute: the grey's tint, and how far (0 for the palm, whose picture is muted already)
  const GAIN = 1.1, MUTE = new T.Vector4(1.0, 1.0, 1.03, 0.5), NONE = new T.Vector4(1, 1, 1, 0);
  function grade(sh, mute) {
    sh.uniforms.uMute = { value: mute };
    sh.fragmentShader = 'uniform vec4 uMute;\n' + sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n diffuseColor.rgb = mix(diffuseColor.rgb, dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722)) * uMute.rgb, uMute.a);');
  }
  // leaves: lit the same from both sides, with some light coming through against the sun
  function leafMaterial(map, mute) {
    const m = new T.MeshLambertMaterial({ map, vertexColors: true, alphaTest: 0.4, side: T.DoubleSide });
    m.onBeforeCompile = sh => {
      facing(sh); grade(sh, mute);
      sh.fragmentShader = sh.fragmentShader.replace(/\( gl_FrontFacing \) \? vLightFront : vLightBack/g, '(1.35 * vLightFront + 0.7 * vLightBack)').replace(/\( gl_FrontFacing \) \? vIndirectFront : vIndirectBack/g, '2.5 * vIndirectFront')
        .replace(/getShadowMask\(\)/g, '(0.42 + 0.58 * getShadowMask())'); // leaves let light through
    };
    m.userData.depth = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, map, alphaTest: 0.4, side: T.DoubleSide }); m.userData.depth.onBeforeCompile = facing; m.userData.leaf = m.userData.prop = true; m.userData.mute = mute; return m;
  }
  function photograph(renderer, parts, names) { // side views for the far cards: colour only, the cards are lit in the world
    const S = 256, rt = new T.WebGLRenderTarget(S * names.length, S, { format: T.RGBAFormat, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, generateMipmaps: true }); rt.texture.encoding = T.sRGBEncoding; rt.texture.anisotropy = 4;
    const sc = new T.Scene(), size = {}, old = { rt: renderer.getRenderTarget(), c: renderer.getClearColor(new T.Color()), a: renderer.getClearAlpha(), ac: renderer.autoClear, sh: renderer.shadowMap.autoUpdate };
    renderer.shadowMap.autoUpdate = false; renderer.setRenderTarget(rt); renderer.setClearColor(new T.Color(0.05, 0.08, 0.03), 0); renderer.clear(); renderer.autoClear = false;
    names.forEach((k, i) => {
      const box = new T.Box3(); for (const { g } of parts[k]) { g.computeBoundingBox(); box.union(g.boundingBox); } box.expandByScalar(parts[k].pad); const w = 2 * Math.max(box.max.x, -box.min.x, box.max.z, -box.min.z), s = size[k] = Math.max(w, box.max.y) * 1.02;
      const cam = new T.OrthographicCamera(-s / 2, s / 2, s, 0, 0.1, 100); cam.position.set(0, 0, 40); const ms = parts[k].map(({ g, m }) => { const b = new T.MeshBasicMaterial({ map: m.map, color: m.color, vertexColors: true, alphaTest: m.alphaTest, side: T.DoubleSide, toneMapped: false, fog: false }), o = new T.Mesh(g, b); if (m.userData.leaf) b.onBeforeCompile = sh => { facing(sh); grade(sh, m.userData.mute); }; sc.add(o); return o; });
      rt.viewport.set(i * S, 0, S, S); rt.scissor.set(i * S, 0, S, S); rt.scissorTest = true; renderer.setRenderTarget(rt); renderer.render(sc, cam); ms.forEach(o => { sc.remove(o); o.material.dispose(); });
    });
    renderer.setRenderTarget(old.rt); renderer.setClearColor(old.c, old.a); renderer.autoClear = old.ac; renderer.shadowMap.autoUpdate = old.sh; rt.viewport.set(0, 0, S * names.length, S); rt.scissorTest = false;
    return { tex: rt.texture, cols: names.length, size };
  }
  // a crown in the street photos is a greyer, bluer green than single leaves (CIELAB b* 2 against 23)
  function muted(t) { const im = t.image, c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d'); x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, c.width, c.height), p = d.data;
    for (let i = 0; i < p.length; i += 4) { const y = 0.3 * p[i] + 0.59 * p[i + 1] + 0.11 * p[i + 2]; p[i] += (y * 0.94 - p[i]) * 0.5; p[i + 1] += (y * 1.02 - p[i + 1]) * 0.5; p[i + 2] += (y * 0.88 - p[i + 2]) * 0.55; } x.putImageData(d, 0, 0); return new T.CanvasTexture(c); }
  function load(renderer) {
    const L = new T.TextureLoader(), get = (n, rep) => new Promise((ok, no) => L.load(DIR + n + '.webp', t => { if (/^frond/.test(n)) t = muted(t); t.encoding = T.sRGBEncoding; t.anisotropy = 4; if (rep) t.wrapS = t.wrapT = T.RepeatWrapping; ok(t); }, undefined, () => no(new Error(n))));
    const names = Object.keys(KINDS);
    return Promise.all([get('bark_tree', true), ...names.map(k => get(KINDS[k].tex))]).then(([bark, ...tx]) => {
      const parts = {};
      names.forEach((k, i) => {
        const K = KINDS[k], G = K.palm ? palm(K) : broadleaf(K), wm = new T.MeshLambertMaterial({ map: K.palm ? null : bark, color: K.palm ? new T.Color(...K.bark).convertSRGBToLinear() : new T.Color(K.bark[0] * 1.5, K.bark[1] * 1.7, K.bark[2] * 1.9), vertexColors: true }); wm.userData.prop = true;
        parts[k] = [{ g: G.leaf, m: leafMaterial(tx[i], K.palm ? NONE : MUTE) }, { g: G.wood, m: wm }]; parts[k].pad = G.pad || 0;
      });
      return { parts, atlas: photograph(renderer, parts, names) };
    });
  }
  window.TGPTrees = { load, KINDS };
})();

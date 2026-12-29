/* Street life around the Taipei circuits: people on the pavements and cars that drive up the side streets and wait at the
   closed road. People: Microsoft Rocketbox avatars (MIT), baked to vertex animation by tools/people; cars: built in code.
   Nothing here is on the circuit or collides. TGPLife.load() → build(ctx) for a new track → update(dt, camera) every frame. */
(function () {
  'use strict';
  const T = THREE, DIR = 'models/people/';
  let DATA = null, A = null; // DATA: the baked people; A: the active track's people and cars
  const lin = h => new T.Color(h).convertSRGBToLinear();
  const rng = a => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

  /* ---- people */
  function load() {
    return load.p || (load.p = Promise.all([fetch(DIR + 'people.json').then(r => { if (!r.ok) throw new Error('people.json'); return r.json(); }), fetch(DIR + 'people.bin').then(r => { if (!r.ok) throw new Error('people.bin'); return r.arrayBuffer(); })]).then(([j, b]) => {
      const tl = new T.TextureLoader();
      DATA = { j, people: j.people.map(p => {
        const F = j.frames, pos = new Int16Array(b, p.pos, p.nv * F * 3), nor = new Int8Array(b, p.nor, p.nv * F * 3), P = new Float32Array(p.nv * F * 4), N = new Uint8Array(p.nv * F * 4);
        for (let i = 0; i < p.nv * F; i++) for (let k = 0; k < 3; k++) { P[i * 4 + k] = pos[i * 3 + k] * j.q; N[i * 4 + k] = nor[i * 3 + k] + 128; }
        const tex = (a, t) => { const x = new T.DataTexture(a, p.nv, F, T.RGBAFormat, t); x.minFilter = x.magFilter = T.NearestFilter; x.generateMipmaps = false; x.needsUpdate = true; return x; };
        const g = new T.BufferGeometry(), id = new Float32Array(p.nv); for (let i = 0; i < p.nv; i++) id[i] = i;
        g.setAttribute('position', new T.BufferAttribute(new Float32Array(P.length / F / 4 * 3).map((_, i) => P[(i / 3 | 0) * 4 + i % 3]), 3)); g.setAttribute('normal', new T.BufferAttribute(new Float32Array(p.nv * 3).map((_, i) => nor[i] / 127), 3));
        g.setAttribute('uv', new T.BufferAttribute(new Uint16Array(b, p.uv, p.nv * 2), 2, true)); g.setAttribute('aV', new T.BufferAttribute(id, 1)); g.setIndex(new T.BufferAttribute(new Uint16Array(b, p.idx, p.ni), 1));
        const map = tl.load(DIR + p.name + '.webp'); map.encoding = T.sRGBEncoding; map.flipY = false; map.anisotropy = 4;
        return { g, map, P: tex(P, T.FloatType), N: tex(N, T.UnsignedByteType), p };
      }) }; return DATA;
    }));
  }
  function personMaterial(D, F, W) { // aPose: x < 0 → walking at cycle phase -x - 1, else a still frame
    const u = { uP: { value: D.P }, uN: { value: D.N } };
    const hook = sh => { Object.assign(sh.uniforms, u);
      sh.vertexShader = `attribute float aV; attribute float aPose; uniform sampler2D uP, uN;
        vec4 vat(sampler2D t, float f){ return texture2D(t, vec2((aV + 0.5) / ${D.p.nv.toFixed(1)}, (f + 0.5) / ${F.toFixed(1)})); }
        vec4 pose(sampler2D t){ if (aPose >= 0.0) return vat(t, aPose); float c = fract(-aPose) * ${W.toFixed(1)}, a = floor(c); return mix(vat(t, a), vat(t, mod(a + 1.0, ${W.toFixed(1)})), c - a); }
        ` + sh.vertexShader.replace('#include <beginnormal_vertex>', 'vec3 objectNormal = normalize(pose(uN).xyz * 255.0 - 128.0);').replace('#include <begin_vertex>', 'vec3 transformed = pose(uP).xyz;'); };
    const m = new T.MeshLambertMaterial({ map: D.map, alphaTest: 0.45, side: T.DoubleSide }); m.onBeforeCompile = hook; m.customProgramCacheKey = () => 'person' + D.p.nv;
    const d = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, map: D.map, alphaTest: 0.45 }); d.onBeforeCompile = hook; d.customProgramCacheKey = () => 'personD' + D.p.nv; return [m, d];
  }
  function placePeople(c) {
    const { W, spots, free, behind, onDeck } = c, n = W.n, ds = W.ds, r = rng(c.seed || n * 3 + 5), list = [], kinds = DATA.people.length, used = new Map(), cell = (x, z) => (x >> 2) + ',' + (z >> 2);
    const fine = (x, z) => Math.round(x) + '/' + Math.round(z); for (const s of spots) if (s.kind === 'scooter_row' || s.r) for (let a = -1, q = s.r || 0.6; a <= 1; a++) for (let b = -1; b <= 1; b++) used.set(fine(s.x + a * q, s.z + b * q), 1); else if (!s.overhead) used.set(cell(s.x, s.z), 1);
    const clear = (x, z) => !used.has(cell(x, z)) && !used.has(fine(x, z)) && free(x, z, 0.35), last = [-1, -1];
    const kind = () => { let k; do k = Math.floor(r() * kinds); while (last.includes(k)); last.shift(); last.push(k); return k; };
    const at = (k, l) => { k = (k % n + n) % n; return [W.x[k] + W.lx[k] * l, W.z[k] + W.lz[k] * l]; };
    for (const sd of [1, -1]) { const H = sd > 0 ? W.hwL : W.hwR, md = sd > 0 ? W.medL : W.medR, ok = new Float32Array(n);
      for (let k = 0; k < n; k++) { if (onDeck(k) || (md && md.length === n && md[k]) || c.can && !c.can(k, sd)) continue; for (const o of c.offs || [3.3, 4.1, 4.9]) { const [x, z] = at(k, sd * (H[k] + o)); if (clear(x, z)) { ok[k] = o; break; } } }
      for (let k = 0; k < n; k++) { const j = (k + 1) % n; if (!ok[k] || !ok[j]) continue; const [x0, z0] = at(k, sd * (H[k] + ok[k] + 0.9)), [x1, z1] = at(j, sd * (H[j] + ok[j] + 0.9)); if ((x1 - x0) * (W.x[j] - W.x[k]) + (z1 - z0) * (W.z[j] - W.z[k]) < 0.15 * ds * ds) ok[k] = 0; } // inside a tight corner the pavement line folds back: nobody walks through it
      const whole = (a, e, off) => { for (let k = a; k < e; k++) for (let t = 0; t < 1; t += 0.25) { const [x0, z0] = at(k, sd * (H[k] + ok[k] + off)), [x1, z1] = at(k + 1, sd * (H[(k + 1) % n] + (ok[(k + 1) % n] || ok[k]) + off)); if (!free(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, 0.2)) return false; } return true; }; // the whole walk is clear at this offset
      for (let k = 0; k < n;) { if (!ok[k]) { k++; continue; } let e = k; while (e + 1 < n && ok[e + 1] && Math.abs(ok[e + 1] - ok[e]) < 1) e++; const L = (e - k) * ds;
        if (L > 14) { const cnt = Math.max(1, Math.round(L / 9 * (c.den || 1) * (0.6 + r() * 0.8))); // walkers up and down this stretch, now and then a couple side by side
          for (let i = 0; i < cnt; i++) { const s = r() * L, dir = r() < 0.5 ? 1 : -1, v = 0.9 + r() * 0.25, side = (r() - 0.5) * 0.7, pair = r() < 0.22 ? 2 : 1;
            for (let q = 0; q < pair; q++) if (whole(k, e, side + q * 0.62)) list.push({ W, kind: kind(), a: k, L, s, dir, v, sd, H, ok, off: side + q * 0.62, ph: r(), h: 0.92 + r() * 0.07 }); } }
        if (L > 6) for (let s = 4 + r() * 20; s < L - 2; s += (16 + r() * 30) / (c.den || 1)) { // standing: on the phone, chatting in twos, or at the kerb watching the race
          const kk = k + Math.round(s / ds), g = r(), m = g < 0.45 ? 1 : 2, o = g < 0.45 && r() < 0.5 ? 2.5 : ok[kk % n] + 0.3, [x, z] = at(kk, sd * (H[kk % n] + o)), yaw = Math.atan2(-W.lx[kk % n] * sd, -W.lz[kk % n] * sd); if (!clear(x, z)) continue;
          for (let q = 0; q < m; q++) { const t = m > 1 ? q * Math.PI + r() * 0.5 : 0; const px = x + (m > 1 ? Math.sin(t) * 0.42 : 0), pz = z + (m > 1 ? Math.cos(t) * 0.42 : 0); if (free(px, pz, 0.2)) list.push({ kind: kind(), x: px, z: pz, yaw: m > 1 ? t + Math.PI : yaw + (r() - 0.5), pose: m > 1 ? 18 - (r() < 0.4 ? 2 : 0) : o < 3 ? 16 : 17, h: 0.92 + r() * 0.07 }); } }
        k = e + 1; } }
    return list;
  }

  /* ---- cars */
  function carParts(type) { // x: right, y: up, z: forward; four groups: paint (tinted), glass, dark trim, lamps
    const G = { paint: [[], []], glass: [[], []], trim: [[], []], lamp: [[], [], []] };
    const quad = (k, a, b, c, d, col) => { const P = G[k][0]; for (const v of [a, b, c, a, c, d]) { P.push(...v); if (col) G.lamp[2].push(...col); } };
    const both = (k, a, b, c, d, col) => { quad(k, a, b, c, d, col); const m = v => [-v[0], v[1], v[2]]; quad(k, m(d), m(c), m(b), m(a), col); };
    const van = type === 'van', suv = type === 'suv', L = van ? 2.35 : suv ? 2.26 : 2.28, w = van ? 0.86 : suv ? 0.92 : 0.89, H = van ? 1.9 : suv ? 1.68 : 1.46, WR = suv ? 0.36 : 0.32;
    // lower body: [z, half width, bottom, shoulder, top]
    const B = van ? [[L, 0.76, 0.34, 0.62, 0.74], [L - 0.12, w - 0.03, 0.24, 0.8, 0.96], [L - 0.75, w, 0.22, 0.92, 1.1], [0, w, 0.22, 0.95, 1.1], [-L + 0.2, w, 0.24, 0.95, 1.1], [-L, w - 0.04, 0.34, 0.9, 1.06]]
      : suv ? [[L, 0.68, 0.425, 0.69, 0.79], [L - 0.12, 0.8, 0.315, 0.81, 0.93], [L - 0.5, w - 0.02, 0.285, 0.89, 1.02], [L - 1.02, w, 0.265, 0.95, 1.1], [0, w, 0.265, 0.99, 1.12], [-L + 0.6, w, 0.285, 1.01, 1.14], [-L + 0.14, w - 0.03, 0.325, 0.99, 1.14], [-L, w - 0.1, 0.445, 0.93, 1.1]]
      : [[L, 0.66, 0.36, 0.52, 0.6], [L - 0.14, 0.8, 0.24, 0.62, 0.72], [L - 0.6, w - 0.02, 0.21, 0.72, 0.84], [L - 1.25, w, 0.2, 0.8, 0.94], [0, w, 0.2, 0.84, 0.95], [-L + 1.1, w, 0.21, 0.86, 0.98], [-L + 0.35, w - 0.03, 0.24, 0.84, 0.98], [-L + 0.05, 0.78, 0.32, 0.8, 0.94], [-L, 0.72, 0.4, 0.74, 0.88]];
    const ring = ([z, hw, y0, y1, y2]) => [[hw * 0.9, y0, z], [hw, y0 + 0.14, z], [hw * 1.0, (y0 + y1) / 2 + 0.08, z], [hw * 0.985, y1, z], [hw * 0.88, y2, z], [0, y2 + 0.025, z]];
    for (let i = 0; i + 1 < B.length; i++) { const a = ring(B[i]), b = ring(B[i + 1]); for (let j = 0; j < 5; j++) both(j === 0 ? 'trim' : 'paint', a[j], b[j], b[j + 1], a[j + 1]); }
    for (const [i, s] of [[0, 1], [B.length - 1, -1]]) { const a = ring(B[i]), z = a[0][2]; for (let j = 0; j < 5; j++) { const p = a[j], q = a[j + 1], c = [0, p[1], z], d = [0, q[1], z]; s > 0 ? both(j < 2 ? 'trim' : 'paint', c, p, q, d) : both(j < 1 ? 'trim' : 'paint', p, c, d, q); } }
    // cabin: windscreen foot, roof front, roof rear, rear glass foot; side glass between painted pillars
    const C = van ? [L - 0.62, L - 1.25, -L + 0.12, -L + 0.03] : suv ? [L - 1.06, L - 1.78, -L + 0.5, -L + 0.1] : [L - 1.3, L - 2.02, -L + 1.32, -L + 0.62], yb = van ? 1.08 : suv ? 1.10 : 0.94, wb = w * 0.87, wr = van ? 0.7 : suv ? 0.65 : 0.6, yr = H - 0.05;
    const f0 = [wb, yb, C[0]], f1 = [wr, yr, C[1]], r1 = [wr, yr, C[2]], r0 = [wb, yb, C[3]], lerp = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t), mir = v => [-v[0], v[1], v[2]], out = (v, d) => [v[0] + d, v[1], v[2]];
    quad('glass', mir(f0), f0, f1, mir(f1)); quad('glass', r0, mir(r0), mir(r1), r1); both('paint', f1, r1, [0, H, C[2]], [0, H, C[1]]); both('glass', f0, r0, r1, f1);
    for (const [t0, t1] of van ? [[0, 0.05], [0.3, 0.34], [0.62, 0.67], [0.95, 1]] : [[0, 0.06], [0.47, 0.52], [0.93, 1]]) both('paint', out(lerp(f0, r0, t0), 0.012), out(lerp(f0, r0, t1), 0.012), out(lerp(f1, r1, t1), 0.012), out(lerp(f1, r1, t0), 0.012));
    both('paint', out(lerp(f0, f1, 0.9), 0.012), out(lerp(r0, r1, 0.9), 0.012), out(r1, 0.012), out(f1, 0.012));
    if (van) both('paint', out(lerp(lerp(f0, r0, 0.62), lerp(f1, r1, 0.62), 0), 0.014), out(r0, 0.014), out(r1, 0.014), out(lerp(f1, r1, 0.62), 0.014)); // panel van: closed behind the front doors
    // lamps, plates, grille
    const zf = L + 0.006, zr = -L - 0.006, yl = van ? 0.66 : suv ? 0.71 : 0.53, yt = van ? 0.86 : suv ? 0.91 : 0.7;
    both('lamp', [0.36, yl - 0.06, zf], [0.63, yl - 0.05, zf], [0.63, yl + 0.06, zf], [0.4, yl + 0.05, zf], [1, 0.97, 0.9]); both('lamp', [0.7, yt - 0.09, zr], [0.4, yt - 0.07, zr], [0.4, yt + 0.06, zr], [0.7, yt + 0.09, zr], [1.0, 0.06, 0.04]);
    quad('lamp', [-0.19, 0.4, zf], [0.19, 0.4, zf], [0.19, 0.5, zf], [-0.19, 0.5, zf], [0.55, 0.55, 0.54]); quad('lamp', [0.19, yt - 0.06, zr], [-0.19, yt - 0.06, zr], [-0.19, yt + 0.05, zr], [0.19, yt + 0.05, zr], [0.55, 0.55, 0.54]);
    const cyl = (x, z) => { const R = WR, S = 14; for (let i = 0; i < S; i++) { const a = i / S * 6.2832, b = (i + 1) / S * 6.2832, p = (t, q, X) => [X, WR + Math.sin(t) * q, z + Math.cos(t) * q], s = Math.sign(x), xi = x - s * 0.2;
      quad('trim', p(a, R, x), p(b, R, x), p(b, R, xi), p(a, R, xi)); for (const [q0, q1, k, X, c] of [[0.2, R, 'trim', x], [0, 0.2, 'lamp', x - s * 0.015, [0.34, 0.35, 0.36]]]) s > 0 ? quad(k, p(b, q0, X), p(b, q1, X), p(a, q1, X), p(a, q0, X), c) : quad(k, p(a, q0, X), p(a, q1, X), p(b, q1, X), p(b, q0, X), c); } };
    for (const x of [w + 0.012, -w - 0.012]) for (const z of [L - 0.86, -L + 0.92]) cyl(x, z);
    both('paint', [w + 0.02, 0.96, C[0] - 0.32], [w + 0.18, 0.98, C[0] - 0.36], [w + 0.18, 1.1, C[0] - 0.36], [w + 0.02, 1.08, C[0] - 0.32]);
    if (type === 'taxi') { const y = H + 0.02; for (const [z, s] of [[-0.02, 1], [-0.2, -1]]) quad('lamp', [-0.2 * s, y, z], [0.2 * s, y, z], [0.17 * s, y + 0.15, z], [-0.17 * s, y + 0.15, z], [0.95, 0.9, 0.7]); both('lamp', [0.2, y, -0.02], [0.2, y, -0.2], [0.17, y + 0.15, -0.2], [0.17, y + 0.15, -0.02], [0.95, 0.9, 0.7]); }
    const geo = (p, c) => { let g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); if (c) g.setAttribute('color', new T.Float32BufferAttribute(c, 3)); g.computeVertexNormals(); return g; };
    const smooth = g => { // average normals of corners that meet at a shallow angle: rounded panels, crisp edges
      const p = g.attributes.position, nn = g.attributes.normal, M = new Map(), old = nn.array.slice(); for (let i = 0; i < p.count; i++) { const k = [p.getX(i), p.getY(i), p.getZ(i)].map(v => Math.round(v * 500)).join(); if (!M.has(k)) M.set(k, []); M.get(k).push(i); }
      for (const l of M.values()) for (const i of l) { let x = 0, y = 0, z = 0; for (const j of l) { const d = old[i * 3] * old[j * 3] + old[i * 3 + 1] * old[j * 3 + 1] + old[i * 3 + 2] * old[j * 3 + 2]; if (d > 0.72) { x += old[j * 3]; y += old[j * 3 + 1]; z += old[j * 3 + 2]; } } const q = Math.hypot(x, y, z) || 1; nn.setXYZ(i, x / q, y / q, z / q); } return g; };
    return { paint: smooth(geo(G.paint[0])), glass: geo(G.glass[0]), trim: geo(G.trim[0]), lamp: geo(G.lamp[0], G.lamp[2]) };
  }
  const NIGHT = { value: 0 }; let CARS = null;
  function carKit() {
    if (CARS) return CARS; const S = (o) => new T.MeshStandardMaterial(Object.assign({ side: T.DoubleSide }, o));
    const M = { paint: S({ roughness: 0.32, metalness: 0.25, envMapIntensity: 0.9 }), glass: S({ color: lin(0x11161a), roughness: 0.08, metalness: 0.5, envMapIntensity: 1 }), trim: S({ color: lin(0x17181a), roughness: 0.8 }), lamp: S({ vertexColors: true, roughness: 0.3 }) };
    M.lamp.onBeforeCompile = sh => { sh.uniforms.uNight = NIGHT; sh.fragmentShader = 'uniform float uNight;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += vColor * vColor * uNight * 1.6;'); }; // lights on after dark
    return CARS = { M, taxi: carParts('taxi'), sedan: carParts('sedan'), van: carParts('van') };
  }
  // cars that stand at the kerb all day: the same bodies, each as one geometry (a draw per type), lights off. Paint shows the instance colour,
  // aR carries roughness and metalness of paint, glass, rubber and lamps, and whether the instance colour applies. Near the viewer lighter copies of the real car models stand in (tools/cars/parked.py)
  let PARKED = null;
  function parkedKit() {
    if (PARKED) return PARKED; const M = new T.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 1, envMapIntensity: 0.9, side: T.DoubleSide }), c = h => lin(h).toArray(), g = lin(0x11161a), LOOK = { paint: [[0.68, 0.68, 0.68], 0.34, 0.15], glass: [g.toArray(), 0.08, 0.1], trim: [c(0x17181a), 0.85, 0], lamp: [null, 0.3, 0] };
    M.onBeforeCompile = sh => { sh.vertexShader = 'attribute vec3 aR; varying vec3 vR;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvR = aR;').replace('#include <color_vertex>', 'vColor = color;\n#ifdef USE_INSTANCING_COLOR\nif (aR.z > 0.5) vColor *= instanceColor;\n#endif'); sh.fragmentShader = 'varying vec3 vR;\n' + sh.fragmentShader.replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vR.x;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vR.y;'); };
    PARKED = { M, near: {} }; for (const t of ['sedan', 'suv', 'van', 'taxi']) { const K = carParts(t), P = [], N = [], C = [], A = []; for (const k in LOOK) { const a = K[k].attributes, [v, ro, mt] = LOOK[k]; for (let i = 0; i < a.position.count; i++) { P.push(a.position.getX(i), a.position.getY(i), a.position.getZ(i)); N.push(a.normal.getX(i), a.normal.getY(i), a.normal.getZ(i)); C.push(...v || [a.color.getX(i), a.color.getY(i), a.color.getZ(i)]); A.push(ro, mt, k === 'paint' ? 1 : 0); } }
      const o = new T.BufferGeometry(); o.setAttribute('position', new T.Float32BufferAttribute(P, 3)); o.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); o.setAttribute('color', new T.Float32BufferAttribute(C, 3)); o.setAttribute('aR', new T.Float32BufferAttribute(A, 3)); PARKED[t] = o; }
    const J = { paint: [[0.68, 0.68, 0.68], 0.3, 0.2], glass: [c(0x0d1114), 0.05, 0.1], black: [c(0x141618), 0.7, 0], chrome: [c(0xc4c8cb), 0.2, 0.9], lampF: [c(0xaab2b7), 0.12, 0.3], lampR: [c(0x8a1216), 0.15, 0], tyre: [c(0x17181a), 0.92, 0], rim: [c(0x7c8186), 0.35, 0.6], plate: [c(0xe8e8e4), 0.5, 0] };
    const get = (f, k) => fetch('models/cars/parked.' + f).then(r => { if (!r.ok) throw new Error('parked.' + f); return r[k](); });
    Promise.all([get('json', 'json'), get('bin', 'arrayBuffer')]).then(([m, b]) => { for (const t in m.cars) { const { nv, ni, at, idx } = m.cars[t], p = new Int16Array(b, at, nv * 3), cl = new Uint8Array(b, at + nv * 9, nv), P = new Float32Array(nv * 3), C = new Float32Array(nv * 3), A = new Float32Array(nv * 3);
      for (let i = 0; i < nv; i++) { const [v, ro, mt] = J[m.classes[cl[i]]]; for (let k = 0; k < 3; k++) { P[i * 3 + k] = p[i * 3 + k] / 1000; C[i * 3 + k] = v[k]; } A[i * 3] = ro; A[i * 3 + 1] = mt; A[i * 3 + 2] = m.classes[cl[i]] === 'paint' ? 1 : 0; }
      const o = new T.BufferGeometry(); o.setAttribute('position', new T.BufferAttribute(P, 3)); o.setAttribute('normal', new T.BufferAttribute(new Int8Array(b, at + nv * 6, nv * 3), 3, true)); o.setAttribute('color', new T.BufferAttribute(C, 3)); o.setAttribute('aR', new T.BufferAttribute(A, 3)); o.setIndex(new T.BufferAttribute(new Uint16Array(b, idx, ni), 1)); PARKED.near[t] = o; } }).catch(e => console.warn('parked cars', e)); // the plain bodies stay
    return PARKED;
  }
  // lanes that run up to the circuit: { p: points, cum: distances }, travel ends a car's length short of the closed road
  // the carriageways that run along the circuit (the other half of a divided street, slow lanes): traffic that keeps moving on them
  function flow(c, r) {
    const { W, edge } = c, used = new Set(), runs = []; for (const R of W.M.roads) { if (R.lay || !(R.w >= 5) || R.c > 3 || /快速|地下道|專用道/.test(R.n || '')) continue; const D = []; for (let i = 0; i + 3 < R.p.length; i += 2) { const dx = R.p[i + 2] - R.p[i], dz = R.p[i + 3] - R.p[i + 1], L = Math.hypot(dx, dz), m = Math.max(1, Math.ceil(L / 4)); for (let q = 0; q < m; q++) D.push([R.p[i] + dx * q / m, R.p[i + 1] + dz * q / m]); } D.push([R.p[R.p.length - 2], R.p[R.p.length - 1]]);
      const f = D.map(p => { const e = edge(p[0], p[1]); return e > R.w / 2 + 0.6 && e < 34; }); if (f.some(v => !v) || !R.one) { let n = 0; for (const v of f) n += v; if (n < f.length || !R.one) continue; } runs.push({ R, D }); used.add(R); }
    const chains = []; const left = new Set(runs), dir = (D, e) => { const a = e ? D[D.length - 2] : D[0], b = e ? D[D.length - 1] : D[1], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; }, fits = (A, B) => { const p = A.D[A.D.length - 1], q = B.D[0], u = dir(A.D, 1), v = dir(B.D, 0); return Math.hypot(p[0] - q[0], p[1] - q[1]) < 2 && u[0] * v[0] + u[1] * v[1] > 0.9 && Math.abs(A.R.w - B.R.w) < 4; };
    for (const s of runs) { if (!left.has(s)) continue; left.delete(s); const ch = [s]; for (let g = 0; g < 40; g++) { const a = [...left].find(q => fits(ch[ch.length - 1], q)); if (a) { ch.push(a); left.delete(a); } const b = [...left].find(q => fits(q, ch[0])); if (b) { ch.unshift(b); left.delete(b); } if (!a && !b) break; } chains.push(ch); }
    const lanes = []; for (const ch of chains) { const C = [], w = []; for (const { R, D } of ch) D.forEach((p, i) => { if (i || !C.length) { C.push(p); w.push(R.w); } }); if (C.length * 4 < 60) { for (const q of ch) used.delete(q.R); continue; } const wm = Math.min(...w), per = Math.max(1, Math.min(3, Math.round(wm / 3.4)));
      for (let k = 0; k < per; k++) { const o = (k - (per - 1) / 2) * Math.min(3.3, wm / per), p = C.map((a, i) => { const b = C[Math.min(i + 1, C.length - 1)], z = C[Math.max(i - 1, 0)], tx = b[0] - z[0], tz = b[1] - z[1], m = Math.hypot(tx, tz) || 1; return [a[0] - tz / m * o, a[1] + tx / m * o]; }), cum = [0]; for (let i = 1; i < p.length; i++) cum.push(cum[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
        const L = cum[cum.length - 1], l = { p, cum, L, cars: [] }; for (let s = L - 4 - r() * 30; s > 4; s -= 11 + r() * r() * 48) { const g = r(), type = g < 0.26 ? 'taxi' : g < 0.86 ? 'sedan' : 'van'; l.cars.push({ type, s, v: 8, v0: 9 + r() * 3.5, col: type === 'taxi' ? 0xf2b705 : type === 'van' ? 0xe9eaec : [0xe8e9ea, 0xb4b8bc, 0x2a2c30, 0x5a5f66, 0x7a1f22, 0x24395e, 0xd9d6cf][Math.floor(r() * 7)] }); } if (l.cars.length) lanes.push(l); } }
    return { lanes, used };
  }
  function placeCars(c) {
    const { W, edge, onDeck, near } = c, r = rng(W.n + 77), lanes = [], cars = [], ends = [], flowing = flow(c, r);
    for (const R of W.M.roads) { if (R.lay || !(R.w >= 5) || R.c > 5 || flowing.used.has(R)) continue; const D = []; // densify
      for (let i = 0; i + 3 < R.p.length; i += 2) { const dx = R.p[i + 2] - R.p[i], dz = R.p[i + 3] - R.p[i + 1], L = Math.hypot(dx, dz), m = Math.max(1, Math.ceil(L / 3)); for (let q = 0; q < m; q++) D.push([R.p[i] + dx * q / m, R.p[i + 1] + dz * q / m]); } D.push([R.p[R.p.length - 2], R.p[R.p.length - 1]]);
      const e = D.map(p => edge(p[0], p[1]));
      for (const dir of R.one ? [1] : [1, -1]) { const P = dir > 0 ? D : D.slice().reverse(), E = dir > 0 ? e : e.slice().reverse(); let run = [];
        for (let i = 0; i <= P.length; i++) { if (i < P.length && E[i] > 7) { run.push(P[i]); continue; }
          if (run.length > 6 && i < P.length && E[i] > -40) { const q = run.slice(-60), last = q[q.length - 1]; if (!ends.some(o => Math.hypot(o[0] - last[0], o[1] - last[1]) < 5 && o[2] === dir)) { ends.push([last[0], last[1], dir]); lanes.push({ q, w: R.w, one: R.one, ln: R.ln || 1, c: R.c }); } } run = []; } } }
    const FG = new Set(), fk = (x, z) => Math.floor(x / 2) + ',' + Math.floor(z / 2); for (const l of flowing.lanes) for (let i = 0; i + 1 < l.p.length; i++) for (const f of [0, 0.5]) { const x = l.p[i][0] * (1 - f) + l.p[i + 1][0] * f, z = l.p[i][1] * (1 - f) + l.p[i + 1][1] * f; for (const a of [-1, 0, 1]) for (const b of [-1, 0, 1]) FG.add(fk(x + a * 2, z + b * 2)); }
    for (const l of lanes) { const per = Math.max(1, l.one ? Math.min(3, Math.round(l.w / 3.4)) : Math.min(2, Math.floor(l.w / 2 / 3)));
      for (let k = 0; k < per; k++) { const off = l.one ? (k - (per - 1) / 2) * 3.2 : (k + 0.5) * Math.min(3.2, l.w / 2 / per), p = l.q.map((a, i) => { const b = l.q[Math.min(i + 1, l.q.length - 1)], z = l.q[Math.max(i - 1, 0)], tx = b[0] - z[0], tz = b[1] - z[1], m = Math.hypot(tx, tz) || 1; return [a[0] - tz / m * off, a[1] + tx / m * off]; }), cut = p.findIndex(q => FG.has(fk(q[0], q[1]))), cum = [0]; if (cut >= 0) p.length = Math.max(0, cut); /* it waits before the carriageway beside the circuit, where cars drive */ if (p.length < 5) continue; for (let i = 1; i < p.length; i++) cum.push(cum[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
        const L = cum[cum.length - 1], lane = { p, cum, L, cars: [], end: p[p.length - 1], on: false }, cap = Math.min(Math.floor(L / 6.6), l.c <= 3 ? 6 : 3); let stop = L - 2.6, s = stop - r() * 3; const cnt = Math.min(cap, Math.floor(r() * (cap + 1.4)));
        for (let i = 0; i < cnt; i++) { const g = r(), type = g < 0.3 ? 'taxi' : g < 0.85 ? 'sedan' : 'van'; if (i >= cnt / 2) s = Math.max(3, s - 12 - r() * 30); const o = { type, lane, stop, s0: Math.min(stop, s), s: Math.min(stop, s), v: 0, col: type === 'taxi' ? 0xf2b705 : type === 'van' ? 0xe9eaec : [0xe8e9ea, 0xb4b8bc, 0x2a2c30, 0x5a5f66, 0x7a1f22, 0x24395e, 0xd9d6cf][Math.floor(r() * 7)] }; if (o.stop < 4) break; lane.cars.push(o); cars.push(o); stop -= 5.6 + r() * 1.4; s = Math.min(s - 6.4, stop); }
        if (lane.cars.length) l.out = lane; if (lane.cars.length) (placeCars.lanes = placeCars.lanes || []).push(lane); } }
    const all = placeCars.lanes || []; placeCars.lanes = null; const parked = []; if (window.TGPPark && c.inBld) { const G = new Set(), k = (x, z) => Math.floor(x / 2.5) + ',' + Math.floor(z / 2.5); for (const l of all.concat(flowing.lanes)) for (let i = 0; i + 1 < l.p.length; i++) for (const f of [0, 0.5]) { const x = l.p[i][0] * (1 - f) + l.p[i + 1][0] * f, z = l.p[i][1] * (1 - f) + l.p[i + 1][1] * f; for (const a of [-1, 0, 1]) for (const b of [-1, 0, 1]) G.add(k(x + a * 1.9, z + b * 1.9)); }
      for (const o of TGPPark.beside(c, 90)) if (![-2, 0, 2].some(f => G.has(k(o.x + o.tx * f, o.z + o.tz * f)))) parked.push(Object.assign(o, { col: o.type === 'taxi' ? 0xf2b705 : o.type === 'van' ? 0xe9eaec : [0xe8e9ea, 0xb4b8bc, 0x2a2c30, 0x5a5f66, 0x7a1f22, 0x24395e, 0xd9d6cf][Math.floor(o.c * 7)] })); }
    return { lanes: all, cars, flow: flowing.lanes, parked };
  }

  function build(c) { // c: { W, grp, spots, free, behind, onDeck, edge, H, coarse }
    dispose(); const B = A = { c, W: c.W, grp: c.grp, people: [], cars: [], lanes: [], pm: [], cm: null, t: 0, tick: 0 };
    const own = im => { im.count = 0; im.frustumCulled = false; im.castShadow = im.receiveShadow = true; im.userData.life = true; c.grp.add(im); return im; };
    const cap = c.coarse ? 40 : 160; { const { cars, lanes, flow: fl, parked } = c.noCars ? { cars: [], lanes: [], flow: [], parked: [] } : placeCars(c), K = carKit(); B.cars = cars; B.lanes = lanes; B.flow = fl; B.parked = parked; B.cm = {};
      for (const t of ['taxi', 'sedan', 'van']) B.cm[t] = ['paint', 'glass', 'trim', 'lamp'].map(k => { const im = own(new T.InstancedMesh(K[t][k], K.M[k], cap)); im.userData.keep = true; if (k === 'paint') im.instanceColor = new T.InstancedBufferAttribute(new Float32Array(cap * 3), 3); im.castShadow = k === 'paint' || k === 'glass'; return im; }); }
    { // soft contact shade under feet and cars, sun or not
      const cv = document.createElement('canvas'); cv.width = cv.height = 64; const g2 = cv.getContext('2d'), gr = g2.createRadialGradient(32, 32, 4, 32, 32, 32); gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(0.55, 'rgba(0,0,0,0.55)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g2.fillStyle = gr; g2.fillRect(0, 0, 64, 64);
      const g = new T.PlaneGeometry(1, 1); g.rotateX(-Math.PI / 2); B.blob = own(new T.InstancedMesh(g, new T.MeshBasicMaterial({ map: new T.CanvasTexture(cv), transparent: true, opacity: 0.5, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -12 }), c.coarse ? 140 : 420)); B.blob.castShadow = false; B.blob.receiveShadow = false; B.blob.renderOrder = 1; }
    load().then(() => { if (A !== B || c.W.group !== c.grp) return; B.people = placePeople(c); const pc = c.coarse ? 10 : 30;
      B.pm = DATA.people.map(D => { const g = new T.BufferGeometry(); for (const k in D.g.attributes) g.setAttribute(k, D.g.attributes[k]); g.setIndex(D.g.index); const pose = new T.InstancedBufferAttribute(new Float32Array(pc), 1); pose.setUsage(T.DynamicDrawUsage); g.setAttribute('aPose', pose);
        const [m, d] = personMaterial(D, DATA.j.frames, DATA.j.walk), im = own(new T.InstancedMesh(g, m, pc)); im.customDepthMaterial = d; im.instanceMatrix.setUsage(T.DynamicDrawUsage); im.userData.keep = true; return { im, pose, cap: pc, cyc: D.p.cycle, sp: D.p.speed }; }); }).catch(e => console.warn('people', e));
  }
  function dispose() { if (!A) return; for (const o of A.pm) { o.im.material.dispose(); o.im.customDepthMaterial.dispose(); o.im.dispose(); } if (A.cm) for (const k in A.cm) A.cm[k].forEach(im => im.dispose()); A = null; }
  const m4 = new T.Matrix4(), q4 = new T.Quaternion(), up = new T.Vector3(0, 1, 0), ps = new T.Vector3(), sc = new T.Vector3(), col = new T.Color();
  function update(dt, cam) {
    const B = A; if (!B || B.W.group !== B.grp) return; const { W, H, coarse } = B.c, G = B.c.G || H, n = W.n; let nb = 0; const blob = (w, l) => { if (nb >= B.blob.instanceMatrix.count) return; sc.set(w, 1, l); ps.y += 0.05; m4.compose(ps, q4, sc); B.blob.setMatrixAt(nb++, m4); }; const cx = cam.position.x, cz = cam.position.z, R = coarse ? 85 : 130, R2 = R * R; B.t += dt;
    if (B.pm.length) { const cnt = B.pm.map(() => 0), near = [];
      for (const L of [B.people, B.extra || []]) for (const p of L) { if (p.L) { const W = p.W, n = W.n; p.s += p.dir * p.v * dt; if (p.s < 0) { p.s = 0; p.dir = 1; } else if (p.s > p.L) { p.s = p.L; p.dir = -1; } const f = p.a + p.s / W.ds, k = Math.floor(f), t = f - k, i = k % n, j = (k + 1) % n, l = q => p.sd * (p.H[q] + (p.ok[q] || p.ok[i]) + p.off), a = l(i), b = l(j);
          const x0 = W.x[i] + W.lx[i] * a, z0 = W.z[i] + W.lz[i] * a, x1 = W.x[j] + W.lx[j] * b, z1 = W.z[j] + W.lz[j] * b; p.x = x0 + (x1 - x0) * t; p.z = z0 + (z1 - z0) * t; const y = Math.atan2(-W.lz[i] * p.dir, W.lx[i] * p.dir); let d = y - (p.yaw === undefined ? y : p.yaw); d = Math.atan2(Math.sin(d), Math.cos(d)); p.yaw = p.yaw === undefined ? y : p.yaw + d * Math.min(1, dt * 4); } // turns round on the spot
        const d = (p.x - cx) ** 2 + (p.z - cz) ** 2; if (d < R2) near.push([d, p]); }
      near.sort((a, b) => a[0] - b[0]);
      for (const [, p] of near) { const M = B.pm[p.kind], i = cnt[p.kind]; if (i >= M.cap) continue; cnt[p.kind]++; if (!(p.gt > B.t)) { p.g = (B.c.Gr ? B.c.Gr(p.x, p.z, 0.25) : G(p.x, p.z)) - H(p.x, p.z); p.gt = p.L ? B.t + 0.4 + p.ph * 0.2 : Infinity; } ps.set(p.x, H(p.x, p.z) + p.g, p.z); q4.setFromAxisAngle(up, p.yaw); /* p.g: the sidewalk under the feet above the terrain, looked up when the person comes near and now and then while walking */ sc.setScalar(p.h); m4.compose(ps, q4, sc); M.im.setMatrixAt(i, m4); blob(0.95, 0.95); M.pose.setX(i, p.L ? -(1 + (B.t * p.v / (M.sp * p.h * M.cyc) + p.ph) % 1) : p.pose); }
      B.pm.forEach((M, k) => { M.im.count = cnt[k]; M.im.instanceMatrix.needsUpdate = true; M.pose.needsUpdate = true; });
    }
    const cc = { taxi: 0, sedan: 0, van: 0 }, CR2 = (R * 1.5) ** 2, draw = (l, o) => { let i = 0; while (i + 2 < l.cum.length && l.cum[i + 1] < o.s) i++; const t = (o.s - l.cum[i]) / (l.cum[i + 1] - l.cum[i] || 1), a = l.p[i], b = l.p[i + 1], x = a[0] + (b[0] - a[0]) * t, z = a[1] + (b[1] - a[1]) * t; if ((x - cx) ** 2 + (z - cz) ** 2 > CR2) return;
      const a2 = l.p[Math.max(0, i - 1)], b2 = l.p[Math.min(l.p.length - 1, i + 2)]; put(o, x, z, Math.atan2(b2[0] - a2[0], b2[1] - a2[1])); }, put = (o, x, z, a) => { const im = B.cm[o.type], j = cc[o.type]; if (j >= im[0].instanceMatrix.count) return; cc[o.type]++; ps.set(x, H(x, z) + 0.03, z); q4.setFromAxisAngle(up, a); sc.setScalar(1); m4.compose(ps, q4, sc);
      im.forEach(q => q.setMatrixAt(j, m4)); im[0].setColorAt(j, col.set(o.col).convertSRGBToLinear()); blob(2.5, 5.6); };
    const where = (l, s) => { let i = 0; while (i + 2 < l.cum.length && l.cum[i + 1] < s) i++; return l.p[i]; };
    if (B.flow && B.flow.length) { const E = cam.matrixWorld.elements, fx = -E[8], fz = -E[10], hidden = p => { const x = p[0] - cx, z = p[1] - cz, d = Math.hypot(x, z); return d > R * 1.5 || d > 12 && (x * fx + z * fz) / d < -0.1; };
      for (const l of B.flow) { l.cars.forEach((o, q) => { const f = q ? l.cars[q - 1].s - o.s - 6.2 : l.L - 2.6 - o.s, v = Math.min(o.v0, Math.sqrt(Math.max(0, 4 * f))); o.v += Math.max(-7 * dt, Math.min(2 * dt, v - o.v)); o.s = Math.min(o.s + o.v * dt, l.L - 2.6); });
        const a = l.cars[0], z = l.cars[l.cars.length - 1]; if (a.s > l.L - 40 && z.s > 14 + a.v0 * 1.5 && hidden(l.p[l.p.length - 1]) && hidden(l.p[0]) && hidden(where(l, a.s))) { l.cars.shift(); a.s = 2.6; a.v = 8; l.cars.push(a); } // round again, both ends out of sight
        for (const o of l.cars) draw(l, o); } }
    for (const l of B.lanes) { const d = (l.end[0] - cx) ** 2 + (l.end[1] - cz) ** 2; if (d > 62500) { if (l.on) { l.on = false; for (const o of l.cars) { o.s = o.s0; o.v = 0; } } continue; } l.on = true;
      for (const o of l.cars) { const left = o.stop - o.s, v = Math.min(9, Math.sqrt(Math.max(0, 3.2 * left))); o.v += Math.max(-6 * dt, Math.min(1.8 * dt, v - o.v)); o.s = Math.min(o.stop, o.s + o.v * dt);
        draw(l, o); } }
    if (B.parked.length) { if (!B.pk || Math.hypot(cx - B.pk.x, cz - B.pk.z) > 8) B.pk = { x: cx, z: cz, L: B.parked.map(o => [(o.x - cx) ** 2 + (o.z - cz) ** 2, o]).filter(q => q[0] < CR2).sort((p, q) => p[0] - q[0]).map(q => q[1]) }; for (const o of B.pk.L) put(o, o.x, o.z, Math.atan2(o.tx, o.tz)); } // last: the moving ones have the first claim on the instances
    B.blob.count = nb; B.blob.instanceMatrix.needsUpdate = true;
    for (const k in cc) B.cm[k].forEach((im, i) => { im.count = cc[k]; im.instanceMatrix.needsUpdate = true; if (!i) im.instanceColor.needsUpdate = true; });
  }
  window.TGPLife = { NIGHT, load, build, update, place: c => placePeople(c).map(p => { p.far = true; return p; }), extra(l) { if (A) A.extra = l; }, carParts, carKit, parkedKit, get state() { return A; }, get data() { return DATA; }, personMaterial };
})();

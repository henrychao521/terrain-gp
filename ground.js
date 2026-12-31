/* What lies on the streets of Taipei: covers and drain grates, cuts and cracks in the asphalt, the paving of the pavements
   with its kerb stones, tree pits, and the street lamps.
   real:   the covers on the carriageways and the lamps (position, height, number of lights) come from the city's surveys,
           the paving of a street from street photos where one shows it (tools/prep_ground.py, data/ground.json)
   guess:  the paving of the other streets (drawn from the shares of the photos of the same district; of 信義, 松山, 中山, 大同, 南港, 內湖
           and 文山 no photo has been read, they take the shares of 大安, 中正 or 萬華), every cut, patch and
           crack, the drain grates (one about every 8 m), which way a lamp's arm points and what a lamp looks like off the photographed streets
   One dynamic mesh holds the covers, grates and pits around the camera and one instanced mesh each lamp type: a handful of draw calls. */
(function () {
  'use strict';
  const T = THREE, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), lin = h => new T.Color(h).convertSRGBToLinear();
  const hash = (a, b = 0) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };
  let D = null, C = null; // D: the data; C: the world being shown

  /* ================= data ================= */
  function load() {
    if (D) return Promise.resolve(D);
    return Promise.all([fetch('data/ground.json').then(r => r.ok ? r.json() : null), fetch('data/ground.bin').then(r => r.ok ? r.arrayBuffer() : null)]).then(([j, b]) => {
      if (!j || !b) return null; let o = 0; const [cs, nx, ny] = j.grid, y0 = j.grid[3] || j.y0 || 0, u8 = k => { const a = new Uint8Array(b, o, k); o += k; return a; };
      // things in squares of cs metres (tools/prep_ground.py): those of square c = i * ny + j are at[c] .. at[c + 1] - 1, x and y decimetres from its corner. The first row begins at Y = y0. Nothing is unpacked but the counts
      const sets = (n, ...names) => { const M = u8(nx * ny + 7 >> 3), at = new Uint32Array(nx * ny + 1); let full = 0; for (let c = 0; c < nx * ny; c++) full += M[c >> 3] >> (c & 7) & 1; const N = u8(full), q = { n, at, cs, nx, ny, y0 }; for (let c = 0, k = 0; c < nx * ny; c++) at[c + 1] = at[c] + (M[c >> 3] >> (c & 7) & 1 ? N[k++] : 0); if (at[nx * ny] !== n) throw new Error('ground.bin does not go with ground.json'); for (const v of names) q[v] = u8(n); return q; };
      return D = { j, cov: sets(j.covers, 'x', 'y', 'k', 'w', 'l'), lamp: sets(j.lamps, 'x', 'y', 'h', 'n') };
    }).catch(e => { console.warn('ground', e); return null; });
  }
  const pick = (X, Y) => { const d = D.j.districts, [bx, by] = d.beyond; return X < bx && Y < by && (Y >= 0 || !d.y0) ? X < 2020 ? 'wanhua' : X > 3920 || X > 3640 && Y < 2600 ? 'daan' : 'zhongzheng' : d.of[d.at[Math.floor((Y - (d.y0 || 0)) / d.cell) * d.nx + Math.floor(X / d.cell)]] || 'zhongzheng'; }; // rough borders on the first map, squares of 100 m of the real ones beyond it
  // the paving of a street at a place (x, z in the game's metres): the nearest photo of that street, else a draw from its district
  const kinds = new Map();
  function kind(name, x, z, M) {
    if (!D) return 0; const X = x + M.sx / 2, Y = M.z0 - z, key = name + Math.floor(X / 60) + ',' + Math.floor(Y / 60); let v = kinds.get(key); if (v !== undefined) return v;
    const L = D.j.paving[name]; if (L) { let b = 1e18; for (const [a, c, k] of L) { const d = (a - X) ** 2 + (c - Y) ** 2; if (d < b) { b = d; v = k; } } }
    else { const s = D.j.shares[pick(X, Y)]; let h = 0; const id = name || 'n' + Math.floor(X / 250) + ',' + Math.floor(Y / 250); for (let i = 0; i < id.length; i++) h = h * 31 + id.charCodeAt(i) | 0; let u = hash(h % 9973, 3.7) * s.reduce((a, c) => a + c, 0); v = 0; while (v < s.length - 1 && (u -= s[v]) >= 0) v++; }
    kinds.set(key, v); return v;
  }
  const tactile = name => !!D && D.j.tactile.includes(name), green = name => name === '信義路二段'; // both seen in the photos of these streets only: tactile paving at the crossings, a green cycle strip behind the kerb

  /* ================= what lies on the ground follows the ground =================
     The ground is drawn in cells of 10 m, each split along the diagonal (i + 1, j) - (i, j + 1). A flat triangle that spans more than one of those halves is above the ground in one
     place and under it in another. Two ways to lay a thing on it: fit() bends a mesh where it is off by more than a little, drape() cuts whole areas along the lines of the grid. */
  // Q: { p: positions, i: triangles, and any of c (3), u (2), g (4): values per vertex }, y being the ground plus what the thing lies above it. A triangle edge that the ground rises above by more than up, or
  // drops below by more than down (metres), gets a vertex on the line of the grid where that is worst, and so on until it fits. Only the edge itself decides, so the triangles on both its sides get the same one: no gaps
  function fit(Q, W, H, up, down) { const it = fitting(Q, W, H, up, down); while (!it.next().done); return Q; }
  function* fitting(Q, W, H, up = 0.01, down = 0.02) { // the same in steps of 2500 triangles
    const p = Q.p, X0 = W.sx / 2, Z0 = W.z0, kx = (W.nx - 1) / W.sx, kz = (W.nz - 1) / W.sz, more = [['c', 3], ['u', 2], ['g', 4]].filter(([k]) => Q[k] && Q[k].length), mid = new Map(), old = Q.i, I = []; let bw = 0, bt = 0;
    const lift = []; const above = v => lift[v] === undefined ? lift[v] = p[v * 3 + 1] - H(p[v * 3], p[v * 3 + 2]) : lift[v];
    const at = (ax, ay, az, dx, dy, dz, t) => { const e = H(ax + dx * t, az + dz * t) - ay - dy * t, w = e > 0 ? e / up : -e / down; if (w > bw + 1e-6) { bw = w; bt = t; } };
    const cross = (a, b, f) => { const d = b - a; if (Math.abs(d) < 1e-9) return; for (let n = Math.floor(Math.min(a, b)) + 1; n < Math.max(a, b); n++) { const t = (n - a) / d; if (t > 1e-3 && t < 1 - 1e-3) f(t); } };
    const add = (a, b, t) => { const v = p.length / 3, x = p[a * 3] + (p[b * 3] - p[a * 3]) * t, z = p[a * 3 + 2] + (p[b * 3 + 2] - p[a * 3 + 2]) * t, l = above(a) + (above(b) - above(a)) * t; p.push(x, H(x, z) + l, z); lift[v] = l; for (const [k, n] of more) { const A = Q[k]; for (let q = 0; q < n; q++) A.push(A[a * n + q] + (A[b * n + q] - A[a * n + q]) * t); } return v; };
    const split = (a, b) => { if (a > b) { const c = a; a = b; b = c; } const ax = p[a * 3], az = p[a * 3 + 2], dx = p[b * 3] - ax, dz = p[b * 3 + 2] - az, u0 = (ax + X0) * kx, v0 = (az + Z0) * kz, u1 = u0 + dx * kx, v1 = v0 + dz * kz, fu = Math.floor(u0), fv = Math.floor(v0);
      if (fu === Math.floor(u1) && fv === Math.floor(v1) && (u0 + v0 - fu - fv > 1) === (u1 + v1 - fu - fv > 1)) return -1; const la = above(a), ay = p[a * 3 + 1] - la, dy = p[b * 3 + 1] - above(b) - ay; bw = 1; bt = -1; const f = t => at(ax, ay, az, dx, dy, dz, t); cross(u0, u1, f); cross(v0, v1, f); cross(u0 + v0, u1 + v1, f); if (bt < 0) return -1;
      const k = a * 4194304 + b; let v = mid.get(k); if (v === undefined) mid.set(k, v = add(a, b, bt)); return v; };
    const tri = (a, b, c, n) => { const d = n < 9 ? split(a, b) : -1, e = n < 9 ? split(b, c) : -1, f = n < 9 ? split(c, a) : -1, m = (d >= 0) + (e >= 0) + (f >= 0); n++;
      if (m === 3) { tri(a, d, f, n); tri(d, b, e, n); tri(f, e, c, n); tri(d, e, f, n); } else if (m === 2) { if (d < 0) { tri(f, e, c, n); tri(a, b, e, n); tri(a, e, f, n); } else if (e < 0) { tri(a, d, f, n); tri(d, b, c, n); tri(d, c, f, n); } else { tri(d, b, e, n); tri(a, d, e, n); tri(a, e, c, n); } }
      else if (m) { if (d >= 0) { tri(a, d, c, n); tri(d, b, c, n); } else if (e >= 0) { tri(a, b, e, n); tri(a, e, c, n); } else { tri(a, b, f, n); tri(f, b, c, n); } }
      else { // the edges fit: a corner of the grid inside may still stand out
        const ax = p[a * 3], az = p[a * 3 + 2], bx = p[b * 3], bz = p[b * 3 + 2], cx = p[c * 3], cz = p[c * 3 + 2], D = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz); if (n < 9 && Math.abs(D) > 1e-6) for (let i = Math.floor((Math.min(ax, bx, cx) + X0) * kx) + 1, i1 = (Math.max(ax, bx, cx) + X0) * kx; i < i1; i++) for (let j = Math.floor((Math.min(az, bz, cz) + Z0) * kz) + 1, j1 = (Math.max(az, bz, cz) + Z0) * kz; j < j1; j++) {
          const x = i / kx - X0, z = j / kz - Z0, s = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / D, t = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / D; if (s < 0.01 || t < 0.01 || s + t > 0.99) continue; const h = v => p[v * 3 + 1] - above(v), q = H(x, z) - s * h(a) - t * h(b) - (1 - s - t) * h(c); if (q < up && q > -down) continue;
          const v = add(add(a, b, t / (s + t)), c, 1 - s - t); tri(a, b, v, n); tri(b, c, v, n); tri(c, a, v, n); return; }
        I.push(a, b, c); } };
    for (let t = 0; t < old.length; t += 3) { tri(old[t], old[t + 1], old[t + 2], 0); if (t % 7500 === 7497) yield; } Q.i = I; return Q;
  }
  // the part of a polygon (points [u, v, ...] in cells of the grid) on one side of a line: k 0 u = n, 1 v = n, 2 u + v = n; s: which side stays
  const side = (P, k, n, s) => { const o = []; for (let i = 0, m = P.length; i < m; i++) { const a = P[i], b = P[(i + 1) % m], da = ((k < 2 ? a[k] : a[0] + a[1]) - n) * s, db = ((k < 2 ? b[k] : b[0] + b[1]) - n) * s; if (da >= 0) o.push(a); if (da > 0 && db < 0 || da < 0 && db > 0) { const t = da / (da - db), c = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; if (k < 2) c[k] = n; o.push(c); } } return o; };
  // areas [{ p: [x, z, ...], c: colour }] as meshes on the ground, lift metres above it, in pieces of 128 cells as the ground itself. Where areas overlap the later one is on top (they do not write depth: see the material)
  // In steps of some 600 cells (a generator: the result comes with the last one)
  function* drape(areas, W, H, lift, uvs) { let work = 0;
    const X0 = W.sx / 2, Z0 = W.z0, kx = (W.nx - 1) / W.sx, kz = (W.nz - 1) / W.sz, GQ = 128, out = new Map(), h = (i, j) => W.H[clamp(j, 0, W.nz - 1) * W.nx + clamp(i, 0, W.nx - 1)];
    const nor = (i, j) => { const a = (h(i - 1, j) - h(i + 1, j)) * kx / 2, b = (h(i, j - 1) - h(i, j + 1)) * kz / 2, l = Math.hypot(a, 1, b); return [a / l, 1 / l, b / l]; };
    for (const A of areas) { let P = []; for (let i = 0; i < A.p.length; i += 2) P.push([(A.p[i] + X0) * kx, (A.p[i + 1] + Z0) * kz]); for (const [k, n] of [[0, W.nx - 1], [1, W.nz - 1]]) P = side(side(P, k, 0, 1), k, n, -1); if (P.length < 3) continue; const seen = new Map();
      const vert = (G, u, v) => { const k = G.id + ':' + Math.round(u * 1e4) + ',' + Math.round(v * 1e4); let q = seen.get(k); if (q !== undefined) return q; seen.set(k, q = G.p.length / 3); const x = u / kx - X0, z = v / kz - Z0, i = Math.min(Math.floor(u), W.nx - 2), j = Math.min(Math.floor(v), W.nz - 2), a = u - i, b = v - j; G.p.push(x, H(x, z) + lift, z); G.c.push(A.c.r, A.c.g, A.c.b); G.u.push(x / uvs, z / uvs);
        const M = a + b <= 1 ? [[nor(i, j), 1 - a - b], [nor(i + 1, j), a], [nor(i, j + 1), b]] : [[nor(i + 1, j + 1), a + b - 1], [nor(i, j + 1), 1 - a], [nor(i + 1, j), 1 - b]]; let nx = 0, ny = 0, nz = 0; for (const [m, w] of M) { nx += m[0] * w; ny += m[1] * w; nz += m[2] * w; } const l = Math.hypot(nx, ny, nz) || 1; G.n.push(nx / l, ny / l, nz / l); return q; };
      const put = (D, i, j) => { const E = []; for (const a of D) { const b = E[E.length - 1]; if (!b || Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) > 1e-4) E.push(a); } while (E.length > 2 && Math.abs(E[0][0] - E[E.length - 1][0]) + Math.abs(E[0][1] - E[E.length - 1][1]) < 1e-4) E.pop(); const m = E.length; if (m < 3) return; let s = 0, l = 0, r = 0; for (let q = 0; q < m; q++) { const a = E[q], b = E[(q + 1) % m], c = E[(q + 2) % m], x = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]); s += a[0] * b[1] - b[0] * a[1]; if (x > 1e-9) l++; else if (x < -1e-9) r++; } if (Math.abs(s) < 1e-5) return;
        const gk = Math.floor(i / GQ) + ',' + Math.floor(j / GQ); let G = out.get(gk); if (!G) out.set(gk, G = { id: out.size, p: [], n: [], c: [], u: [], i: [] }); const V = E.map(a => vert(G, a[0], a[1])), T3 = l && r ? T.ShapeUtils.triangulateShape(E.map(a => new T.Vector2(a[0], a[1])), []) : null; // a bay of the outline makes the piece hollow
        const face = (a, b, c) => { const x = (E[b][0] - E[a][0]) * (E[c][1] - E[a][1]) - (E[b][1] - E[a][1]) * (E[c][0] - E[a][0]); if (Math.abs(x) > 1e-9) x > 0 ? G.i.push(V[a], V[c], V[b]) : G.i.push(V[a], V[b], V[c]); }; if (T3) for (const t of T3) face(...t); else for (let q = 2; q < m; q++) face(0, q - 1, q); };
      let v0 = 1e9, v1 = -1e9; for (const a of P) { v0 = Math.min(v0, a[1]); v1 = Math.max(v1, a[1]); } for (let j = Math.floor(v0), rest = P; j < v1; j++) { const S = side(rest, 1, j + 1, -1); rest = side(rest, 1, j + 1, 1); if (S.length < 3) continue; let u0 = 1e9, u1 = -1e9; for (const a of S) { u0 = Math.min(u0, a[0]); u1 = Math.max(u1, a[0]); }
        for (let i = Math.floor(u0), R = S; i < u1; i++) { const Q = side(R, 0, i + 1, -1); R = side(R, 0, i + 1, 1); if (++work % 600 === 0) yield; if (Q.length > 2) for (const s of [-1, 1]) { const D = side(Q, 2, i + j + 1, s); if (D.length > 2) put(D, i, j); } } } }
    const made = []; for (const G of out.values()) { if (!G.i.length) continue; const g = new T.BufferGeometry(); for (const [k, a, n] of [['position', G.p, 3], ['normal', G.n, 3], ['color', G.c, 3], ['uv', G.u, 2]]) g.setAttribute(k, new T.Float32BufferAttribute(a, n)); g.setIndex(G.i); made.push(g); yield; } return made;
  }

  /* ================= road surface (shader pieces for roadPatches in game.js) ================= */
  // aG per vertex: 100 - metres to the right and to the left kerb with a concrete gutter (0: none), the lane coordinate (whole numbers on the
  // lane lines) and how much the lanes show (0 in junctions). A geometry without it reads (0, 0, 0, 1): w only counts where z is above 0.
  const road = lite => ({
    vert: 'attribute vec4 aG; varying vec4 vGr;', set: 'vGr = aG;', head: `varying vec4 vGr;
      vec2 gCut(vec2 p, vec2 c, vec2 h, float px){ vec2 d = abs(p - c) - h; float m = max(d.x, d.y); return vec2(1.0 - smoothstep(-px, px, m), (1.0 - smoothstep(0.02, 0.02 + px, abs(m))) * min(1.0, 0.045 / px)); }
      float gLine(float d, float r, float px){ return (1.0 - smoothstep(r - 0.5 * px, r + 0.5 * px + 0.004, abs(d))) * min(1.0, 2.0 * r / px); }`,
    body: `
        float gt = vUv.x * 6.0, gs = vUv.y * 6.0, gp = max(max(fwidth(gt), fwidth(gs)), 1e-4), gOn = vGr.z > 0.0 ? vGr.w : 0.0;
        { float u = fract(vGr.z) - 0.5, tr = exp(-pow((abs(u) - 0.24) / 0.09, 2.0)), oil = exp(-pow(u / 0.075, 2.0)); // wheel tracks, and what drips between them
          w *= 1.0 + gOn * (0.052 - 0.11 * tr * (0.5 + rpN(vec2(gt * 0.2, gs * 0.045))) - 0.15 * oil * (0.35 + rpN(vec2(gt * 1.4, gs * 0.17)))); }
        { float id = floor(gs / 36.0), h = rpH(vec2(id, 1.7)); // a trench along the street, one across it, and small squares: refilled with asphalt of another age
          if (h < 0.42) { vec2 c = gCut(vec2(gt, gs), vec2((rpH(vec2(id, 5.1)) - 0.5) * 11.0, (id + 0.5) * 36.0 + (h - 0.2) * 12.0), vec2(0.35 + 0.3 * rpH(vec2(id, 9.2)), 6.0 + 9.0 * rpH(vec2(id, 3.3))), gp); w *= (1.0 - c.x * mix(0.15, -0.05, rpH(vec2(id, 7.7)))) * (1.0 - 0.3 * c.y); }
          id = floor(gs / 23.0); h = rpH(vec2(id, 21.3));
          if (h < 0.45) { vec2 c = gCut(vec2(gt, gs), vec2((rpH(vec2(id, 15.1)) - 0.5) * 9.0, (id + 0.5) * 23.0 + (h - 0.22) * 30.0), vec2(1.6 + 4.0 * rpH(vec2(id, 19.2)), 0.35 + 0.35 * rpH(vec2(id, 13.3))), gp); w *= (1.0 - c.x * mix(0.15, -0.05, rpH(vec2(id, 17.7)))) * (1.0 - 0.3 * c.y); }
          ${lite ? '' : `vec2 q2 = floor(vec2(gt / 3.6, gs / 13.0)); h = rpH(q2 + 31.0);
          if (h < 0.13) { vec2 c = gCut(vec2(gt, gs), (q2 + 0.5) * vec2(3.6, 13.0) + vec2(0.0, (h - 0.06) * 60.0), vec2(0.45 + 0.8 * rpH(q2 + 3.0), 0.6 + 1.9 * rpH(q2 + 9.0)), gp); w *= (1.0 - c.x * mix(0.17, -0.06, rpH(q2 + 5.0))) * (1.0 - 0.28 * c.y); }`} }
        ${lite ? '' : `if (gp < 0.25) { float id = floor(gs / 27.0), h = rpH(vec2(id, 41.0)), wig = (rpN(vec2(gs * 0.45, id)) - 0.5) * 0.7 + (rpN(vec2(gs * 3.1, id + 4.0)) - 0.5) * 0.1; // cracks: some open, some sealed with a darker band
          if (h < 0.55) w *= 1.0 - (h < 0.2 ? 0.22 * gLine(gt - (rpH(vec2(id, 43.0)) - 0.5) * 10.0 - wig, 0.035, gp) : 0.42 * gLine(gt - (rpH(vec2(id, 43.0)) - 0.5) * 10.0 - wig, 0.008, gp)) * smoothstep(0.0, 0.12, fract(gs / 27.0)) * smoothstep(1.0, 0.85, fract(gs / 27.0));
          id = floor(gs / 17.0); h = rpH(vec2(id, 51.0)); wig = (rpN(vec2(gt * 0.5, id)) - 0.5) * 1.1 + (rpN(vec2(gt * 3.3, id + 4.0)) - 0.5) * 0.12;
          if (h < 0.5) w *= 1.0 - (h < 0.18 ? 0.22 * gLine(gs - (id + 0.5) * 17.0 - wig, 0.035, gp) : 0.42 * gLine(gs - (id + 0.5) * 17.0 - wig, 0.008, gp)) * smoothstep(0.35, 0.5, rpN(vec2(gt * 0.35, id + 9.0)));
          float e = 0.5 - abs(fract(vGr.z) - 0.5); w *= 1.0 - gOn * 0.4 * gLine(e * 3.2 - 0.12 + (rpN(vec2(gs * 2.0, 2.0)) - 0.5) * 0.05, 0.008, gp) * smoothstep(0.45, 0.6, rpN(vec2(gs * 0.07, floor(vGr.z + 0.5)))); } // the paving seam beside a lane line`}`,
    tail: `
        { float dr = 100.0 - vGr.x, dl = 100.0 - vGr.y, d = min(dr, dl), a = step(0.24, rpH(vec2(floor(gs / 47.0), dr < dl ? 3.0 : 8.0))); // concrete gutter along the kerb, paved over in places
          float g = a * (1.0 - smoothstep(0.42 - gp, 0.42 + gp, d)), jt = gLine(abs(fract(gs / 2.0) - 0.5) * 2.0 - 1.0, 0.008, gp);
          diffuseColor.rgb = mix(diffuseColor.rgb * vec3(1.0, 1.013, 1.026) * (1.0 - 0.14 * (1.0 - smoothstep(0.0, 0.5, d))), diffuse * vec3(0.156, 0.153, 0.144) * (0.5 + worn) * (0.8 + 0.4 * fine) * (1.0 - 0.45 * jt) * (0.78 + 0.22 * smoothstep(0.0, 0.12, d)), g); }`
  });
  // lane coordinate at lateral t for lanes from a to b (our side) and c to d (the other side of a two-way street, none: c >= d)
  const laneU = (t, a, b, m, c, d, m2) => t < a ? 0 : t <= b || !(d > c) ? 1 + (t - a) / (b - a) * m : t < c ? 1 + m : 1 + m + Math.min(1, (t - c) / (d - c)) * m2;

  /* ================= pavements ================= */
  let PM = null;
  function paveMat(worn) {
    if (PM) return PM; const m = PM = new T.MeshStandardMaterial({ roughness: 0.85, side: T.DoubleSide, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -6 });
    m.onBeforeCompile = sh => {
      sh.uniforms.rpWorn = { value: worn };
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aG; varying vec4 vG; varying vec2 vRp;').replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvG = aG; vRp = (modelMatrix * vec4(transformed, 1.0)).xz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
        varying vec4 vG; varying vec2 vRp; uniform sampler2D rpWorn;
        float pH(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        // tiles of size z: xy the tile's number, z its joint; f fades both out where a tile is smaller than a pixel
        vec3 tile(vec2 p, vec2 z, float bond, float r, float px){ vec2 q = p / z; q.y += bond * 0.5 * mod(floor(q.x), 2.0); vec2 e = (0.5 - abs(fract(q) - 0.5)) * z; float m = min(e.x, e.y); return vec3(floor(q), (1.0 - smoothstep(r - 0.5 * px, r + 0.5 * px + 0.002, m)) * min(1.0, 2.0 * r / px)); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
        { float d = vG.x, s = vG.y, gst = step(16.0, vG.z), tac = step(8.0, vG.z - 16.0 * gst), k = floor(vG.z - 16.0 * gst - 8.0 * tac + 0.5), px = max(max(fwidth(d), fwidth(s)), 1e-4), a = texture2D(rpWorn, vRp / 5.3).r, b = texture2D(rpWorn, vRp.yx / 1.9).r;
          vec3 c; float j = 0.0;
          if (d < 0.15) { // kerb stones of 1 m, their face towards the road (d < 0) and their top; red or yellow paint where stopping is forbidden
            float id = floor(s), e = (0.5 - abs(fract(s) - 0.5)); j = (1.0 - smoothstep(0.006 - 0.5 * px, 0.008 + 0.5 * px, e)) * min(1.0, 0.014 / px);
            c = vec3(0.19, 0.185, 0.172) * (0.88 + 0.24 * pH(vec2(id, 2.0)));
            if (vG.w > 0.5) { float chip = smoothstep(0.5, 0.68, a * 0.45 + b * 0.62); c = mix((vG.w > 1.5 ? vec3(0.69, 0.356, 0.013) : vec3(0.36, 0.04, 0.03)) * (0.36 + 0.4 * b + 0.3 * a), c * 0.8, chip * 0.8); }
            c *= d < 0.0 ? 0.72 + 0.28 * smoothstep(-0.16, -0.05, d) : 1.0;
          } else {
            float f; vec3 t;
            if (k < 0.5) { t = tile(vec2(d, s), vec2(0.3), 0.0, 0.005, px); f = 1.0 - smoothstep(0.12, 0.35, px); c = vec3(0.122, 0.122, 0.117) * (1.0 + f * 0.26 * (pH(t.xy) - 0.5)); }
            else if (k < 1.5) { t = tile(vec2(d, s), vec2(0.3), 0.0, 0.005, px); f = 1.0 - smoothstep(0.12, 0.35, px); float h = pH(t.xy), r = mod(t.x + t.y, 2.0); r = h < 0.16 ? 1.0 - r : r; c = mix(vec3(0.127, 0.104, 0.093), mix(vec3(0.118, 0.12, 0.114), vec3(0.136, 0.088, 0.072), r) * (0.88 + 0.24 * pH(t.yx + 3.0)), f); }
            else if (k < 2.5) { t = tile(vec2(d, s), vec2(0.1, 0.2), 1.0, 0.003, px); f = 1.0 - smoothstep(0.05, 0.16, px); c = vec3(0.128, 0.077, 0.062) * (1.0 + f * 0.36 * (pH(t.xy) - 0.5)); }
            else if (k < 3.5) { t = tile(vec2(d, s), vec2(0.3), 0.0, 0.005, px); f = 1.0 - smoothstep(0.12, 0.35, px); c = mix(vec3(0.137, 0.138, 0.135), vec3(pH(t.xy) < 0.38 ? 0.088 : 0.168) * (0.92 + 0.16 * pH(t.yx)), f); }
            else if (k < 4.5) { t = tile(vec2(d, s), vec2(0.3, 0.6), 1.0, 0.004, px); f = 1.0 - smoothstep(0.12, 0.35, px); c = vec3(0.186, 0.182, 0.17) * (1.0 + f * 0.16 * (pH(t.xy) - 0.5)); }
            else { t = tile(vec2(0.9, s), vec2(1.8, 2.0), 0.0, 0.006, px); c = vec3(0.162, 0.159, 0.149) * (1.0 + 0.16 * (pH(t.yy) - 0.5)) * (0.6 + 0.4 * texture2D(rpWorn, vRp / 9.0 + 0.4).r + 0.4 * texture2D(rpWorn, vRp * 1.3).r); }
            j = t.z;
            if (gst > 0.5 && d > 0.45 && d < 1.95) c = vec3(0.052, 0.088, 0.06) * (0.9 + 0.2 * pH(t.xy)) * (0.8 + 0.4 * b);
            if (tac > 0.5 && d > 0.45 && d < 1.05) { t = tile(vec2(d - 0.45, s), vec2(0.3), 0.0, 0.005, px); j = t.z; c = vec3(0.29, 0.2, 0.055) * (0.85 + 0.3 * pH(t.xy)); }
          }
          float dirt = 0.62 + 0.5 * a + 0.26 * b; // dust and gum
          diffuseColor.rgb *= c * dirt * (1.0 - 0.5 * j); }`);
    };
    return m;
  }
  // rows: the pavement edge every 2 m or so, { x, z: the kerb line; ox, oz: away from the road; w: width; s: metres along; k: paving (-1: planted, kerb stones only);
  // p: kerb paint (0, 1 red, 2 yellow); dr: 0..1 how far the kerb is lowered; tc: tactile strip; gs: green strip }, null where the kerb is open. H: ground height
  const TOP = 0.17, LOW = 0.11, RAMP = 1.5; // the kerb's height above the ground, how much of it a lowered kerb loses, and where the ramp has climbed back
  const dropAt = (dr, d) => dr * LOW * (1 - clamp((d - 0.15) / (RAMP - 0.15), 0, 1));
  const dropIn = (a, b, f, d) => { const u = clamp((d - 0.15) / (RAMP - 0.15), 0, 1); return LOW * (f + u <= 1 ? a * (1 - f - u) + b * f : b * (1 - u)); }; // the same between two rows (lowered by a and b, f: how far from the first to the second), as the two triangles pave() draws there
  function pave(rows, H, grp, worn) {
    const P = [], N = [], G = [], I = []; let prev = null, ps = null;
    const put = (x, y, z, nx, ny, nz, d, s, k, p) => { P.push(x, y, z); N.push(nx, ny, nz); G.push(d, s, k, p); return P.length / 3 - 1; };
    const emit = (r, k, p) => { const o = [], top = k < 0 ? 0.215 : TOP, v = (d, y, face) => { const x = r.x + r.ox * d, z = r.z + r.oz * d; o.push(put(x, H(x, z) + y, z, face ? -r.ox : 0, face ? 0 : 1, face ? -r.oz : 0, face && y < 0.03 ? -0.16 : face ? -0.001 : d, r.s, Math.max(0, k), p)); };
      const lo = top - dropAt(r.dr || 0, 0); v(0, 0.02, 1); v(0, lo, 1); v(0, lo); v(0.15, lo); if (k >= 0) { v(0.1501, lo); v(Math.min(RAMP, r.w * 0.6), top - dropAt(r.dr || 0, Math.min(RAMP, r.w * 0.6))); v(r.w, top); } return o; };
    for (const r of rows) { if (!r) { prev = null; continue; }
      if (ps && prev) { const k = prev.k < 0 && r.k < 0 ? -1 : Math.max(prev.k, r.k) + (prev.tc && r.tc ? 8 : 0) + (r.gs ? 16 : 0), p = prev.p || 0, sig = k * 10 + p, a = ps.sig === sig ? ps.ids : emit(prev, k, p), b = emit(r, k, p), flip = r.ox * (r.z - prev.z) - r.oz * (r.x - prev.x) > 0;
        for (let q = 0; q + 1 < a.length; q++) { if (q === 1 || q === 3) continue; flip ? I.push(a[q], b[q], a[q + 1], a[q + 1], b[q], b[q + 1]) : I.push(a[q], a[q + 1], b[q], a[q + 1], b[q + 1], b[q]); }
        ps = { sig, ids: b }; } else ps = { sig: NaN, ids: null };
      prev = r; }
    if (!I.length) return null; const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('aG', new T.Float32BufferAttribute(G, 4)); g.setIndex(I);
    const m = new T.Mesh(g, paveMat(worn)); m.receiveShadow = true; grp.add(m); return m;
  }

  // drain grates in the gutter, a guess: one about every 8 m, none where the kerb is lowered. on(i): a gutter there. Slots across the street
  function grates(rows, on, sd) { const L = []; for (let i = 0; i + 1 < rows.length; i++) { const a = rows[i], b = rows[i + 1]; if (!a || !b || !on(i) || a.dr > 0 || b.dr > 0) continue; const q = Math.floor(b.s / 8.3); if (q === Math.floor(a.s / 8.3) || hash(q, sd * 3.1 + (a.k || 0)) < 0.15) continue; L.push([a.x - a.ox * 0.215, a.z - a.oz * 0.215, a.ox, a.oz, 4, 0.185, 0.3, C && C.roam && !a.loop ? 0.075 : 0.083]); } return L; }
  /* ================= covers, grates, tree pits ================= */
  let AT = null;
  function atlas() { // 4 × 2 cells of 256 px: 0 sewer cover in its concrete ring, 1 round chequer plate, 2 two rectangular plates, 3 valve lid, 4 drain grate, 5 tree pit, 6 a second sewer cover
    if (AT) return AT; const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 512; const g = cv.getContext('2d'); let r = 0; const rnd = () => hash(++r, 7.7);
    const cell = (i, f) => { g.save(); g.translate((i % 4) * 256 + 128, (i >> 2) * 256 + 128); g.beginPath(); g.rect(-126, -126, 252, 252); g.clip(); f(); g.restore(); };
    const disc = (R, c) => { g.fillStyle = c; g.beginPath(); g.arc(0, 0, R, 0, 7); g.fill(); }, ring = (R, w, c) => { g.strokeStyle = c; g.lineWidth = w; g.beginPath(); g.arc(0, 0, R, 0, 7); g.stroke(); };
    const grit = (R, n, a, sq) => { for (let i = 0; i < n; i++) { const x = (rnd() * 2 - 1) * R, y = (rnd() * 2 - 1) * R; if (!sq && x * x + y * y > R * R) continue; g.fillStyle = rnd() < 0.5 ? `rgba(20,18,16,${a})` : `rgba(190,184,172,${a})`; g.fillRect(x, y, 1 + rnd() * 3, 1 + rnd() * 3); } };
    cell(0, () => { disc(118, '#8b8982'); grit(116, 900, 0.16); disc(92, '#2b2a29'); disc(87, '#605d59'); for (let q = 1; q < 6; q++) ring(q * 14 + 6, 4, '#3b3937'); for (let a = 0; a < 24; a++) { g.save(); g.rotate(a / 24 * 6.2832); g.fillStyle = '#403e3b'; g.fillRect(24, -2, 60, 4); g.restore(); } disc(13, '#4a4744'); grit(90, 600, 0.2); });
    cell(1, () => { disc(120, '#2c2b2a'); disc(113, '#5f5d5a'); g.save(); g.beginPath(); g.arc(0, 0, 104, 0, 7); g.clip(); g.fillStyle = '#43413f'; for (let y = -110; y < 110; y += 13) for (let x = -110; x < 110; x += 13) g.fillRect(x + ((y / 13 | 0) % 2 ? 6 : 0), y, 7, 7); g.restore(); for (const x of [-70, 70]) { g.fillStyle = '#1f1e1d'; g.fillRect(x - 9, -4, 18, 8); } grit(112, 700, 0.2); });
    cell(2, () => { g.fillStyle = '#7f7d76'; g.fillRect(-124, -124, 248, 248); grit(124, 900, 0.14, 1); g.fillStyle = '#292827'; g.fillRect(-112, -112, 224, 224); for (const x of [-109, 3]) { g.fillStyle = '#5e5c59'; g.fillRect(x, -109, 106, 218); g.fillStyle = '#474542'; for (let y = -104; y < 104; y += 14) for (let q = 4; q < 100; q += 14) g.fillRect(x + q + ((y / 14 | 0) % 2 ? 6 : 0), y, 7, 4); g.fillStyle = '#1f1e1d'; g.fillRect(x + 45, -100, 16, 8); g.fillRect(x + 45, 92, 16, 8); } grit(108, 700, 0.18, 1); });
    cell(3, () => { disc(118, '#85837c'); grit(116, 700, 0.18); disc(78, '#262524'); disc(72, '#565450'); g.fillStyle = '#35332f'; g.fillRect(-48, -7, 96, 14); grit(72, 260, 0.2); });
    cell(4, () => { g.fillStyle = '#4c4a47'; g.fillRect(-124, -124, 248, 248); for (let y = -112; y < 108; y += 19) { g.fillStyle = '#100f0f'; g.fillRect(-112, y, 224, 11); g.fillStyle = '#6b6864'; g.fillRect(-112, y + 11, 224, 3); } g.fillStyle = '#54514e'; for (const x of [-60, 0, 60]) g.fillRect(x - 3, -114, 6, 228); g.fillStyle = 'rgba(96,82,58,.5)'; for (let i = 0; i < 26; i++) g.fillRect(-108 + rnd() * 206, -108 + rnd() * 206, 5 + rnd() * 9, 3 + rnd() * 5); });
    cell(5, () => { g.fillStyle = '#7d7a73'; g.fillRect(-124, -124, 248, 248); g.fillStyle = '#3e3428'; g.fillRect(-110, -110, 220, 220); for (let i = 0; i < 1500; i++) { const v = rnd(); g.fillStyle = v < 0.35 ? '#2c251c' : v < 0.7 ? '#574a39' : v < 0.88 ? '#4d5a2c' : '#77664a'; g.fillRect(-108 + rnd() * 212, -108 + rnd() * 212, 2 + rnd() * 6, 2 + rnd() * 4); } });
    cell(6, () => { disc(114, '#2a2928'); disc(108, '#64625e'); for (let a = 0; a < 6.28; a += 0.3927) for (let q = 24; q < 100; q += 15) { g.save(); g.rotate(a + (q % 2 ? 0.2 : 0)); g.fillStyle = '#454340'; g.fillRect(q, -5, 9, 10); g.restore(); } ring(98, 4, '#403e3b'); disc(16, '#4a4845'); grit(108, 700, 0.2); });
    AT = new T.CanvasTexture(cv); AT.encoding = T.sRGBEncoding; AT.anisotropy = 8; return AT;
  }
  // streets as segments in a grid, for the direction of a cover and the kerb of a lamp
  function segments(M) { if (M.gseg) return M.gseg; const grid = new Map(), S = []; for (const r of M.roads) { if (r.lay > 0 || r.c > 4) continue; const p = r.p, h = (r.w || 6) / 2; for (let i = 0; i + 3 < p.length; i += 2) { const dx = p[i + 2] - p[i], dz = p[i + 3] - p[i + 1], l = Math.hypot(dx, dz); if (l < 0.1) continue; const s = { x: p[i], z: p[i + 1], tx: dx / l, tz: dz / l, l, h, r }; S.push(s); const seen = new Set(); for (let q = 0, m = Math.ceil(l / 20); q <= m; q++) seen.add(Math.floor((p[i] + dx * q / m) / 40) * 1e4 + Math.floor((p[i + 1] + dz * q / m) / 40)); for (const k of seen) { if (!grid.has(k)) grid.set(k, []); grid.get(k).push(s); } } } return M.gseg = grid; }
  function nearest(x, z, main) { let b = null, bd = 1e9; const i = Math.floor(x / 40), j = Math.floor(z / 40); for (let a = -1; a <= 1; a++) for (let c = -1; c <= 1; c++) { const l = C.seg.get((i + a) * 1e4 + j + c); if (l) for (const s of l) { if (main && s.r.c > 3) continue; const f = clamp((x - s.x) * s.tx + (z - s.z) * s.tz, 0, s.l), d = Math.hypot(x - s.x - s.tx * f, z - s.z - s.tz * f) - s.h; if (d < bd) { bd = d; b = s; } } } return b && [b, bd]; }
  // tree pits: the median size of the surveyed ones under each street tree that stands on paving
  const pit = (x, z, tx, tz, y) => [x, z, tx, tz, 5, D.j.pit[0] / 2, D.j.pit[1] / 2, y];
  function pits(trees) { C.trees = trees; if (!D) return; const L = []; for (const [x, z] of trees) { const y = C.G(x, z) - C.H(x, z); if (y < 0.1 || y > 0.18) continue; const s = nearest(x, z); if (s) L.push(pit(x, z, s[0].tx, s[0].tz, y + 0.006)); } add('pits', L); }
  const treesIn = (x0, z0, d) => (C.trees || []).filter(([x, z]) => x >= x0 && x < x0 + d && z >= z0 && z < z0 + d);
  function init(c) { // c: { W, H, G, edge, inBld, deck, roam, coarse, grp }
    C = c; if (!c) return; C.seg = segments(c.W.M); C.at = null; C.extra = new Map(); C.dirty = true; if (!D) return;
    C.ang = new Float32Array(D.j.covers).fill(NaN);
    const cap = c.coarse ? 420 : 1500, g = new T.BufferGeometry(); C.cap = cap; C.pos = new Float32Array(cap * 12); C.uv = new Float32Array(cap * 8); const nor = new Float32Array(cap * 12), ix = new Uint16Array(cap * 6);
    for (let i = 0; i < cap; i++) { for (let q = 0; q < 4; q++) nor[i * 12 + q * 3 + 1] = 1; ix.set([i * 4, i * 4 + 2, i * 4 + 1, i * 4 + 1, i * 4 + 2, i * 4 + 3], i * 6); }
    g.setAttribute('position', new T.BufferAttribute(C.pos, 3).setUsage(T.DynamicDrawUsage)); g.setAttribute('normal', new T.BufferAttribute(nor, 3)); g.setAttribute('uv', new T.BufferAttribute(C.uv, 2).setUsage(T.DynamicDrawUsage)); g.setIndex(new T.BufferAttribute(ix, 1)); g.setDrawRange(0, 0);
    C.mesh = new T.Mesh(g, new T.MeshStandardMaterial({ map: atlas(), color: new T.Color(0.62, 0.62, 0.63), roughness: 0.75, metalness: 0, transparent: true, depthWrite: false, side: T.DoubleSide, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -12 }));
    C.mesh.frustumCulled = false; C.mesh.receiveShadow = true; C.mesh.renderOrder = 1; C.mesh.userData.keep = true; c.grp.add(C.mesh);
  }
  // things a builder adds: [x, z, tx, tz (along the street), cell, half length along, half width across, height above the ground]
  function add(key, list) { if (!C) return; list && list.length ? C.extra.set(key, list) : C.extra.delete(key); C.dirty = true; }
  let QN = 0;
  function put(x, z, tx, tz, ci, a, b, y) { if (QN >= C.cap) return; const o = QN * 12, u = QN * 8, H = C.H, u0 = (ci % 4) / 4 + 0.004, v0 = 1 - ((ci >> 2) + 1) / 2 + 0.008, P = C.pos, V = C.uv; for (let q = 0; q < 4; q++) { const s = q & 1 ? 1 : -1, t = q & 2 ? 1 : -1, px = x + tx * a * s - tz * b * t, pz = z + tz * a * s + tx * b * t; P[o + q * 3] = px; P[o + q * 3 + 1] = H(px, pz) + y; P[o + q * 3 + 2] = pz; V[u + q * 2] = u0 + (q & 1 ? 0.242 : 0); V[u + q * 2 + 1] = v0 + (q & 2 ? 0.484 : 0); } QN++; }
  function level(x, z) { const e = C.edge(x, z); if (e < -0.1) return 0.08; if (C.roam) return C.onRoad(x, z, 0.2) ? 0.074 : NaN; if (e > 22) return NaN; const s = nearest(x, z); return s && s[1] < -0.2 && e > 0.6 ? 0.05 : NaN; } // how high the drawn carriageway lies above the ground here; NaN: none
  function covers(cx, cz) {
    const M = C.W.M, V = D.cov, R = C.coarse ? 60 : 115, X0 = cx + M.sx / 2, Y0 = M.z0 - V.y0 - cz; /* from the corner of the grid */ QN = 0;
    for (let i = Math.max(0, Math.floor((X0 - R) / V.cs)); i <= Math.min(V.nx - 1, Math.floor((X0 + R) / V.cs)); i++) for (let j = Math.max(0, Math.floor((Y0 - R) / V.cs)); j <= Math.min(V.ny - 1, Math.floor((Y0 + R) / V.cs)); j++) for (let q = V.at[i * V.ny + j], e = V.at[i * V.ny + j + 1]; q < e; q++) {
      const x = i * V.cs + V.x[q] / 10 - M.sx / 2, z = M.z0 - V.y0 - j * V.cs - V.y[q] / 10; if ((x - cx) ** 2 + (z - cz) ** 2 > R * R || C.ang[q] === 99) continue;
      const y = level(x, z); if (y !== y) { C.ang[q] = 99; continue; } if (C.ang[q] !== C.ang[q]) { const s = nearest(x, z); C.ang[q] = s ? Math.atan2(s[0].tz, s[0].tx) : 0; }
      const k = V.k[q], a = C.ang[q] + (k < 2 ? hash(q) * 6.28 : 0), w = V.w[q] / 200, l = V.l[q] / 200, ci = k === 0 ? (q % 3 ? 0 : 6) : k, f = ci === 0 ? 1.28 : ci === 3 ? 1.5 : ci === 2 ? 1.12 : 1.06; put(x, z, Math.cos(a), Math.sin(a), ci, (k === 2 ? l : w) * f, w * f, y); }
    for (const l of C.extra.values()) for (const o of l) { const d = (o[0] - cx) ** 2 + (o[1] - cz) ** 2; if (d < R * R * 0.7) put(o[0], o[1], o[2], o[3], o[4], o[5], o[6], o[7]); }
    const g = C.mesh.geometry; g.attributes.position.needsUpdate = g.attributes.uv.needsUpdate = true; g.setDrawRange(0, QN * 6); C.shown = QN;
  }

  /* ================= street lamps ================= */
  const NIGHT = { value: 0 };
  // merged geometry of one lamp, 10 m tall unless h says otherwise; arms along local ±x, glow marks the lit glass
  function lampGeo(type) {
    const P = [], N = [], K = [], L = [], I = [], v = new T.Vector3(), col = { grey: lin(0x8f9496), rust: lin(0x5b3a30), white: lin(0xc9ccca), blue: lin(0x2d5fa6), pale: lin(0xa9bcc6), dark: lin(0x5f6467), glass: lin(0xf2efe2) };
    const tube = (pts, r0, r1, c, n = 6) => { const m = pts.length; let base = P.length / 3; for (let i = 0; i < m; i++) { const a = pts[Math.max(0, i - 1)], b = pts[Math.min(m - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], dz = (b[2] || 0) - (a[2] || 0), l = Math.hypot(dx, dy, dz) || 1, ux = -dy / l, uy = dx / l, r = r0 + (r1 - r0) * i / (m - 1); for (let q = 0; q <= n; q++) { const t = q / n * 6.28319, c1 = Math.cos(t), s1 = Math.sin(t); P.push(pts[i][0] + ux * c1 * r, pts[i][1] + uy * c1 * r, (pts[i][2] || 0) + s1 * r); N.push(ux * c1, uy * c1, s1); K.push(c.r, c.g, c.b); L.push(0); } } for (let i = 0; i + 1 < m; i++) for (let q = 0; q < n; q++) { const a = base + i * (n + 1) + q, b = a + n + 1; I.push(a, a + 1, b, a + 1, b + 1, b); } };
    const box = (x, y, z, w, h, d, c, tilt = 0, glow = 0) => { const g = new T.BoxGeometry(w, h, d), b = P.length / 3, ca = Math.cos(tilt), sa = Math.sin(tilt); for (let i = 0; i < g.attributes.position.count; i++) { v.fromBufferAttribute(g.attributes.position, i); P.push(x + v.x * ca - v.y * sa, y + v.x * sa + v.y * ca, z + v.z); const n = g.attributes.normal; N.push(n.getX(i) * ca - n.getY(i) * sa, n.getX(i) * sa + n.getY(i) * ca, n.getZ(i)); K.push(c.r, c.g, c.b); L.push(glow); } for (const i of g.index.array) I.push(b + i); };
    const head = (x, y, s, c, k = 1) => { box(x + s * 0.3 * k, y, 0, 0.72 * k, 0.13 * k, 0.3 * k, c, s * 0.12); box(x + s * 0.36 * k, y - 0.06 * k, 0, 0.46 * k, 0.05, 0.22 * k, col.glass, s * 0.12, 1); };
    const arc = (s, y0, y1, L1, n = 5) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n; return [s * L1 * (1 - Math.cos(t * 1.5708)) * 0.35 + s * L1 * t * 0.65, y0 + (y1 - y0) * Math.sin(t * 1.5708)]; });
    const base = (c, r) => { tube([[0, 0], [0, 0.5]], r * 1.6, r * 1.45, c, 8); };
    if (type === 0) { tube([[0, 0], [0, 9.2]], 0.115, 0.065, col.grey, 8); base(col.grey, 0.115); for (const s of [1, -1]) { tube(arc(s, 8.3, 10, 1.9), 0.045, 0.035, col.grey, 5); head(s * 1.85, 10.02, s, col.grey); } } // slim twin, swept arms
    else if (type === 1) { tube([[0, 0], [0, 10]], 0.13, 0.085, col.rust, 8); base(col.rust, 0.13); for (const s of [1, -1]) { tube([[0, 9.7], [s * 2.1, 9.95]], 0.05, 0.04, col.rust, 5); tube([[0, 8.7], [s * 1.35, 9.82]], 0.028, 0.028, col.rust, 4); head(s * 2.05, 9.98, s, col.dark); } }
    else if (type === 2) { for (const z of [-0.13, 0.13]) tube([[0, 0, z], [0, 9.8, z]], 0.075, 0.06, col.white, 7); box(0, 1.15, 0, 0.3, 2.3, 0.5, col.blue); tube([[-0.06, 9.1], [0.06, 9.1]], 0.42, 0.42, col.white, 12); for (const s of [1, -1]) { tube([[0, 9.6], [s * 1.9, 9.9]], 0.05, 0.04, col.white, 5); head(s * 1.85, 9.94, s, col.white); } }
    else if (type === 3) { tube([[0, 0], [0, 8.4]], 0.105, 0.06, col.grey, 8); base(col.grey, 0.105); tube(arc(1, 8.3, 10, 1.9), 0.055, 0.038, col.grey, 5); head(1.85, 10.02, 1, col.grey); }
    else if (type === 4) { tube([[0, 0], [0, 9.6]], 0.12, 0.07, col.pale, 8); base(col.pale, 0.12); tube([[0, 9.4], [1.9, 9.85]], 0.05, 0.04, col.pale, 5); head(1.85, 9.9, 1, col.pale); tube([[0, 5.1], [-0.95, 5.35]], 0.035, 0.03, col.pale, 5); head(-0.9, 5.38, -1, col.pale, 0.7); }
    else { tube([[0, 0], [0, 9.6]], 0.075, 0.055, col.dark, 6); tube([[0, 9.5], [0.95, 9.9]], 0.035, 0.03, col.dark, 4); head(0.9, 9.94, 1, col.dark, 0.85); } // the 5 m lamp of the alleys, drawn at half height
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('color', new T.Float32BufferAttribute(K, 3)); g.setAttribute('aGlow', new T.Float32BufferAttribute(L, 1)); g.setIndex(I); return g;
  }
  let LK = null;
  function lampKit() { if (LK) return LK; const m = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0.25, side: T.DoubleSide }); m.onBeforeCompile = sh => { sh.uniforms.uGl = NIGHT; sh.vertexShader = 'attribute float aGlow; varying float vGl;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vGl = aGlow;'); sh.fragmentShader = 'varying float vGl; uniform float uGl;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += vec3(1.0, 0.86, 0.66) * vGl * uGl;'); }; return LK = { m, g: [0, 1, 2, 3, 4, 5].map(lampGeo) }; }
  const TWIN = { '艋舺大道': 1, '仁愛路一段': 2, '凱達格蘭大道': 2 }, ONE = { '信義路二段': 4, '信義路三段': 4 };
  const RL = c => c.coarse ? 190 : 380;
  // The lamps of the city are far more than anybody drives past: each square of the data gets its posts when somebody comes near (lay), a post never depends on another one.
  function* lamps(trees) { // to be done before anything that has to stand clear of the lamps. Its value false: no data, the caller sets its own; else C.spots is what they light. trees: [[x, z]], no post stands in a trunk
    if (!D) return false; const TG = C.trunks = new Map(); let t0 = performance.now(); for (const t of trees || C.trees || []) { if (performance.now() - t0 > 1.5) { yield; t0 = performance.now(); } const k = trunkKey(t[0], t[1]), l = TG.get(k); l ? l.push(t) : TG.set(k, [t]); }
    C.lamps = []; C.lb = new Map(); C.laid = new Uint8Array(D.lamp.nx * D.lamp.ny); C.spots = { [Symbol.iterator]: spots };
    const K = lampKit(), cap = C.coarse ? 160 : 420; C.lm = K.g.map((g, t) => { const im = new T.InstancedMesh(g, K.m, cap); im.count = 0; im.instanceMatrix.setUsage(T.DynamicDrawUsage); im.castShadow = im.receiveShadow = true; im.frustumCulled = false; im.userData.keep = im.userData.lamp = true; C.grp.add(im); return im; }); return true;
  }
  const trunkKey = (x, z) => Math.floor(x / 4) * 4096 + Math.floor(z / 4);
  // what lights the ground (lamps.js), for the whole map: [x, z, strength, radius], from the surveyed place of each lamp; one at a street lights it from its arm
  function* spots() { const V = D.lamp, M = C.W.M; for (let sq = 0; sq < V.nx * V.ny; sq++) { const e = V.at[sq + 1]; let low = 0; for (let i = V.at[sq]; i < e; i++) if (!V.h[i]) low++; const dim = Math.min(1, 6 / low); /* rows of lamps without a height, up to one a metre: the ceilings of underpasses and tunnels. Together they light no more than six (a choice) */ for (let i = V.at[sq]; i < e; i++) { const x = Math.floor(sq / V.ny) * V.cs + V.x[i] / 10 - M.sx / 2, z = M.z0 - V.y0 - sq % V.ny * V.cs - V.y[i] / 10, h = V.h[i] / 10; if (Math.abs(x) > M.sx / 2 - 6 || z < 6 - M.z0 || z > M.z1 - 6) continue;
    const tall = h >= 6, s = h >= 4.5 && nearest(x, z, tall); if (!s || s[1] > (tall ? 14 : 5)) { yield [x, z, h >= 4.5 ? 0.55 : h ? 0.35 : 0.35 * dim, h >= 4.5 ? 15 : 11]; continue; }
    const g = s[0], q = Math.max(0, 0.45 - s[1]) - (tall ? 2.1 : 1.2), sd = (x - g.x) * g.tz - (z - g.z) * g.tx > 0 ? 1 : -1, two = tall && V.n[i] > 1; if (two) yield [x + g.tz * sd * (q + 4.2), z - g.tx * sd * (q + 4.2), 0.85, 26]; yield [x + g.tz * sd * q, z - g.tx * sd * q, tall ? two ? 0.85 : 1 : 0.6, tall ? two ? 26 : 22 : 15]; } } }
  // the posts of the squares that reach into x0..x1, z0..z1, in steps of 1.5 ms; its value: how many are new. m: how far a post moves at most from its surveyed place
  function* lay(x0, z0, x1, z1) { if (!C || !C.lamps) return 0; const B = C, V = D.lamp, M = B.W.M, m = 10, n0 = B.lamps.length; let t0 = performance.now();
    const i1 = Math.min(V.nx - 1, Math.floor((x1 + m + M.sx / 2) / V.cs)), j1 = Math.min(V.ny - 1, Math.floor((M.z0 - V.y0 - z0 + m) / V.cs)); for (let i = Math.max(0, Math.floor((x0 - m + M.sx / 2) / V.cs)); i <= i1; i++) for (let j = Math.max(0, Math.floor((M.z0 - V.y0 - z1 - m) / V.cs)); j <= j1; j++) { const sq = i * V.ny + j;
      while (!B.laid[sq]) { B.laid[sq] = 1; for (let q = V.at[sq], e = V.at[sq + 1]; q < e; q++) post(i * V.cs + V.x[q] / 10 - M.sx / 2, M.z0 - V.y0 - j * V.cs - V.y[q] / 10, V.h[q] / 10, V.n[q]); } if (performance.now() - t0 > 1.5) { yield; if (C !== B) return 0; t0 = performance.now(); } } return B.lamps.length - n0; }
  const trunk = (x, z) => { for (const a of [-0.55, 0.55]) for (const b of [-0.55, 0.55]) for (const t of C.trunks.get(trunkKey(x + a, z + b)) || []) if (Math.hypot(t[0] - x, t[1] - z) < 0.55) return true; return false; };
  function post(x, z, h, n) { const M = C.W.M; if (h < 4.5 || Math.abs(x) > M.sx / 2 - 6 || z < 6 - M.z0 || z > M.z1 - 6) return; // the small lamps of parks and underpasses only give light
      const tall = h >= 6, s = nearest(x, z, tall); if (!s || s[1] > (tall ? 14 : 5)) return;
      const g = s[0], lat = (x - g.x) * g.tz - (z - g.z) * g.tx, sd = lat > 0 ? 1 : -1; let ox = g.tz * sd, oz = -g.tx * sd, move = 0, slip = 0, best = -1; // out of the carriageway, away from its middle
      const hh = tall ? h : 5, dk = C.deck && C.deck(x, z), under = (a, b) => { const q = C.deck && C.deck(a, b); return q && hh > q.h - 1.5; }; // a lamp that would reach through a viaduct: the data does not say where its foot is; it stands on the deck, beside the parapet
      // ours is a little wider or lies beside the surveyed kerb: the lamp stands behind the kerb that is drawn, or where a narrow divider leaves the most room
      const room = (a, b) => C.inBld(a, b) || trunk(a, b) || under(a, b) || C.roam && C.onRoad(a, b, -0.15) ? -1 : C.edge(a, b) > 0.3 && C.G(a, b) - C.H(a, b) > 0.1 ? C.edge(a, b) : Math.min(C.edge(a, b), (nearest(a, b) || [0, 9])[1]); // on a drawn pavement or divider only the kerb counts
      let up = dk && hh > dk.h - 1.5 && dk; if (up) { for (let q = 0; q < 4; q++) { ox = up.ox; oz = up.oz; x = up.x + ox * (up.w / 2 - 0.2); z = up.z + oz * (up.w / 2 - 0.2); const v = C.deck(x, z, up.h + 0.4); if (!v || up.h + hh < v.h - 1.5) break; up = v; } /* a second deck above or running into this one */ best = C.W.anyElev && C.edge(x, z) < 0.12 ? -1 : 1; }
      else for (let m = 0; m <= (tall ? 4.8 : 3.2) && best < 0.45; m += 0.3) { const r = room(x + ox * m, z + oz * m); if (r > best + 0.02) { best = r; move = m; } }
      if (best < 0.12 && !up) for (const u of [0, 0.9, -0.9, 1.8, -1.8, 2.7, -2.7]) for (let m = 0; m <= (tall ? 7.8 : 3.2) && best < 0.45; m += 0.3) for (const q of m && m < 3.1 ? [m, -m] : [m]) { const r = room(x + ox * q + g.tx * u, z + oz * q + g.tz * u); if (r > best + 0.02) { best = r; move = q; slip = u; } } // a tree, a building or a wider carriageway of ours in the way: along the street, or to the other side of what is there
      if (best < 0.12) { C.unlit = (C.unlit || 0) + 1; return; } x += ox * move + g.tx * slip; z += oz * move + g.tz * slip; // nowhere to stand: no post
      const t = !tall ? 5 : n > 1 ? TWIN[g.r.n] || 0 : ONE[g.r.n] || 3, o = { x, z, y: up ? up.y : C.G(x, z), h: tall ? h : 5, t, a: Math.atan2(oz, -ox), m: 0 }; // local +x towards the street
      const k = Math.floor(x / 100) * 1000 + Math.floor(z / 100), l = C.lb.get(k); l ? l.push(o) : C.lb.set(k, [o]); C.lamps.push(o); }
  const mt = new T.Matrix4();
  function lampsShow(cx, cz) { const R = RL(C), q = Math.ceil(R / 100), a = Math.floor(cx / 100), b = Math.floor(cz / 100), cap = C.lm[0].instanceMatrix.count; for (const im of C.lm) im.count = 0;
    for (let i = a - q; i <= a + q; i++) for (let j = b - q; j <= b + q; j++) for (const o of C.lb.get(i * 1000 + j) || []) { const d = (o.x - cx) ** 2 + (o.z - cz) ** 2; if (d > (o.t === 5 ? R * R * 0.2 : R * R)) continue; const im = C.lm[o.t]; if (im.count >= cap) continue; const c = Math.cos(o.a), s = Math.sin(o.a), k = o.h / 10; mt.set(c, 0, s, o.x, 0, k, 0, o.y, -s, 0, c, o.z, 0, 0, 0, 1); im.setMatrixAt(im.count++, mt); }
    for (const im of C.lm) { im.instanceMatrix.needsUpdate = true; im.visible = im.count > 0; } }

  // every frame, with the camera's place: refills the meshes when it has moved on
  function update(x, z) { if (!C || !C.mesh) return; const A = C.at || (C.at = [1e9, 1e9, 1e9, 1e9]); if (C.dirty || Math.hypot(x - A[0], z - A[1]) > (C.coarse ? 12 : 20)) { A[0] = x; A[1] = z; C.dirty = false; covers(x, z); } if (!C.lm) return;
    if (Math.hypot(x - A[2], z - A[3]) > 45) { A[2] = x; A[3] = z; const R = RL(C) + 100; C.job = lay(x - R, z - R, x + R, z + R); lampsShow(x, z); } if (C.job) { const r = C.job.next(); if (r.done) { C.job = null; if (r.value) lampsShow(x, z); } } }
  const setNight = n => { NIGHT.value = n > 0.2 ? 1.2 + 4 * n : 0; };
  window.TGPGround = { fit, fitting, drape, load, init, update, add, pave, grates, pits, pit, treesIn, lamps, lay, kind, tactile, green, road, laneU, dropIn, setNight, nearest: (x, z, m) => C && nearest(x, z, m), get data() { return D; }, get ctx() { return C; }, TOP };
})();

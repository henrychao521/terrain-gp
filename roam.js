/* Free driving through Taipei for the leisure mode: every street of the map, not one closed circuit.
   net:     the street network (OpenStreetMap) as segments in a grid and as a directed graph that never strands a driver
   dress:   road surface for the whole map; markings, crossings, pavements, lamps, signals and people in blocks around the car
   traffic: other cars that keep their lane, their distance and the traffic lights
   parked:  cars standing in kerbside bays, a guess per street: the map does not say where parking is allowed
   drive:   the cruise driver of the player's car, wandering through the city
   game.js hands over what it owns in init(ctx): { W, H, dist, free, inBld, tex, props, coarse, grp, asphalt, bound }. */
(function () {
  'use strict';
  const T = THREE, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), lin = h => new T.Color(h).convertSRGBToLinear();
  const rng = a => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  let C = null, N = null, time = 0; // C: the world handed over; N: the network of its map

  /* ================= network ================= */
  const CS = 20, key = (i, j) => i * 4096 + j, turn = (a, b) => Math.acos(clamp(a.tx * b.tx + a.tz * b.tz, -1, 1)) * 57.2958;
  function network(M) {
    if (M.roam) return M.roam;
    const roads = M.roads.map((r, i) => ({ i, c: r.c, n: r.n || '', one: !!r.one, ln: r.ln || 1, w: r.w || 6, hw: (r.w || 6) / 2, p: r.p, ok: !(r.lay !== 0) && !/專用道/.test(r.n), pl: 0, pr: 0 })), seg = [], grid = new Map();
    for (const r of roads) if (r.ok && r.c >= 1 && r.c <= 3 && !/快速|地下道/.test(r.n)) { // a parking band where the lanes still fit beside it: on the right of a one-way street, on one side of a two-way one (the same side all along)
      if (r.one) { if (r.w >= 7.6) r.pr = 1; } else if (r.w >= 13) r.pl = r.pr = 1; else if (r.w >= 9) { const m = r.p.length, dx = r.p[m - 2] - r.p[0], dz = r.p[m - 1] - r.p[1]; if (dz * 0.93 - dx * 0.37 > 0) r.pl = 1; else r.pr = 1; } }
    for (const r of roads) if (r.ok) for (let i = 0; i + 3 < r.p.length; i += 2) {
      const x = r.p[i], z = r.p[i + 1], dx = r.p[i + 2] - x, dz = r.p[i + 3] - z, l = Math.hypot(dx, dz); if (l < 0.05) continue;
      const s = { r, x, z, tx: dx / l, tz: dz / l, l }, id = seg.push(s) - 1, m = r.hw + 1, q = Math.ceil(l / 8), seen = new Set();
      for (let k = 0; k <= q; k++) { const px = x + dx * k / q, pz = z + dz * k / q; for (const a of [-m, 0, m]) for (const b of [-m, 0, m]) { const g = key(Math.floor((px + a) / CS) + 2048, Math.floor((pz + b) / CS) + 2048); if (seen.has(g)) continue; seen.add(g); if (!grid.has(g)) grid.set(g, []); grid.get(g).push(id); } }
    }
    // directed edges of the streets a car can wander through: no lanes under 5 m, no campus or service roads
    const nk = new Map(), X = [], Z = [], E = [], out = [], node = (x, z) => { const k = Math.round(x * 2) + ',' + Math.round(z * 2); let i = nk.get(k); if (i === undefined) { i = X.push(x) - 1; Z.push(z); out.push([]); nk.set(k, i); } return i; };
    const inMap = (x, z) => Math.abs(x) < M.sx / 2 - 30 && Math.abs(z) < M.sz / 2 - 30;
    for (const r of roads) { if (!r.ok || r.c > 4 || r.w < 5 || /快速/.test(r.n)) continue;
      for (let i = 0; i + 3 < r.p.length; i += 2) { const a = node(r.p[i], r.p[i + 1]), b = node(r.p[i + 2], r.p[i + 3]); if (a === b || !inMap(X[a], Z[a]) || !inMap(X[b], Z[b])) continue;
        const dx = X[b] - X[a], dz = Z[b] - Z[a], l = Math.hypot(dx, dz); for (const s of r.one ? [1] : [1, -1]) { const e = { id: E.length, r, s, a: s > 0 ? a : b, b: s > 0 ? b : a, l, tx: dx / l * s, tz: dz / l * s, on: false }; E.push(e); out[e.a].push(e); } } }
    const nx = E.map(e => out[e.b].filter(f => f.b !== e.a && turn(e, f) < 125)), pv = E.map(() => []); nx.forEach((l, i) => l.forEach(f => pv[f.id].push(E[i])));
    const reach = (s, adj) => { const seen = new Uint8Array(E.length), st = [s]; seen[s.id] = 1; while (st.length) for (const f of adj[st.pop().id]) if (!seen[f.id]) { seen[f.id] = 1; st.push(f); } return seen; };
    let best = null, bn = 0; const big = E.filter(e => e.r.c <= 2); // the largest part where every street can be reached from every other
    for (let t = 0; t < 6 && big.length; t++) { const s = big[Math.floor(big.length * (t + 0.5) / 6)], f = reach(s, nx), b = reach(s, pv); let n = 0; for (let i = 0; i < f.length; i++) n += f[i] & b[i]; if (n > bn) { bn = n; best = f.map((v, i) => v & b[i]); } }
    for (const e of E) e.on = !!best[e.id]; const next = nx.map(l => l.filter(f => f.on)), live = E.filter(e => e.on);
    const eg = new Map(); for (const e of live) for (let k = 0, q = Math.ceil(e.l / 40); k <= q; k++) { const g = key(Math.floor((X[e.a] + e.tx * e.l * k / q) / 60) + 2048, Math.floor((Z[e.a] + e.tz * e.l * k / q) / 60) + 2048); if (!eg.has(g)) eg.set(g, new Set()); eg.get(g).add(e); }
    // signalised junctions: the signal nodes of one junction in one group, two phases by direction of travel
    const J = [], sig = (M.env ? M.env.signals : []); for (const s of sig) { let j = J.find(o => Math.hypot(o.x - s.x, o.z - s.z) < 32); if (!j) J.push(j = { x: s.x, z: s.z, p: [], R: 0, ax: 1, az: 0, t0: 0 }); j.p.push(s); j.x = j.p.reduce((a, b) => a + b.x, 0) / j.p.length; j.z = j.p.reduce((a, b) => a + b.z, 0) / j.p.length; }
    const net = M.roam = { M, roads, seg, grid, X, Z, E, live, next, eg, J, jg: new Map() }; corners(net);
    J.forEach((j, i) => { j.i = i; let w = 0, m = 0; for (const s of near(net, j.x, j.z)) { const [d] = off(s, j.x, j.z); if (d < 22 && s.r.c <= 4 && s.r.w > w) { w = s.r.w; j.ax = s.tx; j.az = s.tz; } if (d < 14) m = Math.max(m, s.r.hw); }
      j.R = clamp(Math.max(...j.p.map(s => Math.hypot(s.x - j.x, s.z - j.z))) + m + 2, 9, 34); j.t0 = (i * 7.3) % PH; const g = key(Math.floor(j.x / 100) + 2048, Math.floor(j.z / 100) + 2048); if (!net.jg.has(g)) net.jg.set(g, []); net.jg.get(g).push(j); });
    return net;
  }
  // rounded kerbs: where two streets meet, the corner between their edges is road up to an arc
  function corners(net) {
    const at = new Map(), k = (x, z) => Math.round(x * 2) + ',' + Math.round(z * 2), F = net.fil = new Map(); net.filL = [];
    for (const r of net.roads) if (r.ok && r.c <= 5 && r.w >= 4) for (let i = 0; i < r.p.length; i += 2) { const q = k(r.p[i], r.p[i + 1]); if (!at.has(q)) at.set(q, []); for (const d of [-2, 2]) if (i + d >= 0 && i + d < r.p.length) { const dx = r.p[i + d] - r.p[i], dz = r.p[i + d + 1] - r.p[i + 1], l = Math.hypot(dx, dz); if (l > 0.5) at.get(q).push({ x: r.p[i], z: r.p[i + 1], ux: dx / l, uz: dz / l, a: Math.atan2(dz, dx), r, l }); } }
    for (const A of at.values()) { if (A.length < 3) continue; A.sort((a, b) => a.a - b.a);
      for (let i = 0; i < A.length; i++) { const u = A[i], v = A[(i + 1) % A.length]; let g = v.a - u.a; if (g <= 0) g += 6.28319; if (u.r === v.r && A.length < 3 || g < 0.7 || g > 2.3) continue;
        const s = Math.sin(g), a = (v.r.hw + u.r.hw * Math.cos(g)) / s, x = u.x + u.ux * a - u.uz * u.r.hw, z = u.z + u.uz * a + u.ux * u.r.hw, R = u.r.c <= 3 && v.r.c <= 3 ? 7 : 4.5, t = Math.min(R / Math.tan(g / 2), 12), rr = t * Math.tan(g / 2), bl = Math.hypot(u.ux + v.ux, u.uz + v.uz), bx = (u.ux + v.ux) / bl, bz = (u.uz + v.uz) / bl, h = rr / Math.sin(g / 2);
        const f = { x, z, bx, bz, cx: x + bx * h, cz: z + bz * h, R: rr, t, ux: u.ux, uz: u.uz, vx: v.ux, vz: v.uz, m: t * Math.cos(g / 2), c: Math.min(u.r.c, v.r.c) }; net.filL.push(f);
        for (let p = -1; p <= 1; p++) for (let q = -1; q <= 1; q++) { const gk = key(Math.floor((x + bx * 3 + p * 8) / CS) + 2048, Math.floor((z + bz * 3 + q * 8) / CS) + 2048); if (!F.has(gk)) F.set(gk, []); if (!F.get(gk).includes(f)) F.get(gk).push(f); } } }
  }
  function inCorner(x, z, m = 0) { const l = N.fil.get(key(Math.floor(x / CS) + 2048, Math.floor(z / CS) + 2048)); if (l) for (const f of l) { const dx = x - f.x, dz = z - f.z, b = dx * f.bx + dz * f.bz; if (b < -0.6 || b > f.m) continue; if (dx * -f.uz + dz * f.ux < -0.6 || dx * f.vz - dz * f.vx < -0.6) continue; if (Math.hypot(x - f.cx, z - f.cz) > f.R + m) return true; } return false; }
  const near = (n, x, z) => { const l = n.grid.get(key(Math.floor(x / CS) + 2048, Math.floor(z / CS) + 2048)); return l ? l.map(i => n.seg[i]) : []; };
  const off = (s, x, z) => { const f = clamp((x - s.x) * s.tx + (z - s.z) * s.tz, 0, s.l), dx = x - s.x - s.tx * f, dz = z - s.z - s.tz * f; return [Math.hypot(dx, dz), f]; };
  const onLoop = (x, z, m) => C.edge(x, z) < m; // the finely dressed streets around the starting point keep their own markings
  // on a carriageway, at least m metres inside its edge (m < 0: or that close to it)
  function onRoad(x, z, m = 0) { if (onLoop(x, z, -m)) return true; const l = N.grid.get(key(Math.floor(x / CS) + 2048, Math.floor(z / CS) + 2048)); if (l) for (const i of l) { const s = N.seg[i]; if (off(s, x, z)[0] < s.r.hw - m) return true; } return inCorner(x, z, m); }
  // the street under the car: the one it is on and runs along, if several cross here
  function street(x, z, hx, hz) { let b = null, bs = 1e9; for (const s of near(N, x, z)) { const [d] = off(s, x, z); if (d > s.r.hw + 5) continue; const v = Math.max(0, d - s.r.hw) * 3 + d * 0.15 + (1 - Math.abs(s.tx * hx + s.tz * hz)) * 9 + (s.r.n ? 0 : 4); if (v < bs) { bs = v; b = s; } } return b; }
  const CORNER = { tx: 0, tz: 0, r: { hw: 0 } };
  // another carriageway at this point: crossing ours, or alongside and overlapping
  function crossed(x, z, r, tx, tz, m) { const l = N.grid.get(key(Math.floor(x / CS) + 2048, Math.floor(z / CS) + 2048)); if (!l) return null; for (const i of l) { const s = N.seg[i]; if (s.r === r) continue; const f = (x - s.x) * s.tx + (z - s.z) * s.tz; if (f < -1 || f > s.l + 1 || s.r.c > 5) continue; const d = Math.abs((x - s.x) * s.tz - (z - s.z) * s.tx); if (d < s.r.hw + m) return s; } return inCorner(x, z, -m) ? CORNER : null; }
  function junctions(x, z, R) { const o = [], q = Math.ceil(R / 100), a = Math.floor(x / 100) + 2048, b = Math.floor(z / 100) + 2048; for (let i = -q; i <= q; i++) for (let j = -q; j <= q; j++) for (const g of N.jg.get(key(a + i, b + j)) || []) if (Math.hypot(g.x - x, g.z - z) < R) o.push(g); return o; }

  /* ================= traffic lights ================= */
  const PH = 40; // seconds: 16 green, 3 yellow, 1 all red for one direction, then the same for the other
  function light(j, tx, tz) { const t = (time + j.t0) % PH, a = Math.abs(tx * j.ax + tz * j.az) > 0.707, u = a ? t : (t + PH / 2) % PH; return u < 16 ? 2 : u < 19 ? 1 : 0; } // 2 green, 1 yellow, 0 red

  /* ================= routes ================= */
  const CLASS_V = [14, 14, 13, 11.5, 8];
  function choose(e, trail, rnd) { const L = N.next[e.id]; let sum = 0; const w = L.map(f => { const a = turn(e, f); let k = [3, 3, 3, 1.8, 0.25][f.r.c] * (a < 35 ? 4 : 1) * (f.r.n && f.r.n === e.r.n ? 1.6 : 1); if (trail.seen) k /= 1 + 3 * (trail.seen.get(f.id) || 0);
      let run = 0; for (let i = trail.length - 1; i >= 0 && run < 45; i--) { if (turn(trail[i], f) > 125) { k *= 0.02; break; } run += trail[i].l; } sum += k; return k; }); // no U-turns through the gap of a divided road
    let v = rnd() * sum; for (let i = 0; i < L.length; i++) if ((v -= w[i]) <= 0) return L[i]; return L[0]; }
  const PW = 2.3; // width of the parking band
  const lane = (r, k, s = 1) => { if (r.pl || r.pr) { const lo = -r.hw + r.pr * PW, hi = r.hw - r.pl * PW; if (r.one) { const m = clamp(Math.floor((hi - lo) / 2.6), 1, Math.max(1, r.ln)), lw = (hi - lo) / m; return -s * (lo + (Math.min(k, m - 1) + 0.5) * lw); } const m = clamp(Math.floor((hi - lo) / 2 / 2.7), 1, Math.max(1, Math.round(r.ln / 2))), lw = (hi - lo) / 2 / m; return clamp(m - 0.5 - k, 0.5, m) * lw - s * (lo + hi) / 2; }
    if (r.one) { const m = clamp(Math.floor(r.w / 2.7), 1, Math.max(1, r.ln)), lw = (r.w - (r.w >= 11 ? 1.6 : 0)) / m; return clamp((m - 1) / 2 - k, -(m - 1) / 2, (m - 1) / 2) * lw; } const m = clamp(Math.floor((r.hw - (r.w >= 11 ? 1.6 : 0)) / 2.7), 1, Math.max(1, Math.round(r.ln / 2))), lw = (r.hw - (r.w >= 11 ? 1.6 : 0)) / m; return clamp(m - 0.5 - k, 0.5, m) * lw; }; // metres to the right of the centre, k lanes in from the kerb
  // the driven line along edges: offset lines meet at the corners, short crossing pieces drop out, corners are rounded
  function line(edges, k, bare) { // bare: the line alone, without the places to stop
    const P = [], push = (x, z) => { const l = P[P.length - 1]; if (!l || Math.hypot(l[0] - x, l[1] - z) > 0.4) P.push([x, z]); };
    const G = []; for (const e of edges) { const o = lane(e.r, k, e.s), last = G[G.length - 1]; if (last && last.r === e.r && last.tx * e.tx + last.tz * e.tz > 0.99999) { last.bx = N.X[e.b] - e.tz * o; last.bz = N.Z[e.b] + e.tx * o; last.l += e.l; continue; }
      G.push({ r: e.r, tx: e.tx, tz: e.tz, l: e.l, ax: N.X[e.a] - e.tz * o, az: N.Z[e.a] + e.tx * o, bx: N.X[e.b] - e.tz * o, bz: N.Z[e.b] + e.tx * o }); }
    const Q = G.filter((g, i) => !(g.l < 16 && i && i + 1 < G.length && G[i - 1].tx * G[i + 1].tx + G[i - 1].tz * G[i + 1].tz < 0.985 && G[i - 1].l > 5)); // the piece between two carriageways: the turn is one curve
    push(Q[0].ax, Q[0].az);
    for (let i = 0; i + 1 < Q.length; i++) { const a = Q[i], b = Q[i + 1], cr = a.tx * b.tz - a.tz * b.tx;
      if (Math.abs(cr) > 0.26) { const t = ((b.ax - a.bx) * b.tz - (b.az - a.bz) * b.tx) / cr; if (t > -Math.min(a.l * 0.8, 26) && t < 30) { push(a.bx + a.tx * t, a.bz + a.tz * t); continue; } }
      const blend = Math.min(9, a.l / 3), bl2 = Math.min(9, b.l / 3); push(a.bx - a.tx * blend, a.bz - a.tz * blend); push(b.ax + b.tx * bl2, b.az + b.tz * bl2); }
    const z = Q[Q.length - 1]; push(z.bx, z.bz);
    const D = [], st = 1.5; for (let i = 0; i + 1 < P.length; i++) { const l = Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]), m = Math.max(1, Math.round(l / st)); for (let q = 0; q < m; q++) D.push([P[i][0] + (P[i + 1][0] - P[i][0]) * q / m, P[i][1] + (P[i + 1][1] - P[i][1]) * q / m]); } D.push(P[P.length - 1]);
    let x = D.map(p => p[0]), y = D.map(p => p[1]); const n = D.length;
    for (let pass = 0; pass < 3; pass++) for (const A of [0, 1]) { const v = A ? y : x, o = v.slice(); for (let i = 1; i < n - 1; i++) { const m = Math.min(4, i, n - 1 - i); let s = 0; for (let q = -m; q <= m; q++) s += o[i + q]; v[i] = s / (2 * m + 1); } }
    for (let pass = 0; pass < 2; pass++) { let any = false; for (let i = 1; i < n - 1; i++) if (!onRoad(x[i], y[i], -0.7) && onRoad(D[i][0], D[i][1], -0.7)) { x[i] += (D[i][0] - x[i]) * 0.6; y[i] += (D[i][1] - y[i]) * 0.6; any = true; } if (!any) break; for (const v of [x, y]) { const o = v.slice(); for (let i = 1; i < n - 1; i++) v[i] = (o[i - 1] + o[i] + o[i + 1]) / 3; } } // a rounded corner must not cut over the pavement
    const S = new Float32Array(n), K = new Float32Array(n); for (let i = 1; i < n; i++) S[i] = S[i - 1] + Math.hypot(x[i] - x[i - 1], y[i] - y[i - 1]);
    for (let i = 3; i < n - 3; i++) { const a = Math.atan2(y[i] - y[i - 3], x[i] - x[i - 3]), b = Math.atan2(y[i + 3] - y[i], x[i + 3] - x[i]); let d = b - a; d = Math.atan2(Math.sin(d), Math.cos(d)); K[i] = Math.abs(d) / Math.max(1, (S[i + 3] - S[i - 3]) / 2); }
    if (bare) return { x, z: y, n };
    // where to wait at the lights: before the first zebra of the junction, else before the junction itself
    const stops = []; const js = new Set(); for (let i = 0; i < n; i += 8) for (const j of junctions(x[i], y[i], 70)) js.add(j);
    for (const j of js) { let a = -1, h = 0; for (let i = 0; i < n; i++) { const d = Math.hypot(x[i] - j.x, y[i] - j.z); if (d < j.R) { a = i; break; } } if (a < 1) continue;
      let min = 1e9; for (let i = a; i < n && S[i] - S[a] < 80; i++) min = Math.min(min, Math.hypot(x[i] - j.x, y[i] - j.z)); if (min > j.R * 0.8) continue;
      let s = S[a]; for (const [cx, cz] of zebras(j)) for (let i = a; i > 0 && S[a] - S[i] < 16; i--) if (Math.hypot(x[i] - cx, y[i] - cz) < 4 + lanePad(x[i], y[i])) { s = Math.min(s, S[i]); } h = Math.max(1, a - 6); const l = Math.hypot(x[a] - x[h - 1], y[a] - y[h - 1]) || 1; stops.push({ j, s: s - 6.2, tx: (x[a] - x[h - 1]) / l, tz: (y[a] - y[h - 1]) / l }); }
    stops.sort((a, b) => a.s - b.s); return { x, z: y, S, K, n, L: S[n - 1], stops, edges };
  }
  const lanePad = () => 0;
  function zebras(j) { if (j.zb) return j.zb; j.zb = []; for (const z of N.zebra || []) if (Math.hypot(z.x - j.x, z.z - j.z) < j.R + 18) for (let t = -z.hw; t <= z.hw; t += 2.5) j.zb.push([z.x + z.tz * t, z.z - z.tx * t]); return j.zb; }
  // a driver's route: edges added ahead as it goes
  function route(e, k, rnd, seen) { const R = { list: [e], k, rnd, seen, s: 0, i: 0, P: null }; grow(R); return R; }
  function grow(R) { // drop what lies well behind, add ahead, rebuild the line (the same line where nothing changed)
    let shift = 0, back = 0; if (R.P) { let s = 0, cut = 0; const L = R.list; for (let i = 0; i < L.length - 2; i++) { s += L[i].l; if (s < R.s - 70) { cut = i + 1; back = s; } else break; } back = Math.max(0, R.s - back); if (cut) { R.list = L.slice(cut); shift = cut; } }
    let len = 0; for (const e of R.list) len += e.l; const want = back + 380; /* counted from the car, or a long edge behind it leaves nothing ahead */ const tr = R.list.slice(-12); tr.seen = R.seen;
    while (len < want || R.list.length < 4) { const f = choose(R.list[R.list.length - 1], tr, R.rnd); if (!f) break; R.list.push(f); tr.push(f); if (R.seen) R.seen.set(f.id, (R.seen.get(f.id) || 0) + 1); len += f.l; }
    const old = R.P, ox = old ? at(old, R.s) : null; R.P = line(R.list, R.k); if (ox) { let b = 0, bd = 1e9; for (let i = 0; i < R.P.n; i++) { const d = (R.P.x[i] - ox.x) ** 2 + (R.P.z[i] - ox.z) ** 2 + (R.P.S[i] > R.s + 60 ? 1e4 : 0); if (d < bd) { bd = d; b = i; } } R.s = clamp(R.P.S[b] + (ox.x - R.P.x[b]) * ox.tx + (ox.z - R.P.z[b]) * ox.tz, 0, R.P.L); R.i = Math.max(0, b - 1); } return shift;
  }
  const A = { x: 0, z: 0, tx: 1, tz: 0, i: 0 };
  function at(P, s, i = 0, o = A) { while (i + 2 < P.n && P.S[i + 1] < s) i++; while (i > 0 && P.S[i] > s) i--; const l = P.S[i + 1] - P.S[i] || 1, f = clamp((s - P.S[i]) / l, 0, 1); o.x = P.x[i] + (P.x[i + 1] - P.x[i]) * f; o.z = P.z[i] + (P.z[i + 1] - P.z[i]) * f; const a = Math.max(0, i - 1), b = Math.min(P.n - 1, i + 2), m = Math.hypot(P.x[b] - P.x[a], P.z[b] - P.z[a]) || 1; o.tx = (P.x[b] - P.x[a]) / m; o.tz = (P.z[b] - P.z[a]) / m; o.i = i; return o; }
  // speed for the road ahead: bends, then lights that are not green
  function pace(P, s, i, vMax, v, ay) { let u = vMax; for (let q = i; q < P.n && P.S[q] - s < 60; q += 2) { const c = Math.sqrt(ay / Math.max(P.K[q], 1e-4)); if (c < u) u = Math.min(u, Math.sqrt(c * c + 2 * 1.5 * Math.max(0, P.S[q] - s - 2))); }
    for (const t of P.stops) { const d = t.s - s; if (d < -3) continue; if (d > 90) break; const l = light(t.j, t.tx, t.tz); if (l === 2 || l === 1 && d < v * v / 5) continue; u = Math.min(u, Math.sqrt(Math.max(0, 2 * 1.6 * (d - 0.8)))); break; } return u; }
  function nearestEdge(x, z, hx, hz, R = 90) { let b = null, bs = 1e9; const q = Math.ceil(R / 60), a = Math.floor(x / 60) + 2048, c = Math.floor(z / 60) + 2048; for (let i = -q; i <= q; i++) for (let j = -q; j <= q; j++) for (const e of N.eg.get(key(a + i, c + j)) || []) { const f = clamp((x - N.X[e.a]) * e.tx + (z - N.Z[e.a]) * e.tz, 0, e.l), o = lane(e.r, 0, e.s), d = Math.hypot(x - N.X[e.a] - e.tx * f + e.tz * o, z - N.Z[e.a] - e.tz * f - e.tx * o), s = d + (1 - (e.tx * hx + e.tz * hz)) * 14; if (s < bs) { bs = s; b = e; } } return b || R < 500 && nearestEdge(x, z, hx, hz, R * 2) || N.live[0]; }

  /* ================= the player's cruise driver ================= */
  const D = { jam: 0, held: 0, R: null, off: 0, delta: 0, stuck: 0, seen: null };
  function join(c) { const hx = Math.cos(c.psi), hz = -Math.sin(c.psi), e = nearestEdge(c.x, c.z, hx, hz); D.seen = D.seen || new Map(); D.R = route(e, 0, Math.random, D.seen); const P = D.R.P; let b = 0, bd = 1e9; for (let i = 0; i < P.n && P.S[i] < e.l + 30; i++) { const d = (P.x[i] - c.x) ** 2 + (P.z[i] - c.z) ** 2; if (d < bd) { bd = d; b = i; } } D.R.s = P.S[b]; D.R.i = b; const p = at(P, D.R.s, b); D.off = (c.x - p.x) * p.tz - (c.z - p.z) * p.tx; D.delta = c.delta || 0; }
  function drive(c, sp, dt, vMax, Fmax, again) {
    if (!D.R) join(c); const R = D.R, v = Math.max(0, c.vx); let P = R.P;
    { let b = R.i, bd = 1e9; for (let i = Math.max(0, R.i - 6); i < Math.min(P.n, R.i + 30); i++) { const d = (P.x[i] - c.x) ** 2 + (P.z[i] - c.z) ** 2; if (d < bd) { bd = d; b = i; } } R.i = b; R.s = P.S[b]; if (!(bd <= 14 * 14)) { if (again) { D.R = null; return { thr: 0, brk: 0.35, delta: 0, lost: true, vt: 0, wait: false }; } join(c); return drive(c, sp, dt, vMax, Fmax, true); } }
    if (P.L - R.s < 220) { grow(R); P = R.P; }
    D.off -= clamp(D.off, -1.2 * dt, 1.2 * dt); const Ld = 2.6 + 0.42 * v, p = at(P, R.s + Ld, R.i), tx = p.x + p.tz * D.off - c.x, tz = p.z - p.tx * D.off - c.z, cp = Math.cos(c.psi), sn = Math.sin(c.psi), lon = tx * cp - tz * sn, lat = -tx * sn - tz * cp, r2 = Math.max(4, tx * tx + tz * tz);
    D.delta += clamp(clamp(Math.atan(2 * sp.L * lat / r2), -0.55, 0.55) - D.delta, -1.8 * dt, 1.8 * dt);
    let vt = pace(P, R.s, R.i, vMax, v, 2.1); const far = Math.hypot(P.x[R.i] - c.x, P.z[R.i] - c.z) - Math.abs(D.off); if (far > 1) vt = Math.min(vt, 4); const g = gap(P, R.s, R.i, c.x, c.z, cp, -sn, v, null, 45, D.jam > 5); if (g < 45) vt = Math.min(vt, D.jam > 5 && blk < 0.8 ? (g > 0.9 ? 2 : 0) : Math.sqrt(Math.max(0, 2 * 1.9 * (g - 3)))); D.jam = g < 6 && v < 2.2 && blk < 0.8 ? D.jam + dt : 0; D.held = v > 3 || redAhead(P, R.s) ? 0 : g < 6 && v < 0.6 ? D.held + dt : D.held; if ((D.jam > 12 || D.held > 16) && blkO) { blkO.on = false; blkO.wait = 2; D.jam = 0; D.held = 9; }
    D.why = [+vt.toFixed(1), +g.toFixed(1), +blk.toFixed(2), +D.jam.toFixed(0), +pace(P, R.s, R.i, vMax, v, 2.3).toFixed(1)]; const acc = clamp((vt - v) * (vt < v ? 2.2 : 0.9), -4.6, 1.7), F = sp.m * (acc + 9.81 * clamp(c.grade || 0, -0.25, 0.25)) + c.drag + sp.m * 9.81 * 0.012 + 300, hold = vt < 0.4 && v < 0.8;
    D.stuck = v < 0.6 && vt > 2 ? D.stuck + dt : 0; const lost = D.stuck > 5 || lon < -2; if (lost) { D.R = null; D.stuck = 0; }
    return { thr: hold ? 0 : F > 0 ? clamp(F / Fmax, 0, 0.85) : 0, brk: hold ? 0.35 : F < -200 ? clamp(-F / sp.maxBrake, 0, 0.7) : 0, delta: D.delta, lost, vt, wait: hold };
  }
  // a place on the street for the car: in lane, facing along it
  function spot(x, z, hx, hz) { const e = nearestEdge(x, z, hx, hz), P = line([e, ...(N.next[e.id].slice(0, 1))], 0); let b = 0, bd = 1e9; for (let i = 0; i < P.n; i++) { const d = (P.x[i] - x) ** 2 + (P.z[i] - z) ** 2; if (d < bd) { bd = d; b = i; } } const p = at(P, P.S[b], b, {}); D.R = null; return { x: p.x, z: p.z, psi: Math.atan2(-p.tz, p.tx) }; }

  /* ================= other traffic ================= */
  const TR = { cars: [], im: null, rnd: rng(20261228), me: { x: 0, z: 0, hx: 1, hz: 0, v: 0 } };
  // clear road along a car's own route, metres from its nose: cars standing or driving there now, and cars about to cross it
  const near2 = []; let blk = 1, blkO = null;
  function gap(P, s, i, x, z, hx, hz, v, self, R, soft) {
    near2.length = 0; blk = 1; const add = (ox, oz, tx, tz, ov, me, o) => { const dx = ox - x, dz = oz - z, d2 = dx * dx + dz * dz; if (d2 > (R + 6) * (R + 6) || dx * hx + dz * hz < (me ? -2 : 0.5) && d2 > 9) return; if (dx * hx + dz * hz < 0.3) return; near2.push([ox, oz, tx, tz, ov, me, o]); };
    for (const o of TR.cars) if (o !== self && o.on) add(o.x, o.z, o.tx, o.tz, o.v, false, o); if (self) add(TR.me.x, TR.me.z, TR.me.hx, TR.me.hz, TR.me.v, true, null); if (!near2.length) return R;
    for (let q = i; q < P.n && P.S[q] - s < R; q++) { const f = P.S[q] - s; if (f < 0.5) continue; const px = P.x[q], pz = P.z[q], a = Math.min(P.n - 1, q + 1), l = Math.hypot(P.x[a] - P.x[q - 1 < 0 ? 0 : q - 1], P.z[a] - P.z[q - 1 < 0 ? 0 : q - 1]) || 1, ux = (P.x[a] - P.x[Math.max(0, q - 1)]) / l, uz = (P.z[a] - P.z[Math.max(0, q - 1)]) / l;
      for (const [ox, oz, tx, tz, ov, me, o] of near2) { const al = Math.abs(ux * tx + uz * tz), hl = al * 2.3 + (1 - al) * 1, hwid = soft ? 1.85 : (self ? 1.95 : 2.15) * al + (1 - al) * 3.45, dx = ox - px, dz = oz - pz; if (Math.abs(dx * ux + dz * uz) < 1 && Math.abs(-dx * uz + dz * ux) < hwid) { blk = ux * tx + uz * tz; blkO = o; if (soft && blk > 0.8) return Math.max(0, f - 4.5); return Math.max(0, f - 2.2 - (soft ? al * 2.3 + (1 - al) * 0.2 : hl)); }
        if (self && !soft && ov > 1 && al < 0.8 && f > 3.5 && f < 26) { if (!me && (o.idx | 0) > (self.idx | 0)) continue; const t = Math.min(3, f / Math.max(2, v)); for (const u of [t * 0.6, t, t + 0.8]) if (Math.hypot(ox + tx * ov * u - px, oz + tz * ov * u - pz) < 3) { blk = 0; return Math.max(0, f - 5.5); } } } }
    if (!soft) for (const [ox, oz, tx, tz, ov, me, o] of near2) { const al = hx * tx + hz * tz, dx = ox - x, dz = oz - z, ahead = dx * hx + dz * hz; if (al < 0.3 || ov < 0.4 || ahead < 0.4 || Math.abs(-dx * hz + dz * hx) < 1.7) continue; const Q = me ? D.R : o.R; let a = i, b = Q ? Q.i : 0;
      for (let t = 0.3; t < 3; t += 0.3) { const p = at(P, s + Math.max(v, 2) * t, a, A1); a = p.i; let ux = ox + tx * ov * t, uz = oz + tz * ov * t; if (Q) { const u = at(Q.P, Q.s + ov * t, b, A2); b = u.i; ux = u.x; uz = u.z; } const fx = ux - p.x, fz = uz - p.z; if (Math.abs(fx * p.tx + fz * p.tz) < 4.8 && Math.abs(-fx * p.tz + fz * p.tx) < 2.0) { blk = al; blkO = o; return Math.max(0, Math.max(v, 2) * t + ahead * 0.5 - 4); } } }
    return R;
  }
  const A1 = {}, A2 = {};
  const redAhead = (P, s) => P.stops.some(t => t.s - s > -3 && t.s - s < 90 && light(t.j, t.tx, t.tz) !== 2);
  function traffic(dt, grp) {
    if (!window.TGPLife) return; const K = TGPLife.carKit(), cap = C.coarse ? 12 : 34, m = TR.me, FAR = C.coarse ? 220 : 330;
    if (!TR.im || TR.grp !== grp) { TR.grp = grp; TR.cars = []; TR.im = {}; for (const t of ['taxi', 'sedan', 'van']) TR.im[t] = ['paint', 'glass', 'trim', 'lamp'].map(k => { const im = new T.InstancedMesh(K[t][k], K.M[k], cap); im.count = 0; im.frustumCulled = false; im.userData.keep = im.userData.life = true; im.castShadow = k === 'paint' || k === 'glass'; im.receiveShadow = true; if (k === 'paint') im.instanceColor = new T.InstancedBufferAttribute(new Float32Array(cap * 3), 3); grp.add(im); return im; }); }
    while (TR.cars.length < cap) TR.cars.push({ idx: TR.cars.length, on: false, wait: TR.cars.length * 0.05 }); const r = TR.rnd;
    for (const o of TR.cars) {
      if (!o.on) { if ((o.wait -= dt) > 0) continue; o.wait = 0.4; const first = time < 3, a = r() * 6.283, d = (first ? 35 : FAR * 0.55) + r() * (FAR * (first ? 0.6 : 0.3)), l = N.eg.get(key(Math.floor((m.x + Math.cos(a) * d) / 60) + 2048, Math.floor((m.z + Math.sin(a) * d) / 60) + 2048)); if (!l) continue;
        const E = [...l].filter(e => e.r.c <= 3 || r() < 0.25); if (!E.length) continue; const e = E[Math.floor(r() * E.length)]; o.R = route(e, r() < 0.55 ? 0 : 1, r, null); o.R.s = Math.min(e.l, 60) * r(); o.R.i = 0; const p = at(o.R.P, o.R.s, 0); if (Math.hypot(p.x - m.x, p.z - m.z) < 28 || TR.cars.some(q => q.on && Math.hypot(q.x - p.x, q.z - p.z) < 9)) continue;
        const g = r(); o.type = g < 0.28 ? 'taxi' : g < 0.86 ? 'sedan' : 'van'; o.col = lin(o.type === 'taxi' ? 0xf2b705 : o.type === 'van' ? 0xe9eaec : [0xe8e9ea, 0xb4b8bc, 0x2a2c30, 0x5a5f66, 0x7a1f22, 0x24395e, 0xd9d6cf][Math.floor(r() * 7)]); Object.assign(o, { on: true, x: p.x, z: p.z, tx: p.tx, tz: p.tz, v: CLASS_V[e.r.c] * 0.6, f: 0.85 + r() * 0.25, jam: 0 }); }
      if (o.kin) { o.stop = true; if (Math.hypot(o.x - m.x, o.z - m.z) > FAR) { o.on = false; o.wait = r(); } continue; } // hit: kinStep moves it until it drives on
      const R = o.R; if (R.P.L - R.s < 120) grow(R); const P = R.P; let q = R.i; let cls = 3; { let s = 0; for (const e of R.list) { s += e.l; if (s > R.s) { cls = e.r.c; break; } } }
      let vt = pace(P, R.s, q, CLASS_V[cls] * o.f, o.v, 2.2); { const soft = o.jam > 4 + o.idx % 5, g = gap(P, R.s, q, o.x, o.z, o.tx, o.tz, o.v, o, 36, soft); if (g < 36) vt = Math.min(vt, soft && blk < 0.8 ? (g > 0.9 ? 2.2 : 0) : Math.sqrt(Math.max(0, 2 * 2 * (g - 2.4)))); if (g < 6 && o.v < 2.4 && blk < 0.8) { o.jam += dt; if (o.jam > 14) { o.on = false; o.wait = 1; } } else o.jam = 0; o.still = o.v < 0.4 ? (o.still || 0) + dt : 0; if (o.still > 34) { o.on = false; o.wait = 1; o.still = 0; } } // a knot nobody can undo: the car that waited longest leaves
      o.v = Math.max(0, o.v + clamp(vt - o.v, -5 * dt, 1.8 * dt)); R.s += o.v * dt; const p = at(P, R.s, q); R.i = p.i; o.x = p.x; o.z = p.z; o.tx = p.tx; o.tz = p.tz; o.stop = vt < o.v - 0.2 || o.v < 0.3; o.why = [vt, blk, blkO ? blkO.idx : -1];
      if (o.ek > 0) { o.ek = Math.max(0, o.ek - o.v * dt / 9); const f = o.ek * o.ek * (3 - 2 * o.ek), a = o.oa * f, ca = Math.cos(a), sa = Math.sin(a), tx = o.tx; o.x += o.ox * f; o.z += o.oz * f; o.tx = tx * ca + o.tz * sa; o.tz = o.tz * ca - tx * sa; } // back into its lane from where the hit left it
      if (Math.hypot(o.x - m.x, o.z - m.z) > FAR) { o.on = false; o.wait = r(); }
    }
    const n = { taxi: 0, sedan: 0, van: 0 }; for (const o of TR.cars) if (o.on) { const im = TR.im[o.type], i = n[o.type]++; ps.set(o.x, C.H(o.x, o.z) + 0.05, o.z); q4.setFromAxisAngle(UP, Math.atan2(o.tx, o.tz)); if (o.wp || o.wr) tilt(o); sc.set(1, 1, 1); m4.compose(ps, q4, sc); im.forEach(x => x.setMatrixAt(i, m4)); im[0].setColorAt(i, o.col); }
    for (const t in n) TR.im[t].forEach((im, i) => { im.count = n[t]; im.instanceMatrix.needsUpdate = true; if (!i) im.instanceColor.needsUpdate = true; });
  }
  const m4 = new T.Matrix4(), q4 = new T.Quaternion(), ps = new T.Vector3(), sc = new T.Vector3(1, 1, 1), UP = new T.Vector3(0, 1, 0), q5 = new T.Quaternion(), e5 = new T.Euler();
  const tilt = o => { ps.y += Math.abs(o.wr) * 0.8 + Math.abs(o.wp) * 1.2; q4.multiply(q5.setFromEuler(e5.set(o.wp, 0, o.wr))); }; // a body rocking on its springs after a hit, its wheels kept out of the road

  /* ================= parked cars ================= */
  // Bays of one block: { x, z, tx, tz (the way the car faces), o: its car or null }. Never within 11 m of a street that crosses, a zebra
  // or a junction with lights, never over a side street, and on the finely dressed streets only where their kerb is where the map has it.
  const BL = 5.7, KIND = [['sedan', 0.46], ['suv', 0.86], ['van', 0.94], ['taxi', 1]], PAINT = [0xe8e9ea, 0xe8e9ea, 0xdcdcd8, 0xb4b8bc, 0xa3a8ad, 0x6b7076, 0x4a4e53, 0x1b1d20, 0x1b1d20, 0x24262a, 0x24395e, 0x6d1b20, 0x8b8272].map(lin);
  const PK = { near: [], im: null, grp: null, x: 1e9, z: 1e9, t: 0, moved: [] };
  function bays(k) {
    const all = N.bays || (N.bays = new Map()); if (all.has(k)) return all.get(k); const out = []; all.set(k, out); const S = samples(), bi = Math.floor(k / 4096) - 2048, bj = k % 4096 - 2048;
    for (const run of S.runs.get(k) || []) { const R = run.r; if (!R.pl && !R.pr) continue; let a = run.a, e = run.e; while (a > 0 && S.r[a - 1] === R.i) a--; while (e + 1 < S.r.length && S.r[e + 1] === R.i) e++;
      const pos = s => { let l = a, h = e; while (h - l > 1) { const m = (l + h) >> 1; S.s[m] <= s ? l = m : h = m; } const f = (s - S.s[l]) / (S.s[h] - S.s[l] || 1); return [S.x[l] + (S.x[h] - S.x[l]) * f, S.z[l] + (S.z[h] - S.z[l]) * f, S.tx[l], S.tz[l]]; }; // runs on straight past the ends of the way
      for (const sd of [1, -1]) { if (!(sd > 0 ? R.pl : R.pr)) continue; const g = rng(R.i * 31 + sd + 5), face = R.one ? 1 : -sd; let zone = 0, on = false, prev = null; // sd 1: the left of the way
        for (let s = S.s[a] + 1 + BL / 2; s < S.s[e] - BL / 2; s += BL) { if ((zone -= BL) <= 0) { on = g() < (R.c === 1 ? 0.5 : R.c === 2 ? 0.62 : 0.8); zone = on ? 25 + g() * 70 : 12 + g() * 30; } const u = [g(), g(), g(), g(), g(), g()]; if (!on) { prev = null; continue; }
          const [cx, cz, tx, tz] = pos(s); if (Math.floor(cx / BLOCK) !== bi || Math.floor(cz / BLOCK) !== bj) { prev = null; continue; } const t0 = sd * (R.hw - PW / 2), at3 = (q, t) => { const p = pos(s + q); return [p[0] + p[3] * t, p[1] - p[2] * t]; };
          let [x, z] = at3(0, t0), ok = true, loop = false;
          for (let q = -14; q <= 14 && ok; q += 2) for (const t of [t0, sd * (R.hw + 1.2)]) { const [px, pz] = at3(q, t); for (const o of near(N, px, pz)) { if (o.r === R) continue; const f = (px - o.x) * o.tx + (pz - o.z) * o.tz; if (f < -1 || f > o.l + 1 || Math.abs((px - o.x) * o.tz - (pz - o.z) * o.tx) > o.r.hw + 0.2) continue; const dt = o.tx * tx + o.tz * tz, along = Math.abs(dt) > 0.965; if (along && o.r.n === R.n && t === t0 && (s + q < S.s[a] + 1.5 || s + q > S.s[e] - 1.5)) { const l = ((px - o.x) * o.tz - (pz - o.z) * o.tx) * Math.sign(dt) * sd, same = dt * sd > 0 ? o.r.pl : o.r.pr; if (Math.abs(q) > 12 || same && Math.abs(o.r.hw - PW / 2 - l) < 0.45) continue; } /* the same street goes on, with its bays in line with these */ if (along ? t === t0 && Math.abs(q) < 4 : o.r.c <= 4 || Math.abs(q) < 6) { ok = false; break; } } if (!ok || Math.abs(q) < 6 && inCorner(px, pz)) { ok = false; break; } }
          if (ok) for (const c of N.zebra) { const d = Math.hypot(c.x - cx, c.z - cz); if (d < 14.5 + R.hw && Math.abs((c.x - cx) * tx + (c.z - cz) * tz) < 14 && Math.abs((c.x - cx) * tz - (c.z - cz) * tx) < R.hw + c.hw) { ok = false; break; } }
          if (ok) for (const j of junctions(cx, cz, 60)) if (Math.hypot(j.x - x, j.z - z) < j.R + 7) { ok = false; break; }
          if (ok && C.edge(x, z) < 2) { const W = C.W; let b = 0, bd = 1e9; for (let i = 0; i < W.n; i++) { const d = (W.x[i] - x) ** 2 + (W.z[i] - z) ** 2; if (d < bd) { bd = d; b = i; } } const l = (x - W.x[b]) * W.lx[b] + (z - W.z[b]) * W.lz[b], h = l > 0 ? W.hwL[b] : W.hwR[b], same = Math.abs(-W.lz[b] * tx + W.lx[b] * tz) > 0.97, by = h - PW / 2 - Math.abs(l), sg = Math.sign(l) || 1; if (Math.abs(l) < h + 3) { if (!same || Math.abs(by) > 0.7) ok = false; else { x += W.lx[b] * by * sg; z += W.lz[b] * by * sg; loop = true; } } }
          if (ok) for (const [q, t] of [[-2.6, -1], [2.6, -1], [-2.6, 1], [2.6, 1], [0, 1]]) if (C.inBld(x + tx * q + tz * t, z + tz * q - tx * t)) { ok = false; break; }
          if (ok) { const p = pos(s - 7), n = pos(s + 7); if (Math.abs(p[2] * n[3] - p[3] * n[2]) > 0.16 || out.some(y => Math.hypot(y.x - x, y.z - z) < 5.2)) ok = false; } // not in a bend, where the lanes cut in, nor over another bay
          if (!ok) { prev = null; continue; } if (prev) prev.last = false; const b = prev = { x, z, tx: tx * face, tz: tz * face, last: true, loop, o: null }; out.push(b);
          if (u[0] < 0.86) { const f = (u[1] - 0.5) * 0.5, d = (u[2] - 0.5) * 0.18, w = (u[3] - 0.5) * 0.05, type = KIND.find(q => u[4] < q[1])[0]; b.o = { on: true, k: type === 'van' ? 1 : (type === 'suv' ? 0.95 : 0.91) + u[3] * 0.08, v: 0, jam: 0, idx: -1, type, col: type === 'taxi' ? lin(0xf2b705) : type === 'van' && u[5] < 0.7 ? PAINT[0] : PAINT[Math.floor(u[5] * PAINT.length)], x: x + b.tx * f - b.tz * d, z: z + b.tz * f + b.tx * d, tx: b.tx - b.tz * w, tz: b.tz + b.tx * w }; } } } }
    if (out.length) { // and never where a car drives: every way through the block, both lanes, against its bays (a lane that shifts or joins from another street can cut into the band)
      const G = new Map(), E = new Set(), c = 8, bad = new Set(); for (const b of out) { const i = Math.floor(b.x / c) + ',' + Math.floor(b.z / c); G.has(i) ? G.get(i).push(b) : G.set(i, [b]); }
      for (let x = bi * BLOCK - 40; x < (bi + 1) * BLOCK + 60; x += 60) for (let z = bj * BLOCK - 40; z < (bj + 1) * BLOCK + 60; z += 60) for (const e of N.eg.get(key(Math.floor(x / 60) + 2048, Math.floor(z / 60) + 2048)) || []) E.add(e);
      for (const e of E) for (const f of N.next[e.id]) for (const w of [0, 1]) { const P = line([e, f, N.next[f.id][0]].filter(Boolean), w, true); for (let i = 1; i < P.n - 1; i++) { const gx = Math.floor(P.x[i] / c), gz = Math.floor(P.z[i] / c); for (let a = -1; a <= 1; a++) for (let d = -1; d <= 1; d++) for (const b of G.get((gx + a) + ',' + (gz + d)) || []) { const o = b.o || b, dx = o.x - P.x[i], dz = o.z - P.z[i]; if (Math.abs(dx * o.tx + dz * o.tz) < 3.2 && Math.abs(dx * o.tz - dz * o.tx) < 2) bad.add(b); } } }
      if (bad.size) { const l = out.filter(b => !bad.has(b)); l.forEach((b, i) => { b.last = !(l[i + 1] && Math.hypot(l[i + 1].x - b.x, l[i + 1].z - b.z) < BL + 0.6); }); all.set(k, l); return l; } }
    return out;
  }
  // which side of a street has a band, seen along (tx, tz): [left, right] in metres; for the markings of the finely dressed streets
  function band(x, z, tx, tz) { let b = null, bd = 1e9; for (const s of near(N, x, z)) { const d = off(s, x, z)[0]; if (Math.abs(s.tx * tx + s.tz * tz) > 0.94 && d < bd) { bd = d; b = s; } } if (!b || bd > 3) return [0, 0]; const r = b.r; return b.tx * tx + b.tz * tz > 0 ? [r.pl * PW, r.pr * PW] : [r.pr * PW, r.pl * PW]; }
  // the cars within sight, nearest first, in one set of instances per body type
  function parked(dt, grp) {
    if (!window.TGPLife || !TGPLife.parkedKit) return; const m = TR.me, FAR = C.coarse ? 95 : 190, cap = C.coarse ? 22 : 80, K = TGPLife.parkedKit();
    if (PK.grp !== grp) { PK.grp = grp; PK.x = 1e9; PK.im = {}; }
    for (const [t, geo, cp] of [...KIND.map(([t]) => [t, K[t], cap]), ...Object.keys(K.near).map(t => ['n_' + t, K.near[t], C.coarse ? 6 : 20])]) if (!PK.im[t]) { PK.x = 1e9; const im = PK.im[t] = new T.InstancedMesh(geo, K.M, cp); im.count = 0; im.frustumCulled = false; im.castShadow = im.receiveShadow = true; im.userData.keep = im.userData.life = true; im.instanceColor = new T.InstancedBufferAttribute(new Float32Array(cp * 3), 3); grp.add(im); }
    if (Math.hypot(m.x - PK.x, m.z - PK.z) < 6 && !PK.dirty) return; PK.x = m.x; PK.z = m.z; PK.dirty = false; const q = Math.ceil(FAR / BLOCK), a = Math.floor(m.x / BLOCK), b = Math.floor(m.z / BLOCK), L = []; let made1 = 0;
    for (const [i, j] of [[0, 0], ...Array.from({ length: (2 * q + 1) ** 2 }, (_, i) => [i % (2 * q + 1) - q, Math.floor(i / (2 * q + 1)) - q])]) { const k = key(a + i + 2048, b + j + 2048); if (Math.hypot(Math.max((a + i) * BLOCK - m.x, 0, m.x - (a + i + 1) * BLOCK), Math.max((b + j) * BLOCK - m.z, 0, m.z - (b + j + 1) * BLOCK)) > FAR) continue; if (!(N.bays && N.bays.has(k)) && made1++) { PK.dirty = true; continue; } if (i || j || !L.done) for (const y of bays(k)) if (y.o && y.o.on) { const d = Math.hypot(y.o.x - m.x, y.o.z - m.z); if (d < FAR) L.push([d, y.o]); } if (!i && !j) L.done = true; } // one new block a frame
    L.sort((x, y) => x[0] - y[0]); PK.near = L.filter(x => x[0] < 30).map(x => x[1]); const n = {}, NEAR = C.coarse ? 30 : 60; for (const t in PK.im) n[t] = 0;
    for (const [d, o] of L) { let t = 'n_' + (o.type === 'taxi' ? 'sedan' : o.type); if (d > NEAR || !PK.im[t] || n[t] >= PK.im[t].instanceMatrix.count) t = o.type; const im = PK.im[t], i = n[t]; if (i >= im.instanceMatrix.count) continue; n[t]++; ps.set(o.x, C.H(o.x, o.z) + 0.04, o.z); q4.setFromAxisAngle(UP, Math.atan2(o.tx, o.tz)); if (o.wp || o.wr) tilt(o); sc.set(1, 1, o.k); m4.compose(ps, q4, sc); im.setMatrixAt(i, m4); im.setColorAt(i, o.col); }
    for (const t in n) { PK.im[t].count = n[t]; PK.im[t].instanceMatrix.needsUpdate = PK.im[t].instanceColor.needsUpdate = true; } PK.n = n;
  }

  /* ================= what the car runs into: buildings and other cars ================= */
  // A car that is hit becomes a body of its own: o.kx, o.kz (m/s over the ground) and o.kw (rad/s about the vertical, the way atan2(tx, tz) turns),
  // slowed by its tyres. o.kin 1: sliding, 2: standing where it stopped. KIN holds the cars that were hit, so nothing runs while it is empty.
  const KIN = [], MASS = { sedan: 1400, taxi: 1450, suv: 1750, van: 1900 }, PB = { x: 0, z: 0, tx: 1, tz: 0, kx: 0, kz: 0, kw: 0, m: 1500, I: 2800, me: true }, RAD = [1.35, 0, -1.35];
  function wake(o, parked) {
    if (o.kin) { if (o.kin === 2) { o.kin = 1; o.kt = 0.4; } return; } if (o.m === undefined) { o.m = MASS[o.type] || 1400; o.I = o.m * 1.96; o.wp = o.wr = o.vp = o.vr = 0; }
    if (parked && !o.home) { o.home = [o.x, o.z, o.tx, o.tz]; PK.moved.push(o); } o.pk = !!parked; o.kin = 1; o.kx = o.tx * (o.v || 0); o.kz = o.tz * (o.v || 0); o.kw = 0; o.kt = 0; o.tries = 0; KIN.push(o);
  }
  // the blow between two bodies at (px, pz), n from b towards a: restitution e along n, friction of the panels across it; returns the impulse, N s
  function impulse(a, b, px, pz, nx, nz, e) {
    const ax = px - a.x, az = pz - a.z, bx = px - b.x, bz = pz - b.z, rx = a.kx + a.kw * az - b.kx - b.kw * bz, rz = a.kz - a.kw * ax - b.kz + b.kw * bx, vn = rx * nx + rz * nz; if (!(vn < 0)) return 0;
    const ca = az * nx - ax * nz, cb = bz * nx - bx * nz, j = -(1 + e) * vn / (1 / a.m + 1 / b.m + ca * ca / a.I + cb * cb / b.I), tx = -nz, tz = nx, da = az * tx - ax * tz, db = bz * tx - bx * tz, jt = clamp(-(rx * tx + rz * tz) / (1 / a.m + 1 / b.m + da * da / a.I + db * db / b.I), -0.3 * j, 0.3 * j), fx = j * nx + jt * tx, fz = j * nz + jt * tz;
    a.kx += fx / a.m; a.kz += fz / a.m; a.kw += (az * fx - ax * fz) / a.I; b.kx -= fx / b.m; b.kz -= fz / b.m; b.kw -= (bz * fx - bx * fz) / b.I; if (!a.me) rock(a, fx / a.m, fz / a.m); if (!b.me) rock(b, -fx / b.m, -fz / b.m); return j;
  }
  const rock = (o, dx, dz) => { o.vp = clamp(o.vp - (dx * o.tx + dz * o.tz) * 0.09, -0.5, 0.5); o.vr = clamp(o.vr + (dx * o.tz - dz * o.tx) * 0.14, -0.7, 0.7); }; // the body stays behind on its springs
  const slow = (v, d) => Math.abs(v) <= d ? 0 : v - Math.sign(v) * d;
  function shove(o, L, parked) { // a car that slides into another one passes the blow on
    for (const q of L) if (q !== o && q.on && Math.abs(q.x - o.x) < 7 && Math.abs(q.z - o.z) < 7) for (const a of RAD) for (const b of RAD) { const ax = o.x + o.tx * a, az = o.z + o.tz * a, bx = q.x + q.tx * b, bz = q.z + q.tz * b, dx = ax - bx, dz = az - bz, d = Math.hypot(dx, dz);
      if (d < (q.kin === 1 ? 1.8 : 1.77) && d > 0.01) { wake(q, parked); const nx = dx / d, nz = dz / d, pen = (1.8 - d) * 0.6, w = q.m / (o.m + q.m); impulse(o, q, (ax + bx) / 2, (az + bz) / 2, nx, nz, 0.2); o.x += nx * pen * w; o.z += nz * pen * w; q.x -= nx * pen * (1 - w); q.z -= nz * pen * (1 - w); } }
  }
  function kinStep(dt) {
    const bx = N.M.sx / 2 - 6, bz = N.M.sz / 2 - 6;
    for (let i = KIN.length - 1; i >= 0; i--) { const o = KIN[i]; if (!o.on) { o.kin = 0; o.wp = o.wr = o.vp = o.vr = 0; KIN.splice(i, 1); continue; }
      o.vp += (-81 * o.wp - 4.2 * o.vp) * dt; o.wp = clamp(o.wp + o.vp * dt, -0.06, 0.06); o.vr += (-81 * o.wr - 4.2 * o.vr) * dt; o.wr = clamp(o.wr + o.vr * dt, -0.08, 0.08); const calm = Math.abs(o.wp) + Math.abs(o.wr) < 0.002 && Math.abs(o.vp) + Math.abs(o.vr) < 0.02; if (calm) o.wp = o.wr = o.vp = o.vr = 0; if (o.pk) PK.dirty = true;
      if (o.kin === 1) { o.kt += dt; // tyres: they grip sideways; along the car they roll until the driver brakes, and a parked car stands on its brake
        const g = onRoad(o.x, o.z, -0.4) ? 1 : 6; // over the kerb the wheels dig in: it stops at the edge of the road, not among the people on the pavement
        let vl = slow(o.kx * o.tx + o.kz * o.tz, (o.pk ? 5.4 : o.kt < 0.35 ? 0.8 : 6.5) * g * dt), vs = slow(o.kx * o.tz - o.kz * o.tx, 7.8 * g * dt); const sp = Math.hypot(vl, vs); if (sp > 45) { vl *= 45 / sp; vs *= 45 / sp; } o.kw = clamp(slow(o.kw, 2.6 * g * dt), -6, 6);
        if (!(vl === vl && vs === vs && o.kw === o.kw)) vl = vs = o.kw = 0; o.kx = vl * o.tx + vs * o.tz; o.kz = vl * o.tz - vs * o.tx; o.x += o.kx * dt; o.z += o.kz * dt; const a = o.kw * dt, ca = Math.cos(a), sa = Math.sin(a), tx = o.tx * ca + o.tz * sa, tz = o.tz * ca - o.tx * sa, l = Math.hypot(tx, tz) || 1; o.tx = tx / l; o.tz = tz / l; o.v = Math.max(0, vl);
        for (const a of RAD) { const px = o.x + o.tx * a, pz = o.z + o.tz * a, w = C.wall(px, pz, 0.92); if (w && !onRoad(px, pz, 1.2)) { o.x += w[0] * w[2]; o.z += w[1] * w[2]; const vn = o.kx * w[0] + o.kz * w[1]; if (vn < 0) { o.kx -= 1.15 * vn * w[0]; o.kz -= 1.15 * vn * w[1]; o.kw += (o.tz * w[0] - o.tx * w[1]) * a * Math.min(3, -vn) * 0.25; } } } // never into a building
        if (Math.abs(o.x) > bx) { o.x = clamp(o.x, -bx, bx); o.kx = 0; } if (Math.abs(o.z) > bz) { o.z = clamp(o.z, -bz, bz); o.kz = 0; }
        shove(o, TR.cars, false); shove(o, PK.near, true);
        if (o.kx === 0 && o.kz === 0 && o.kw === 0 && o.kt > 0.1) { o.kin = 2; o.v = 0; o.kt = 2.6 + (o.idx % 3) * 0.7; } }
      else if (o.pk) { if (calm) { o.kin = 0; KIN.splice(i, 1); } } // a parked car stays where it was pushed, until reset()
      else if ((o.kt -= dt) <= 0) { if (recover(o)) { o.kin = 0; KIN.splice(i, 1); } else { o.kt = 3; if (++o.tries > 4 && Math.hypot(o.x - TR.me.x, o.z - TR.me.z) > 60) { o.on = false; o.wait = 1; } } } }
  }
  // the driver of a car that was hit finds the lane again from where it stands, if it stands near enough and more or less along it
  function recover(o) {
    const m = TR.me; if (Math.hypot(o.x - m.x, o.z - m.z) < 6.5) return false; const e = nearestEdge(o.x, o.z, o.tx, o.tz, 30); if (!e) return false; let R = null, bd = 30, bi = 0;
    for (const k of [0, 1]) { const Q = route(e, k, TR.rnd, null), P = Q.P; for (let i = 0; i < P.n - 2 && P.S[i] < e.l + 30; i++) { const d = (P.x[i] - o.x) ** 2 + (P.z[i] - o.z) ** 2; if (d < bd) { bd = d; R = Q; bi = i; } } } if (!R) return false;
    const p = at(R.P, R.P.S[bi], bi); if (p.tx * o.tx + p.tz * o.tz < 0.25) return false; let a = Math.atan2(o.tx, o.tz) - Math.atan2(p.tx, p.tz); a -= Math.round(a / 6.2832) * 6.2832;
    o.R = R; R.s = R.P.S[bi]; R.i = p.i; o.ox = o.x - p.x; o.oz = o.z - p.z; o.oa = a; o.ek = 1; o.v = 0; o.jam = 0; o.still = 0; return true;
  }
  function unhit() { for (const o of PK.moved) { [o.x, o.z, o.tx, o.tz] = o.home; o.home = null; o.kin = 0; o.wp = o.wr = o.vp = o.vr = 0; const i = KIN.indexOf(o); if (i >= 0) KIN.splice(i, 1); } if (PK.moved.length) PK.dirty = true; PK.moved.length = 0; } // parked cars back in their bays
  function hit(c, sp) {
    let hard = 0; const cp = Math.cos(c.psi), sn = Math.sin(c.psi), push = (nx, nz, d, arm, by, ob) => { // n: away from the obstacle
      c.x += nx * d; c.z += nz * d; let vx = c.vx * cp - c.vy * sn, vz = -c.vx * sn - c.vy * cp; const vn = vx * nx + vz * nz; if (vn < 0) { vx -= 1.1 * vn * nx; vz -= 1.1 * vn * nz; const k = 1 - Math.min(0.25, 0.02 * -vn); vx *= k; vz *= k; c.vx = vx * cp - vz * sn; c.vy = -vx * sn - vz * cp; hard = Math.max(hard, -vn); const side = -nx * sn - nz * cp; c.r = clamp(c.r + side * arm * Math.min(3, -vn) * 0.25, -1.2, 1.2); c.wallT = c.now; c.hitBy = by; c.hitO = ob; } };
    for (const a of [1.25, 0, -1.25]) { const px = c.x + cp * a, pz = c.z - sn * a, w = C.wall(px, pz, 0.92); if (w && !onRoad(px, pz, 1.2)) push(w[0], w[1], w[2], a, 'wall'); }
    const me = PB; me.x = c.x; me.z = c.z; me.kx = c.vx * cp - c.vy * sn; me.kz = -c.vx * sn - c.vy * cp; me.kw = c.r; me.m = sp.m || 1500; me.I = sp.Iz || me.m * 1.9; let got = false;
    for (const L of [TR.cars, PK.near]) for (const o of L) if (o.on && Math.abs(o.x - me.x) < 7 && Math.abs(o.z - me.z) < 7) for (const a of [1.3, 0, -1.3]) for (const b of [1.35, 0, -1.35]) { const ax = me.x + cp * a, az = me.z - sn * a, bx = o.x + o.tx * b, bz = o.z + o.tz * b, dx = ax - bx, dz = az - bz, d = Math.hypot(dx, dz);
      if (d < 1.8 && d > 0.01) { wake(o, L === PK.near); const nx = dx / d, nz = dz / d, pen = (1.8 - d) * 0.6, w = o.m / (me.m + o.m), j = impulse(me, o, (ax + bx) / 2, (az + bz) / 2, nx, nz, 0.25); me.x += nx * pen * w; me.z += nz * pen * w; o.x -= nx * pen * (1 - w); o.z -= nz * pen * (1 - w); got = true; if (j > 0) { hard = Math.max(hard, j / me.m); c.wallT = c.now; c.hitBy = 'car'; c.hitO = o; } } }
    if (got && me.x === me.x && me.z === me.z && me.kx === me.kx && me.kz === me.kz && me.kw === me.kw) { c.x = me.x; c.z = me.z; c.vx = me.kx * cp - me.kz * sn; c.vy = -me.kx * sn - me.kz * cp; c.r = clamp(me.kw, -1.6, 1.6); }
    return hard;
  }

  /* ================= dressing the streets ================= */
  const BLOCK = 200, STEP = 2.5; let B = null; // B: the blocks of this world
  function samples() { // every street resampled once; runs of samples by block
    if (N.sm) return N.sm; const x = [], z = [], s = [], r = [], runs = new Map();
    for (const R of N.roads) { if (!R.ok) continue; const p = R.p; let S = 0, cur = null; const add = (a, b) => { const k = key(Math.floor(a / BLOCK) + 2048, Math.floor(b / BLOCK) + 2048), i = x.push(a) - 1; z.push(b); s.push(S); r.push(R.i); if (!cur || cur.k !== k) { if (cur) cur.e = i; if (!runs.has(k)) runs.set(k, []); runs.get(k).push(cur = { k, a: i, e: i, r: R }); } cur.e = i; };
      for (let i = 0; i + 3 < p.length; i += 2) { const dx = p[i + 2] - p[i], dz = p[i + 3] - p[i + 1], l = Math.hypot(dx, dz), m = Math.max(1, Math.round(l / STEP)); for (let q = 0; q < m; q++) { add(p[i] + dx * q / m, p[i + 1] + dz * q / m); S += l / m; } } add(p[p.length - 2], p[p.length - 1]); }
    const n = x.length, tx = new Float32Array(n), tz = new Float32Array(n); for (let i = 0; i < n; i++) { const a = i && r[i - 1] === r[i] ? i - 1 : i, b = i + 1 < n && r[i + 1] === r[i] ? i + 1 : i, dx = x[b] - x[a], dz = z[b] - z[a], l = Math.hypot(dx, dz) || 1; tx[i] = dx / l; tz[i] = dz / l; }
    return N.sm = { r: Int32Array.from(r), x: Float32Array.from(x), z: Float32Array.from(z), s: Float32Array.from(s), tx, tz, runs };
  }
  function findZebras() { if (N.zebra) return; N.zebra = []; const g = new Map(); for (const [x, z] of N.M.env.crossings) { let b = null, bd = 2.5; for (const s of near(N, x, z)) { if (s.r.c > 4 || s.r.w < 5) continue; const [d] = off(s, x, z); if (d < bd) { bd = d; b = s; } } if (!b) continue; const f = off(b, x, z)[1], o = { x: b.x + b.tx * f, z: b.z + b.tz * f, tx: b.tx, tz: b.tz, hw: b.r.hw, r: b.r }, k = Math.floor(x / 40) + ',' + Math.floor(z / 40); if (!g.has(k)) g.set(k, []); if (g.get(k).some(q => q.r.n === o.r.n && Math.hypot(q.x - o.x, q.z - o.z) < 7)) continue; g.get(k).push(o); N.zebra.push(o); } }
  const Mesh = () => ({ p: [], c: [], u: [], i: [] });
  const quad = (Q, P, col, uv) => { const b = Q.p.length / 3; for (let i = 0; i < 4; i++) { Q.p.push(P[i][0], P[i][1], P[i][2]); if (col) Q.c.push(col.r, col.g, col.b); if (uv) Q.u.push(uv[i][0], uv[i][1]); } Q.i.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); };
  const made = (Q, mat, grp, shadow) => { if (!Q.i.length) return null; const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(Q.p, 3)); if (Q.c.length) g.setAttribute('color', new T.Float32BufferAttribute(Q.c, 3)); if (Q.u.length) g.setAttribute('uv', new T.Float32BufferAttribute(Q.u, 2)); g.setIndex(Q.i); g.computeVertexNormals(); const m = new T.Mesh(g, mat); m.receiveShadow = true; m.castShadow = !!shadow; grp.add(m); return m; };
  // road surface of the whole map, 700 m pieces, a few per frame
  function surfaces(later) { const S = samples(), big = new Map(); for (const [k, l] of S.runs) { const i = Math.floor(k / 4096) - 2048, j = k % 4096 - 2048, g = Math.floor(i / 4) + ',' + Math.floor(j / 4); if (!big.has(g)) big.set(g, []); big.get(g).push(...l); }
    for (const l of big.values()) later(() => { const Q = Mesh(), col = new T.Color(); for (const run of l) { const R = run.r, m = Math.max(1, Math.ceil(R.w / 3)), y = 0.026 + (5 - R.c) * 0.003; let prev = -1, sh = 0.4 + ((R.i * 7919) % 100) / 800;
        for (let i = run.a; ; i = Math.min(i + 2, run.e)) { const b = Q.p.length / 3; for (let q = 0; q <= m; q++) { const t = R.hw - R.w * q / m, x = S.x[i] + S.tz[i] * t, z = S.z[i] - S.tx[i] * t, e = q === 0 || q === m ? 1.12 : 1; Q.p.push(x, C.H(x, z) + y, z); col.setRGB(sh * 0.52 * e, sh * 0.52 * e, sh * 0.53 * e); Q.c.push(col.r, col.g, col.b); Q.u.push(t / 6, S.s[i] / 6); }
          if (prev >= 0) for (let q = 0; q < m; q++) Q.i.push(prev + q, b + q, prev + q + 1, prev + q + 1, b + q, b + q + 1); prev = b; if (i >= run.e) break; } }
      made(Q, C.asphalt, C.grp); });
    later(() => { const Q = Mesh(); for (const f of N.filL) { const b0 = Q.p.length / 3, sh = 0.24, P = (x, z) => { Q.p.push(x, C.H(x, z) + 0.03, z); Q.c.push(sh, sh, sh * 1.02); Q.u.push(x / 6, z / 6); }, a0 = Math.atan2(f.z + f.uz * f.t - f.cz, f.x + f.ux * f.t - f.cx); let d = Math.atan2(f.z + f.vz * f.t - f.cz, f.x + f.vx * f.t - f.cx) - a0; d = Math.atan2(Math.sin(d), Math.cos(d)); P(f.x - f.bx * 0.8, f.z - f.bz * 0.8); for (let i = 0; i <= 6; i++) P(f.cx + Math.cos(a0 + d * i / 6) * f.R, f.cz + Math.sin(a0 + d * i / 6) * f.R); for (let i = 1; i <= 6; i++) d < 0 ? Q.i.push(b0, b0 + i, b0 + i + 1) : Q.i.push(b0, b0 + i + 1, b0 + i); } const m = made(Q, C.asphalt, C.grp); if (m) { const n = m.geometry.attributes.normal; for (let i = 0; i < n.count; i++) n.setXYZ(i, 0, 1, 0); } }); }
  let MT = null; function mats() { if (MT && MT.grp === C.grp) return MT; const po = (f, u) => ({ side: T.DoubleSide, polygonOffset: true, polygonOffsetFactor: f, polygonOffsetUnits: u }); return MT = { grp: C.grp, paint: C.worn(new T.MeshStandardMaterial(Object.assign({ vertexColors: true, roughness: 0.7 }, po(-4, -8)))), walk: new T.MeshStandardMaterial(Object.assign({ map: C.tex.walk, color: C.tint(new T.Color(1, 1, 1), 'walk'), roughness: 0.85 }, po(-2, -4))), belt: new T.MeshStandardMaterial(Object.assign({ map: C.tex.grass, color: lin(0x978f83), roughness: 0.95 }, po(-2, -4))), kerb: new T.MeshStandardMaterial({ color: lin(0xa7a49c), roughness: 0.8, side: T.DoubleSide }), metal: new T.MeshStandardMaterial({ color: lin(0x8c9196), roughness: 0.5, metalness: 0.6 }), head: new T.MeshStandardMaterial({ color: lin(0x1c1e21), roughness: 0.6 }), sign: new T.MeshStandardMaterial({ map: signAtlas().tex, roughness: 0.5, side: T.DoubleSide }), lamp: new T.MeshBasicMaterial({ color: 0xffffff }) }; }
  function signAtlas() { if (N.sign) return N.sign; const names = [...new Set(N.roads.filter(r => r.ok && r.c <= 4 && r.n).map(r => r.n))].slice(0, 512), cols = 8, rows = Math.ceil(names.length / cols), cv = document.createElement('canvas'); cv.width = 1536; cv.height = rows * 48; const g = cv.getContext('2d'); g.fillStyle = '#1e6b3e'; g.fillRect(0, 0, cv.width, cv.height); g.textAlign = 'center'; g.textBaseline = 'middle';
    names.forEach((n, i) => { const x = (i % cols) * 192, y = Math.floor(i / cols) * 48; g.strokeStyle = '#f2f2f2'; g.lineWidth = 2; g.strokeRect(x + 3, y + 3, 186, 42); g.fillStyle = '#fff'; let f = 30; do { g.font = `700 ${f}px "Noto Sans TC", sans-serif`; f -= 2; } while (g.measureText(n).width > 176 && f > 10); g.fillText(n, x + 96, y + 26); });
    const tex = new T.CanvasTexture(cv); tex.encoding = T.sRGBEncoding; tex.anisotropy = 4; tex.generateMipmaps = true; return N.sign = { tex, uv: new Map(names.map((n, i) => [n, [(i % cols) / cols, 1 - Math.floor(i / cols) / rows, (i % cols + 1) / cols, 1 - (Math.floor(i / cols) + 1) / rows]])) }; }
  const WH = lin(0xe9e9e4), YE = lin(0xe0a81c), WW = 3.2;
  function block(k) { // the jobs that dress one block; its group joins the scene when they are done
    const S = samples(), runs = S.runs.get(k) || [], bi = Math.floor(k / 4096) - 2048, bj = k % 4096 - 2048, G = new T.Group(), M = mats(), o = { k, G, heads: null, people: null, done: false }, r = rng(k), P = (i, t, y) => { const x = S.x[i] + S.tz[i] * t, z = S.z[i] - S.tx[i] * t; return [x, C.H(x, z) + y, z]; }, inside = (x, z) => Math.floor(x / BLOCK) === bi && Math.floor(z / BLOCK) === bj;
    const walkOk = runs.map(q => ({})); // per run and side: samples with a pavement
    const jobs = [() => { // lane markings
      const Q = Mesh(); for (const run of runs) { const R = run.r; if (R.c > 4 || R.w < 5) continue; const main = R.w >= 11, hw = R.hw, L = [], cb = main ? 1.6 : 0, bl = R.pl ? PW : cb, br = R.pr ? PW : cb, cc = (R.pr - R.pl) * PW / 2, ln = (a, b, col, d) => L.push([a, b, col, d]);
        ln(hw - 0.35, hw - 0.2, WH); ln(-hw + 0.2, -hw + 0.35, WH); if (!R.one && R.w >= 6.5 && R.c < 4) { ln(cc + 0.08, cc + 0.2, YE); ln(cc - 0.2, cc - 0.08, YE); } else if (!R.one && R.w >= 6.5) ln(-0.07, 0.07, YE, 1);
        for (const [a, b, m] of R.one ? [[-hw + br, hw - R.pl * PW, R.ln]] : [[-hw + br, cc - 0.2, Math.round(R.ln / 2)], [cc + 0.2, hw - bl, Math.round(R.ln / 2)]]) for (let j = 1; j < m; j++) { const t = a + (b - a) * j / m; ln(t - 0.07, t + 0.07, WH, 1); } if (main) { if (!R.pr) ln(-hw + cb - 0.08, -hw + cb + 0.08, WH); if (!R.one && !R.pl) ln(hw - cb - 0.08, hw - cb + 0.08, WH); }
        const ok = L.map(() => 0); for (let i = run.a; i <= run.e; i++) L.forEach(([a, b, col, d], q) => { const t = (a + b) / 2, x = S.x[i] + S.tz[i] * t, z = S.z[i] - S.tx[i] * t, f = !onLoop(x, z, 1) && !crossed(x, z, R, S.tx[i], S.tz[i], 0.3); if (f && ok[q] === i - 1 && i > run.a && !(d && S.s[i] % 10 > 5)) quad(Q, [P(i - 1, a, 0.062), P(i, a, 0.062), P(i - 1, b, 0.062), P(i, b, 0.062)], col); ok[q] = f ? i : -9; }); }
      for (const z of N.zebra) { if (!inside(z.x, z.z) || onLoop(z.x, z.z, 1)) continue; const y = 0.068, at2 = (f, t) => { const x = z.x + z.tx * f + z.tz * t, w = z.z + z.tz * f - z.tx * t; return [x, C.H(x, w) + y, w]; }, m = Math.floor((z.hw * 2 - 0.6) / 0.95);
        for (let j = 0; j < m; j++) { const t = -z.hw + 0.4 + j * 0.95; quad(Q, [at2(-2, t), at2(2, t), at2(-2, t + 0.45), at2(2, t + 0.45)], WH); }
        const js = junctions(z.x, z.z, 48)[0]; if (js) for (const s of z.r.one ? [1] : [1, -1]) { const d = (js.x - z.x) * z.tx * s + (js.z - z.z) * z.tz * s; if (d < -4) continue; const f0 = -3.6 * s, f1 = -3.2 * s, a = z.r.one ? -z.hw + 0.4 : 0.25, b = z.hw - 0.4; quad(Q, [at2(f0, -a * s), at2(f1, -a * s), at2(f0, -b * s), at2(f1, -b * s)], WH); } }
      for (const b of bays(k)) { const at2 = (f, t) => { const x = b.x + b.tx * f - b.tz * t, w = b.z + b.tz * f + b.tx * t; return [x, C.H(x, w) + (b.loop ? 0.078 : 0.064), w]; }, bar = (f0, f1, t0, t1) => quad(Q, [at2(f0, t0), at2(f1, t0), at2(f0, t1), at2(f1, t1)], WH); // t: to the right of the parked car, the kerb side
        bar(-BL / 2, BL / 2, -1.05, -0.95); bar(-BL / 2, -BL / 2 + 0.1, -0.95, 0.95); if (b.last) bar(BL / 2 - 0.1, BL / 2, -0.95, 0.95); }
      made(Q, M.paint, G);
    }, () => { // pavements, planted dividers, kerbs
      const W = Mesh(), V = Mesh(), K = Mesh(); runs.forEach((run, ri) => { const R = run.r; if (R.c > 3) return; for (const sd of [1, -1]) { const okS = walkOk[ri][sd] = new Uint8Array(run.e - run.a + 1), h = R.hw * sd; let pr = null;
        for (let i = run.a; i <= run.e; i++) { const T0 = (h1) => [S.x[i] + S.tz[i] * h1, S.z[i] - S.tx[i] * h1]; let [x, z] = T0(h + sd * 0.9), w = 0, g = 0; if (!onLoop(x, z, 4) && !crossed(x, z, R, 0, 0, 0.3)) { w = WW; for (const t of [1.6, 2.6, 3.4]) { [x, z] = T0(h + sd * t); if (crossed(x, z, R, 0, 0, 0.3) || C.inBld(x, z)) { w = t - 0.7; break; } }
              if (R.one) for (let t = 2; t <= 12; t += 2) { [x, z] = T0(h + sd * t); const c = crossed(x, z, R, 0, 0, 0); if (c && Math.abs(c.tx * S.tx[i] + c.tz * S.tz[i]) > 0.94) { g = 1; w = Math.max(0.8, t - 1.4); break; } } }
          const cur = w ? { i, w, g } : null; if (cur && pr && i > run.a) { const y = 0.17, a = pr, b = cur, q = [P(a.i, h, y), P(b.i, h, y), P(a.i, h + sd * a.w, y), P(b.i, h + sd * b.w, y)]; quad(a.g && b.g ? V : W, q, null, [[0, S.s[a.i] / 2], [0, S.s[b.i] / 2], [a.w / 2, S.s[a.i] / 2], [b.w / 2, S.s[b.i] / 2]]); quad(K, [P(a.i, h, 0.02), P(b.i, h, 0.02), q[0], q[1]]); if (!b.g && b.w > 2.6) okS[i - run.a] = 1; } pr = cur; } } });
      made(W, M.walk, G); made(V, M.belt, G); made(K, M.kerb, G);
    }, () => { // street lamps
      const L = []; for (const run of runs) { const R = run.r; if (R.c > 3) continue; for (let i = run.a; i < run.e; i++) { const q = Math.floor(S.s[i] / 17.5); if (q === Math.floor((S.s[i] - STEP) / 17.5) && S.s[i] > 1) continue; const sd = q & 1 ? 1 : -1, t = (R.hw + 0.7) * sd, x = S.x[i] + S.tz[i] * t, z = S.z[i] - S.tx[i] * t; if (onLoop(x, z, 5) || crossed(x, z, R, 0, 0, 0.6) || C.inBld(x, z)) continue; L.push([x, z, Math.atan2(-S.tx[i] * sd, -S.tz[i] * sd)]); } }
      if (L.length && C.props && C.props.street_lamp) for (const { g, m } of C.props.street_lamp) { const im = new T.InstancedMesh(g, m, L.length); L.forEach(([x, z, a], i) => { ps.set(x, C.H(x, z), z); q4.setFromAxisAngle(UP, a); sc.set(1, 1, 1); m4.compose(ps, q4, sc); im.setMatrixAt(i, m4); }); im.castShadow = true; im.userData.keep = true; G.add(C.bound(im)); }
    }, () => { // traffic lights: beyond the junction, over the right-hand side, with the name of the street that crosses
      const H = []; for (const j of N.J) { if (!inside(j.x, j.z)) continue; const ap = []; for (const s of nearAll(j.x, j.z, j.R + 10)) { if (s.r.c > 4 || s.r.w < 5) continue; for (const d of s.r.one ? [1] : [1, -1]) { const tx = s.tx * d, tz = s.tz * d, ax = d > 0 ? s.x : s.x + s.tx * s.l, az = d > 0 ? s.z : s.z + s.tz * s.l, bx = d > 0 ? s.x + s.tx * s.l : s.x, bz = d > 0 ? s.z + s.tz * s.l : s.z, da = Math.hypot(ax - j.x, az - j.z), db = Math.hypot(bx - j.x, bz - j.z); if (!(da > j.R + 1 && db <= j.R + 1)) continue; if (ap.some(q => q.tx * tx + q.tz * tz > 0.9 && Math.abs((q.x - bx) * tz - (q.z - bz) * tx) < 5)) continue; ap.push({ tx, tz, x: bx, z: bz, r: s.r }); } }
        for (const a of ap) { const lo = (a.x - j.x) * -a.tz + (a.z - j.z) * a.tx, far = j.R + 1, near2 = -j.R + 1; let put = null; for (const f of [far, far + 4, near2]) { const t = lo + a.r.hw + 1.1, x = j.x + a.tx * f - a.tz * t, z = j.z + a.tz * f + a.tx * t; if (!onRoad(x, z, -0.3) && !C.inBld(x, z)) { put = [x, z]; break; } } if (!put) continue;
          const nm = ap.map(q => q.r.n).find(n => n && n.replace(/[一二三四五六七八九十]+段$/, '') !== a.r.n.replace(/[一二三四五六七八九十]+段$/, '')); H.push({ x: put[0], z: put[1], tx: a.tx, tz: a.tz, j, n: nm, w: Math.min(a.r.hw * (a.r.one ? 1.2 : 0.8), 7) }); } }
      if (!H.length) return; const n = H.length, kit = sigKit(), pole = new T.InstancedMesh(kit.pole, M.metal, n), arm = new T.InstancedMesh(kit.arm, M.metal, n), lamp = new T.InstancedMesh(kit.lamp, M.lamp, n * 3), Q = Mesh(), hd = new T.Matrix4(), hs = [];
      H.forEach((h, i) => { const y = C.H(h.x, h.z), lx = h.tz, lz = -h.tx; ps.set(h.x, y, h.z); q4.set(0, 0, 0, 1); sc.set(1, 1, 1); m4.compose(ps, q4, sc); pole.setMatrixAt(i, m4); ps.y = y + 5.9; q4.setFromAxisAngle(UP, Math.atan2(-lz, lx)); sc.set(h.w + 1.3, 1, 1); m4.compose(ps, q4, sc); arm.setMatrixAt(i, m4);
        const hx = h.x + lx * (h.w * 0.8 + 1), hz = h.z + lz * (h.w * 0.8 + 1), back = Math.atan2(-h.tx, -h.tz); sc.set(1, 1, 1); ps.set(hx, y + 5.55, hz); q4.setFromAxisAngle(UP, back); hd.compose(ps, q4, sc); hs.push(hd.clone()); for (let q = 0; q < 3; q++) { const t = (1 - q) * 0.4; ps.set(hx + lx * t - h.tx * 0.24, y + 5.55, hz + lz * t - h.tz * 0.24); m4.compose(ps, q4, sc); lamp.setMatrixAt(i * 3 + q, m4); lamp.setColorAt(i * 3 + q, WH); }
        const uv = h.n && N.sign.uv.get(h.n); if (uv) { const sx = h.x + lx * (h.w * 0.3 + 0.9) - h.tx * 0.12, sz = h.z + lz * (h.w * 0.3 + 0.9) - h.tz * 0.12, p = (a, b) => [sx + lx * a, y + 6.45 + b, sz + lz * a]; quad(Q, [p(1.2, -0.3), p(-1.2, -0.3), p(1.2, 0.3), p(-1.2, 0.3)], null, [[uv[0], uv[3]], [uv[2], uv[3]], [uv[0], uv[1]], [uv[2], uv[1]]]); } });
      for (const p of C.props && C.props.signal_head || [{ g: kit.box, m: M.head }]) { const im = new T.InstancedMesh(p.g, p.m, n); hs.forEach((m, i) => im.setMatrixAt(i, m)); im.castShadow = true; G.add(C.bound(im)); im.userData.keep = true; }
      for (const im of [pole, arm]) { im.castShadow = true; im.userData.keep = true; G.add(C.bound(im)); } lamp.userData.keep = true; G.add(C.bound(lamp)); made(Q, M.sign, G); o.heads = { H, lamp, was: new Int8Array(n).fill(-1) };
    }, () => { // people on the pavements
      if (!window.TGPLife || !TGPLife.data) return; const w = { x: [], z: [], lx: [], lz: [], hwL: [], hwR: [], ds: STEP, medL: null, medR: null }, okL = [], okR = []; runs.forEach((run, ri) => { if (run.r.c > 3) return; for (let i = run.a; i <= run.e; i++) { const e = i === run.e, q = i - run.a; w.x.push(S.x[i]); w.z.push(S.z[i]); w.lx.push(S.tz[i]); w.lz.push(-S.tx[i]); w.hwL.push(run.r.hw); w.hwR.push(run.r.hw); okL.push(!e && walkOk[ri][1] && walkOk[ri][1][q] ? 1 : 0); okR.push(!e && walkOk[ri][-1] && walkOk[ri][-1][q] ? 1 : 0); } });
      w.n = w.x.length; if (w.n < 4) return; o.people = TGPLife.place({ W: w, spots: [], free: (x, z, m) => C.free(x, z, m), onDeck: () => false, offs: [1.7, 2.3], can: (k, sd) => (sd > 0 ? okL : okR)[k], den: 0.55, seed: k }); for (const p of o.people) { p.g = 0.17; p.gt = Infinity; } /* they stand and walk on these pavements only (life.js) */
    }];
    return { o, jobs };
  }
  function nearAll(x, z, R) { const s = new Set(); for (let a = -R; a <= R; a += CS) for (let b = -R; b <= R; b += CS) for (const q of near(N, x + a, z + b)) s.add(q); return s; }
  let KIT = null; function sigKit() { if (KIT) return KIT; const pole = new T.CylinderGeometry(0.13, 0.16, 6.2, 8); pole.translate(0, 3.1, 0); const arm = new T.CylinderGeometry(0.08, 0.1, 1, 6); arm.rotateZ(Math.PI / 2); arm.translate(0.5, 0, 0); return KIT = { pole, arm, box: new T.BoxGeometry(1.25, 0.42, 0.32), lamp: new T.CircleGeometry(0.14, 12) }; }
  const RED = lin(0xff2a1c), YEL = lin(0xffb21a), GRN = lin(0x2cff86), DIM = [lin(0x3a0f0f), lin(0x35280a), lin(0x0c3018)];
  function dress(dt) {
    const m = TR.me, R = C.coarse ? 300 : 460; if ((B.t -= dt) <= 0) { B.t = 0.4; const a = Math.floor(m.x / BLOCK), b = Math.floor(m.z / BLOCK), q = Math.ceil(R / BLOCK), want = []; const dist = (i, j) => Math.hypot(Math.max(i * BLOCK - m.x, 0, m.x - (i + 1) * BLOCK), Math.max(j * BLOCK - m.z, 0, m.z - (j + 1) * BLOCK));
      for (let i = a - q; i <= a + q; i++) for (let j = b - q; j <= b + q; j++) { const k = key(i + 2048, j + 2048), d = dist(i, j); if (d < R && !B.map.has(k) && samples().runs.has(k)) want.push([d - ((i + 0.5) * BLOCK - m.x) * m.hx * 0.2 - ((j + 0.5) * BLOCK - m.z) * m.hz * 0.2, k]); } want.sort((x, y) => x[0] - y[0]); B.want = want.map(x => x[1]);
      for (const [k, o] of B.map) if (dist(Math.floor(k / 4096) - 2048, k % 4096 - 2048) > R + 180) { B.map.delete(k); if (B.job && B.job.o === o) B.job = null; C.grp.remove(o.G); o.G.traverse(x => { if (x.isInstancedMesh) x.dispose(); else if (x.geometry) x.geometry.dispose(); }); }
      if (window.TGPLife) { const l = []; for (const o of B.map.values()) if (o.people) l.push(...o.people); TGPLife.extra(l); }
      for (const o of B.map.values()) if (o.heads) { const h = o.heads; let ch = false; h.H.forEach((q2, i) => { const s = light(q2.j, q2.tx, q2.tz); if (s === h.was[i]) return; h.was[i] = s; ch = true; [RED, YEL, GRN].forEach((c, z) => h.lamp.setColorAt(i * 3 + z, 2 - z === (s === 0 ? 2 : s === 1 ? 1 : 0) ? c : DIM[z])); }); if (ch) h.lamp.instanceColor.needsUpdate = true; } }
    const t0 = performance.now(), ms = B.map.size < 6 ? 30 : C.coarse ? 3 : 5; while (performance.now() - t0 < ms) { if (!B.job) { const k = (B.want || []).find(x => !B.map.has(x)); if (k === undefined) break; B.job = block(k); B.map.set(k, B.job.o); } B.job.jobs.shift()(); if (!B.job.jobs.length) { B.job.o.done = true; C.grp.add(B.job.o.G); B.job = null; } }
  }

  /* ================= map of the streets around the car ================= */
  let MAP = null; function cityMap() { if (MAP && MAP.M === N.M) return MAP; const k = C.coarse ? 0.3 : 0.45, cv = document.createElement('canvas'); cv.width = N.M.sx * k; cv.height = N.M.sz * k; const g = cv.getContext('2d'), X = x => (x + N.M.sx / 2) * k, Z = z => (z + N.M.sz / 2) * k, poly = p => { g.beginPath(); for (let i = 0; i < p.length; i += 2) i ? g.lineTo(X(p[i]), Z(p[i + 1])) : g.moveTo(X(p[i]), Z(p[i + 1])); };
    g.fillStyle = '#171c24'; g.fillRect(0, 0, cv.width, cv.height); if (N.M.env) { g.fillStyle = '#1d3a2a'; for (const a of N.M.env.green) { poly(a.p); g.fill(); } } g.lineCap = g.lineJoin = 'round'; for (const c of [5, 4, 3, 2, 1, 0]) for (const r of N.roads) if (r.ok && r.c === c) { g.strokeStyle = ['#c8ced8', '#c8ced8', '#b4bbc7', '#8f98a6', '#5a6372', '#3b4350'][c]; g.lineWidth = Math.max(1.2, r.w * k * 0.95); poly(r.p); g.stroke(); } return MAP = { M: N.M, cv, k }; }
  function drawMap(g, w, h, c, dpr) { const m = cityMap(), R = 330, s = w / (2 * R) / m.k; g.save(); g.fillStyle = '#171c24'; g.fillRect(0, 0, w, h); g.translate(w / 2, h * 0.6); g.rotate(c.psi - Math.PI / 2); g.scale(s, s); g.imageSmoothingQuality = 'high'; g.drawImage(m.cv, -(c.x + N.M.sx / 2) * m.k, -(c.z + N.M.sz / 2) * m.k); g.scale(1 / s, 1 / s); const u = w / (2 * R), pt = (x, z) => [(x - c.x) * u, (z - c.z) * u];
    if (D.R && D.show) { const P = D.R.P; g.strokeStyle = '#3ddc84'; g.lineWidth = 3 * dpr; g.lineCap = 'round'; g.beginPath(); for (let i = D.R.i; i < P.n; i += 4) { const [a, b] = pt(P.x[i], P.z[i]); i === D.R.i ? g.moveTo(a, b) : g.lineTo(a, b); } g.stroke(); }
    g.fillStyle = 'rgba(255,255,255,.55)'; for (const o of TR.cars) if (o.on) { const [a, b] = pt(o.x, o.z); g.beginPath(); g.arc(a, b, 1.6 * dpr, 0, 7); g.fill(); } g.restore();
    g.save(); g.translate(w / 2, h * 0.6); g.fillStyle = '#57c4ff'; g.strokeStyle = '#04131d'; g.lineWidth = 1.5 * dpr; g.beginPath(); g.moveTo(0, -8 * dpr); g.lineTo(5.5 * dpr, 6 * dpr); g.lineTo(0, 3 * dpr); g.lineTo(-5.5 * dpr, 6 * dpr); g.closePath(); g.fill(); g.stroke(); g.restore();
    const na = c.psi - Math.PI / 2, nx = w - 14 * dpr, ny = 14 * dpr; g.save(); g.translate(nx, ny); g.rotate(na); g.fillStyle = '#e9edf3'; g.font = `700 ${10 * dpr}px sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.beginPath(); g.moveTo(0, -9 * dpr); g.lineTo(4 * dpr, 2 * dpr); g.lineTo(-4 * dpr, 2 * dpr); g.closePath(); g.fill(); g.restore(); }

  function open(M) { N = network(M); findZebras(); samples(); return N; } // before the world is built: trees keep off the streets
  function init(ctx, later) { C = ctx; B = { map: new Map(), t: 0, want: [], job: null }; D.R = null; D.seen = null; MT = null; N.bays = null; PK.grp = null; PK.near = []; PK.moved.length = 0; KIN.length = 0; surfaces(later); }
  function tick(dt, c) { if (!C || !B) return; time += dt; const m = TR.me; m.x = c.x; m.z = c.z; m.hx = Math.cos(c.psi); m.hz = -Math.sin(c.psi); m.v = c.vx; if (KIN.length) kinStep(Math.min(dt, 0.05)); traffic(Math.min(dt, 0.1), C.grp); parked(dt, C.grp); }
  function update(dt, c, show) { if (!C || !B) return; tick(dt, c); D.show = show; dress(dt); }
  window.TGPRoam = { open, init, update, tick, gap, onRoad: (x, z, m) => { if (N && C) return onRoad(x, z, m); return false; }, near: (x, z, m) => near(N, x, z).some(s => off(s, x, z)[0] < s.r.hw + m), street, drive, spot, hit, drawMap, light, route, line, band, bays, parked: PK, get net() { return N; }, get blocks() { return B; }, traffic: TR, D, kin: KIN, body: PB, reset() { D.R = null; D.stuck = 0; D.delta = 0; unhit(); }, get time() { return time; } };
})();

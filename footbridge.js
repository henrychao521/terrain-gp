/* Covered footbridges, the roofed walkway beside them and the lantern street lamps of a station forecourt, from
   data/street_facts/footbridges.json (routes: OpenStreetMap; shapes and colours read off street photos). One merged mesh with
   vertex colours, nothing collides. TGPFootbridge.build({ grp, data, sx, z0, H(x, z), blocked(x, z) }), z0: from the origin to the north border: blocked says where
   no column may stand (a carriageway, inside a building). */
window.TGPFootbridge = (() => {
  'use strict';
  const T = THREE, lin = h => { const c = new T.Color(h).convertSRGBToLinear(); return [c.r, c.g, c.b]; };
  const STEEL = lin(0x7f888e), DARK = lin(0x4b5156), DECK = lin(0x70767b), RED = lin(0xb8382c), PALE = lin(0xd9d6cc), FRAME = lin(0x2f3336), GLASS = lin(0x2a3238), POST = lin(0x3a3d40), LANT = lin(0xc0281e);
  function build({ grp, data, sx, z0: north, H, blocked = () => false }) {
    if (!data) return null; const P = [], C = [], N = [];
    const tri = (a, b, c, k) => { const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]], n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1; for (const p of [a, b, c]) { P.push(p[0], p[1], p[2]); C.push(k[0], k[1], k[2]); N.push(n[0] / l, n[1] / l, n[2] / l); } };
    const quad = (a, b, c, d, k) => { tri(a, b, c, k); tri(a, c, d, k); };
    // a box along a line a -> b (world x, y, z), w across, h up from the line
    const beam = (a, b, w, h, k) => { const dx = b[0] - a[0], dz = b[2] - a[2], l = Math.hypot(dx, dz) || 1, px = -dz / l * w / 2, pz = dx / l * w / 2;
      const q = (p, s, y) => [p[0] + px * s, p[1] + y, p[2] + pz * s], c = [q(a, -1, 0), q(a, 1, 0), q(b, 1, 0), q(b, -1, 0), q(a, -1, h), q(a, 1, h), q(b, 1, h), q(b, -1, h)];
      for (const [i, j, m, n] of [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]) { tri(c[i], c[m], c[j], k); tri(c[i], c[n], c[m], k); } };
    const post = (x, y0, z, w, h, k) => beam([x - w / 2, y0, z], [x + w / 2, y0, z], w, h, k);
    const w2 = ([X, Y]) => [X - sx / 2, north - Y];
    // points every `step` m along a polyline of world [x, z]
    const walk = (pts, step) => { const out = []; for (let i = 0; i + 1 < pts.length; i++) { const [x0, z0] = pts[i], [x1, z1] = pts[i + 1], l = Math.hypot(x1 - x0, z1 - z0), n = Math.max(1, Math.round(l / step)); for (let j = 0; j < n; j++) out.push([x0 + (x1 - x0) * j / n, z0 + (z1 - z0) * j / n, i]); } out.push([...pts[pts.length - 1], pts.length - 2]); return out; };
    for (const d of data.decks || []) { // deck on columns, open rails, a roof of red awning panels
      const pts = d.p.map(w2), w = d.w || 4, base = Math.max(...pts.map(p => H(p[0], p[1]))) + (d.h || 5.5), S = walk(pts, 4);
      for (let i = 0; i + 1 < S.length; i++) {
        const a = S[i], b = S[i + 1], A = [a[0], base, a[1]], B = [b[0], base, b[1]], dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1, ux = dx / l, uz = dz / l, nx = -uz, nz = ux;
        beam([A[0], base - 0.5, A[2]], [B[0], base - 0.5, B[2]], w, 0.3, DECK);
        for (const s of [-1, 1]) { const o = s * (w / 2 - 0.1), e = p => [p[0] + nx * o, p[1], p[2] + nz * o], a1 = e(A), b1 = e(B);
          beam([a1[0], base - 0.5, a1[2]], [b1[0], base - 0.5, b1[2]], 0.2, 1.45, STEEL); // through girder: its top is the handrail
          post(a1[0], base + 0.9, a1[2], 0.16, 2.3, STEEL); beam([a1[0], base + 3.05, a1[2]], [b1[0], base + 3.05, b1[2]], 0.18, 0.18, STEEL);
          if (d.roof !== 'none') { const g = 0.2, p0 = [a1[0] + ux * g, 0, a1[2] + uz * g], p1 = [b1[0] - ux * g, 0, b1[2] - uz * g], out = s * 0.55, inn = -s * 0.35; // an awning panel to each bay
            quad([p0[0] + nx * out, base + 3.0, p0[2] + nz * out], [p1[0] + nx * out, base + 3.0, p1[2] + nz * out], [p1[0] + nx * inn, base + 4.45, p1[2] + nz * inn], [p0[0] + nx * inn, base + 4.45, p0[2] + nz * inn], RED); } }
        if (d.roof !== 'none') beam([A[0], base + 4.4, A[2]], [B[0], base + 4.4, B[2]], Math.max(0.6, w - 0.8), 0.08, PALE);
      }
      let last = -99, run = 0; // columns: where the ground is free, no more than 16 m apart where it can be helped
      for (let i = 0; i < S.length; i++) { if (i) run += Math.hypot(S[i][0] - S[i - 1][0], S[i][1] - S[i - 1][1]);
        if (run - last < 11 || blocked(S[i][0], S[i][1])) continue; last = run; const g = H(S[i][0], S[i][1]);
        if (w > 7) { const j = Math.min(i, S.length - 2), dx = S[j + 1][0] - S[j][0], dz = S[j + 1][1] - S[j][1], l = Math.hypot(dx, dz) || 1; for (const s of [-1, 1]) post(S[i][0] - dz / l * s * (w / 2 - 1.2), g, S[i][1] + dx / l * s * (w / 2 - 1.2), 0.8, base - 0.5 - g, STEEL); }
        else post(S[i][0], g, S[i][1], 0.9, base - 0.5 - g, STEEL); }
    }
    for (const t of data.towers || []) { // round glazed stair tower
      const [x, z] = w2(t.p), r = t.r || 3.3, g = H(x, z), h = t.h || 10, m = 14, ring = y => Array.from({ length: m }, (_, i) => [x + Math.cos(i / m * 6.2832) * r, y, z + Math.sin(i / m * 6.2832) * r]);
      const lo = ring(g), hi = ring(g + h), top = ring(g + h + 0.35).map(p => [x + (p[0] - x) * 1.06, p[1], z + (p[2] - z) * 1.06]), cap = ring(g + h).map(p => [x + (p[0] - x) * 1.06, p[1], z + (p[2] - z) * 1.06]);
      for (let i = 0; i < m; i++) { const j = (i + 1) % m; tri(lo[i], hi[j], lo[j], GLASS); tri(lo[i], hi[i], hi[j], GLASS); tri(cap[i], top[j], cap[j], FRAME); tri(cap[i], top[i], top[j], FRAME); tri([x, g + h + 0.35, z], top[j], top[i], FRAME);
        post(lo[i][0], g, lo[i][2], 0.16, h, FRAME); }
      for (let y = 2.6; y < h; y += 2.6) { const q = ring(g + y), q2 = ring(g + y + 0.14); for (let i = 0; i < m; i++) { const j = (i + 1) % m, o = p => [x + (p[0] - x) * 1.015, p[1], z + (p[2] - z) * 1.015]; tri(o(q[i]), o(q2[j]), o(q[j]), FRAME); tri(o(q[i]), o(q2[i]), o(q2[j]), FRAME); } }
    }
    for (const s of data.stairs || []) { // a flight from the ground (first point) up to a deck (last point)
      const [a, b] = s.p.map(w2), g = H(a[0], a[1]), top = H(b[0], b[1]) + (s.h || 5.5), w = s.w || 2.4, n = 6;
      for (let i = 0; i < n; i++) { const f0 = i / n, f1 = (i + 1) / n, p = f => [a[0] + (b[0] - a[0]) * f, g + (top - g) * f, a[1] + (b[1] - a[1]) * f], A = p(f0), B = p(f1);
        const dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1, nx = -dz / l * w / 2, nz = dx / l * w / 2;
        quad([A[0] - nx, A[1], A[2] - nz], [A[0] + nx, A[1], A[2] + nz], [B[0] + nx, B[1], B[2] + nz], [B[0] - nx, B[1], B[2] - nz], DECK);
        for (const q of [-1, 1]) quad([A[0] + nx * q, A[1], A[2] + nz * q], [B[0] + nx * q, B[1], B[2] + nz * q], [B[0] + nx * q, B[1] + 1.1, B[2] + nz * q], [A[0] + nx * q, A[1] + 1.1, A[2] + nz * q], STEEL); }
      const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; if (!blocked(mid[0], mid[1])) post(mid[0], H(mid[0], mid[1]), mid[1], 0.5, (top - g) / 2 - 0.2, STEEL);
    }
    for (const c of data.canopies || []) { // roofed walkway at street level: dark steel posts and a flat roof
      const pts = c.p.map(w2), w = c.w || 3, h = c.h || 3.6, S = walk(pts, 5);
      for (let i = 0; i + 1 < S.length; i++) { const a = S[i], b = S[i + 1], ya = H(a[0], a[1]) + h, yb = H(b[0], b[1]) + h, dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1, nx = -dz / l, nz = dx / l;
        beam([a[0], ya, a[1]], [b[0], yb, b[1]], w + 0.5, 0.28, FRAME);
        for (const s of [-1, 1]) post(a[0] + nx * s * w / 2, ya - h, a[1] + nz * s * w / 2, 0.2, h, FRAME); }
    }
    for (const q of data.lanterns || []) { // street lamp with a red six-sided lantern
      const [x, z] = w2(q), g = H(x, z), m = 6, r = 0.45, ring = y => Array.from({ length: m }, (_, i) => [x + Math.cos(i / m * 6.2832) * r, y, z + Math.sin(i / m * 6.2832) * r]);
      post(x, g, z, 0.16, 4.6, POST); const lo = ring(g + 4.6), hi = ring(g + 5.6);
      for (let i = 0; i < m; i++) { const j = (i + 1) % m; tri(lo[i], hi[j], lo[j], LANT); tri(lo[i], hi[i], hi[j], LANT); tri([x, g + 5.75, z], hi[j], hi[i], POST); tri([x, g + 4.5, z], lo[i], lo[j], POST); }
    }
    if (!P.length) return null;
    const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(P, 3)); geo.setAttribute('color', new T.Float32BufferAttribute(C, 3)); geo.setAttribute('normal', new T.Float32BufferAttribute(N, 3));
    const mesh = new T.Mesh(geo, new T.MeshLambertMaterial({ vertexColors: true, side: T.DoubleSide })); mesh.castShadow = true; mesh.receiveShadow = true; mesh.name = 'footbridges'; grp.add(mesh); return mesh;
  }
  return { build };
})();

/* Scooters parked in rows along the shop fronts, as they stand in every Taipei street. TGPKerb.build(ctx) for a new track,
   update(camera) hides the far ones. Drawn as instances in 100 m pieces, so only the rows in view cost anything.
   Nothing here is on a carriageway (ctx.free) or collides. */
window.TGPKerb = (() => {
  'use strict';
  const T = THREE; let G = null, A = null;
  const lin = h => new T.Color(h).convertSRGBToLinear(), rng = a => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  // mostly dark, white and grey, with the odd coloured one
  const COLORS = [0x17181a, 0x1d1f22, 0x26282b, 0x34373b, 0xd9dad6, 0xc9ccca, 0x8d9296, 0x6a6f74, 0x1b2638, 0x4a1518, 0x7d1d20, 0x20303f, 0x3b4a44, 0xb9b09a, 0x2b2422, 0x8a9aa3].map(lin);

  // a step-through scooter, 1.75 m long, nose to +x: bodywork from side profiles with rounded shoulders, one geometry with vertex
  // colours: white where the instance colour shows, dark for tyres, seat and trim
  function scooter() {
    if (G) return G; const P = [], C = [], N = [];
    const tri = (a, b, c, k) => { const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]], n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1; for (const p of [a, b, c]) { P.push(...p); C.push(...k); N.push(n[0] / l, n[1] / l, n[2] / l); } };
    const quad = (a, b, c, d, k) => { tri(a, b, c, k); tri(a, c, d, k); };
    // sections along a spine: [x, y, half width, half height, lean]; eight-sided, closed at both ends
    const loft = (S, k, m = 8) => { const R = S.map(([x, y, w, h, l = 0]) => Array.from({ length: m }, (_, i) => { const t = (i + 0.5) / m * 2 * Math.PI, c = Math.cos(t), s = Math.sin(t), e = 0.72; const dy = Math.sign(s) * Math.abs(s) ** e * h; return [x + dy * l, y + dy, Math.sign(c) * Math.abs(c) ** e * w]; }));
      const f0 = P.length; for (let i = 0; i + 1 < R.length; i++) for (let j = 0; j < m; j++) { const q = (j + 1) % m; quad(R[i][j], R[i + 1][j], R[i + 1][q], R[i][q], k); } // sections run from tail to nose (x up)
      const cap = (r, f) => { for (let j = 1; j + 1 < m; j++) f ? tri(r[0], r[j + 1], r[j], k) : tri(r[0], r[j], r[j + 1], k); }; cap(R[0], false); cap(R[R.length - 1], true); return dz => { for (let i = f0 + 2; i < P.length; i += 3) P[i] += dz; }; };
    const W = [1, 1, 1], D = [0.018, 0.018, 0.02], S = [0.03, 0.028, 0.028], M = [0.09, 0.09, 0.095], L = [0.75, 0.75, 0.7], RD = [0.35, 0.02, 0.02];
    const wheel = (x, r, w) => { const m = 12; for (let i = 0; i < m; i++) { const a = i / m * 2 * Math.PI, b = (i + 1) / m * 2 * Math.PI, p = (t, q, z) => [x + Math.cos(t) * q, r + Math.sin(t) * q, z]; quad(p(a, r, w), p(a, r, -w), p(b, r, -w), p(b, r, w), D); for (const s of [1, -1]) { const f = (q, t) => p(t, q, s * w), o = [f(r, a), f(r, b), f(r * 0.6, b), f(r * 0.6, a)]; s > 0 ? quad(...o, D) : quad(...o.reverse(), D); const h = [[x, r, s * w * 0.8], f(r * 0.6, a), f(r * 0.6, b)]; s > 0 ? tri(h[0], h[1], h[2], M) : tri(h[0], h[2], h[1], M); } } };
    wheel(0.62, 0.23, 0.05); wheel(-0.58, 0.23, 0.055);
    loft([[-0.86, 0.72, 0.06, 0.04], [-0.72, 0.68, 0.13, 0.1], [-0.42, 0.62, 0.17, 0.15], [-0.12, 0.55, 0.16, 0.17], [0.02, 0.44, 0.12, 0.12]], W); // tail and side panels
    loft([[-0.76, 0.8, 0.09, 0.03], [-0.55, 0.81, 0.14, 0.045], [-0.2, 0.77, 0.14, 0.045], [0.0, 0.74, 0.08, 0.03]], S); // seat
    loft([[-0.1, 0.27, 0.13, 0.05], [0.2, 0.26, 0.15, 0.045], [0.4, 0.28, 0.13, 0.05]], S); // footboard
    loft([[0.33, 0.62, 0.15, 0.31, -0.25], [0.4, 0.63, 0.18, 0.32, -0.25], [0.5, 0.64, 0.12, 0.21, -0.25], [0.56, 0.64, 0.05, 0.08, -0.25]], W); // leg shield and nose
    loft([[0.44, 0.44, 0.075, 0.03], [0.62, 0.49, 0.08, 0.03], [0.8, 0.42, 0.06, 0.025]], W); // front mudguard
    loft([[0.2, 0.98, 0.1, 0.05], [0.32, 1.0, 0.15, 0.07], [0.42, 0.97, 0.1, 0.05]], W); // headset
    for (const s of [1, -1]) { quad([0.24, 1.0, s * 0.12], [0.28, 1.0, s * 0.12], [0.24, 1.02, s * 0.34], [0.2, 1.02, s * 0.34], D); quad([0.2, 1.02, s * 0.34], [0.24, 1.02, s * 0.34], [0.28, 1.0, s * 0.12], [0.24, 1.0, s * 0.12], D); // grips
      loft([[0.24, 1.17, 0.045, 0.028], [0.26, 1.17, 0.04, 0.024]], D, 6)(s * 0.24); // mirrors
      quad([0.25, 1.01, s * 0.2], [0.265, 1.01, s * 0.2], [0.265, 1.16, s * 0.24], [0.25, 1.16, s * 0.24], D); quad([0.25, 1.16, s * 0.24], [0.265, 1.16, s * 0.24], [0.265, 1.01, s * 0.2], [0.25, 1.01, s * 0.2], D); }
    loft([[0.41, 0.97, 0.07, 0.035], [0.435, 0.97, 0.06, 0.03]], L, 6); loft([[-0.89, 0.7, 0.07, 0.03], [-0.85, 0.7, 0.08, 0.035]], RD, 6); // lamps
    quad([-0.9, 0.36, -0.08], [-0.9, 0.36, 0.08], [-0.87, 0.52, 0.08], [-0.87, 0.52, -0.08], L); quad([-0.87, 0.52, -0.08], [-0.87, 0.52, 0.08], [-0.9, 0.36, 0.08], [-0.9, 0.36, -0.08], L); // number plate, blank
    loft([[-0.75, 0.3, 0.045, 0.045], [-0.3, 0.27, 0.05, 0.05]], M, 6)(0.13); // exhaust
    smooth(P, N); const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('color', new T.Float32BufferAttribute(C, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.computeBoundingSphere();
    return G = g;
  }
  function smooth(P, N) { // bodywork is rounded: faces that meet at less than 65 degrees share their normals
    const at = new Map(), n = P.length / 3, O = N.slice(); for (let i = 0; i < n; i++) { const k = P.slice(i * 3, i * 3 + 3).map(v => Math.round(v * 2000)).join(); at.has(k) ? at.get(k).push(i) : at.set(k, [i]); }
    for (const l of at.values()) for (const i of l) { let x = 0, y = 0, z = 0; for (const j of l) if (O[i * 3] * O[j * 3] + O[i * 3 + 1] * O[j * 3 + 1] + O[i * 3 + 2] * O[j * 3 + 2] > 0.42) { x += O[j * 3]; y += O[j * 3 + 1]; z += O[j * 3 + 2]; } const s = Math.hypot(x, y, z) || 1; N[i * 3] = x / s; N[i * 3 + 1] = y / s; N[i * 3 + 2] = z / s; }
  }
  // body colour only on the white parts: r128 multiplies vertex and instance colours everywhere, so dark parts simply stay dark
  function material() { return new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.42, metalness: 0.05, envMapIntensity: 0.9 }); }
  const place = (list, H) => { const m = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler(), p = new T.Vector3(), one = new T.Vector3(1, 1, 1); return (im, i) => { const [x, z, yaw, c] = list[i]; e.set(0.09, yaw, 0, 'YXZ'); q.setFromEuler(e); p.set(x, H(x, z), z); m.compose(p, q, one); im.setMatrixAt(i, m); im.setColorAt(i, COLORS[c]); }; }; // leaning on its stand
  function meshes(list, H, grp, mat) {
    const cells = new Map(), out = []; for (const s of list) { const k = Math.floor(s[0] / 100) + ',' + Math.floor(s[1] / 100); cells.has(k) ? cells.get(k).push(s) : cells.set(k, [s]); }
    for (const l of cells.values()) { const im = new T.InstancedMesh(scooter(), mat, l.length), f = place(l, H); for (let i = 0; i < l.length; i++) f(im, i); im.receiveShadow = true; im.castShadow = true; TGPStreet.bound(im); im.userData.kerb = true; grp.add(im); out.push(im); } return out;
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
  function update(cam) { if (!A) return; for (const m of A.ms) { const s = m.geometry.boundingSphere; m.visible = Math.hypot(cam.position.x - s.center.x, cam.position.z - s.center.z) - s.radius < A.far; } }
  return { build, clear() { A = null; }, update, scooter, material, COLORS, get stats() { return A && { n: A.n, pieces: A.ms.length, tris: G.attributes.position.count / 3 }; } };
})();

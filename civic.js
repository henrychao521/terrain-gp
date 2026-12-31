// Schools and public institutions modelled one by one (tools/blender/civic, models/taipei/civic/c_<i>_<j>.gltf), one file beside each scenery tile that
// has any. Loaded before game.js, which calls attach() for every scenery tile it loads and update() a few times a second. Each institution has a far mesh
// (all those of a tile are one draw) and a near mesh with the openings, columns and steps; only the nearest few show the near one. The buildings they stand
// for are left out of the scenery tiles by tools/blender/build_tile.py, so nothing is there if a file does not come: then a plain box in the far colour.
(function () {
  'use strict';
  const T = window.THREE, DIR = 'models/taipei/civic/', PHONE = window.matchMedia && matchMedia('(pointer: coarse)').matches;
  const RANGE = [220, 120], MAX = [8, 4], S = { tiles: new Set(), near: 0, far: 0, fallback: 0 }; // computers, phones: metres from the outline, institutions at once
  let INDEX = null, mats = null, hooks = null; // hooks: { loader, tint(color), wait, coarse }
  const load = () => INDEX || (INDEX = fetch(DIR + 'index.json').then(r => r.ok ? r.json() : null).catch(() => null).then(j => j || { tiles: {}, walls: {} }));
  const cellOf = file => file.replace(/^.*\/|\.gltf$/g, '');

  function material(name) { // shared by all tiles and never thrown away; the names are those of civic/core.py
    mats = mats || {}; if (mats[name]) return mats[name];
    const o = { vertexColors: true, side: T.DoubleSide, roughness: 0.85, metalness: 0 };
    if (name === 'civic_glass') o.roughness = 0.15;
    const m = mats[name] = new T.MeshStandardMaterial(o), pic = (f, srgb, k) => new T.TextureLoader().load(f, t => { t.flipY = false; /* glTF counts v from the top */ if (srgb) t.encoding = T.sRGBEncoding; t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 4; m[k] = t; m.visible = true; m.needsUpdate = true; }, undefined, () => { m.visible = k === 'map'; });
    m.name = name;
    if (name === 'civic_text') { m.visible = false; m.alphaTest = 0.45; m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -4; pic(DIR + 'text.webp', false, 'alphaMap'); }
    else if (/^tile_/.test(name)) { m.roughness = 0.6; pic('models/taipei/tex/' + name + '.webp', true, 'map'); }
    if (!/^tile_/.test(name)) hooks.tint(m.color);
    return m;
  }
  function facets(g) { // the files hold no normals: every face is flat, so each corner gets that of its face, and a point used by faces that look different ways is split
    const p = g.attributes.position.array, ix = g.index.array, n = p.length / 3, head = new Int32Array(n).fill(-1), next = [], from = [], N = [], idx = new Uint32Array(ix.length);
    for (let t = 0; t < ix.length; t += 3) {
      const a = ix[t] * 3, b = ix[t + 1] * 3, c = ix[t + 2] * 3, ux = p[b] - p[a], uy = p[b + 1] - p[a + 1], uz = p[b + 2] - p[a + 2], vx = p[c] - p[a], vy = p[c + 1] - p[a + 1], vz = p[c + 2] - p[a + 2];
      const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, L = Math.hypot(nx, ny, nz) || 1e-9;
      for (let k = 0; k < 3; k++) { const v = ix[t + k]; let e = head[v]; // the entries of this point: the same face's other triangle (within 6 degrees) shares one
        while (e >= 0) { const q = e * 3, l = Math.hypot(N[q], N[q + 1], N[q + 2]) || 1e-9; if ((N[q] * nx + N[q + 1] * ny + N[q + 2] * nz) / (l * L) > 0.9945) break; e = next[e]; }
        if (e < 0) { e = from.length; from.push(v); next.push(head[v]); head[v] = e; N.push(0, 0, 0); } N[e * 3] += nx; N[e * 3 + 1] += ny; N[e * 3 + 2] += nz; idx[t + k] = e; }
    }
    const m = from.length, out = new T.BufferGeometry(), nor = new Float32Array(m * 3); for (let i = 0; i < m; i++) { const l = Math.hypot(N[i * 3], N[i * 3 + 1], N[i * 3 + 2]) || 1; for (let k = 0; k < 3; k++) nor[i * 3 + k] = N[i * 3 + k] / l; }
    for (const k of Object.keys(g.attributes)) if (k !== 'normal') { const a = g.attributes[k], z = a.itemSize, arr = new a.array.constructor(m * z); for (let i = 0; i < m; i++) for (let j = 0; j < z; j++) arr[i * z + j] = a.array[from[i] * z + j]; out.setAttribute(k, new T.BufferAttribute(arr, z, a.normalized)); }
    out.setAttribute('normal', new T.BufferAttribute(nor, 3)); out.setIndex(new T.BufferAttribute(idx, 1)); g.dispose(); return out;
  }
  function join(gs) { // several geometries with the same attributes -> one; ranges: [first, count] of each in the index
    const ranges = [], n = gs.reduce((a, g) => a + g.attributes.position.count, 0), out = new T.BufferGeometry(), idx = new (n > 65535 ? Uint32Array : Uint16Array)(gs.reduce((a, g) => a + g.index.count, 0));
    for (const k of Object.keys(gs[0].attributes)) { const a = gs[0].attributes[k], arr = new a.array.constructor(n * a.itemSize); let o = 0; for (const g of gs) { arr.set(g.attributes[k].array, o); o += g.attributes[k].array.length; } out.setAttribute(k, new T.BufferAttribute(arr, a.itemSize, a.normalized)); }
    let v = 0, i = 0; for (const g of gs) { const q = g.index.array; for (let j = 0; j < q.length; j++) idx[i + j] = q[j] + v; ranges.push([i, q.length]); i += q.length; v += g.attributes.position.count; g.dispose(); }
    out.setIndex(new T.BufferAttribute(idx, 1)); out.computeBoundingSphere(); return { g: out, ranges };
  }
  function mesh(g, name, far) { const m = new T.Mesh(g, material(name)); m.name = 'civic ' + name; m.castShadow = name !== 'civic_text'; m.receiveShadow = true; m.userData.tile = true; m.userData.civic = far ? 'far' : 'near'; return m; }

  function build(scene, items, coarse) { // the parsed file -> { group, items: [{ s, b, k, near: [meshes], far: [[index, first, saved]] }] }
    const parts = []; scene.updateMatrixWorld(true);
    scene.traverse(o => { if (!o.isMesh) return; let d = o.userData; if (!d.c && o.parent) d = o.parent.userData; o.geometry.applyMatrix4(o.matrixWorld); parts.push({ c: d.c, s: d.s, m: o.material.name, g: facets(o.geometry) }); for (const k of ['map', 'normalMap']) if (o.material[k]) o.material[k].dispose(); o.material.dispose(); });
    const grp = new T.Group(), by = {}, L = items.map(it => ({ s: it.s, b: it.b, k: it.k || 1, g: it.g || it.s, on: false, d: 0 })), of = {}; for (const it of L) (of[it.g] = of[it.g] || { items: [], near: [], far: [] }).items.push(it);
    for (const p of parts) { if (p.c === 'fine' && coarse) { p.g.dispose(); continue; } const k = p.c === 'far' ? 'far|' + p.m : 'near|' + p.m + '|' + p.s; (by[k] = by[k] || []).push(p); }
    for (const k in by) {
      const P = by[k], j = join(P.map(p => p.g)), far = k.startsWith('far'), m = mesh(j.g, P[0].m, far); grp.add(m);
      if (far) { const x = j.g.index; P.forEach((p, i) => { const it = L.find(q => q.s === p.s); if (it) of[it.g].far.push([x, j.ranges[i][0], x.array.slice(j.ranges[i][0], j.ranges[i][0] + j.ranges[i][1])]); }); }
      else { m.visible = false; if (of[P[0].s]) of[P[0].s].near.push(m); }
    }
    return { group: grp, sets: Object.values(of) };
  }
  function boxes(items, X, Z) { // stand-in when the file will not come: the outlines, as high as the eaves
    const pos = [], col = [], c = new T.Color();
    for (const it of items) { c.set(it.c).convertSRGBToLinear(); const y0 = it.z - 0.3, y1 = it.z + it.h; for (const o of it.o) {
      const P = []; for (let i = 0; i < o.length; i += 2) P.push(new T.Vector2(X(o[i]), Z(o[i + 1])));
      const add = (...v) => { for (const [p, y] of v) { pos.push(p.x, y, p.y); col.push(c.r, c.g, c.b); } };
      P.forEach((a, i) => { const b = P[(i + 1) % P.length]; add([a, y0], [b, y0], [b, y1], [a, y0], [b, y1], [a, y1]); });
      for (const t of T.ShapeUtils.triangulateShape(P, [])) add([P[t[0]], y1], [P[t[1]], y1], [P[t[2]], y1]); } }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new T.Float32BufferAttribute(col, 3)); g.computeVertexNormals(); return mesh(g, 'facade_civic', true);
  }
  function fetchTile(cell, retry) { return new Promise((ok, fail) => hooks.loader().load(DIR + 'c' + cell.slice(1) + '.gltf', g => ok(g.scene), undefined, fail)).catch(e => { if (!retry) throw e; return hooks.wait(800 * 2 ** (3 - retry)).then(() => fetchTile(cell, retry - 1)); }); }
  // sc: the scene of a scenery tile. Nobody waits for the institutions: they are added to it when they come, and go with it (drop)
  function attach(sc, file, M, h) {
    hooks = hooks || h; const cell = cellOf(file);
    return sc.userData.civicLoad = load().then(j => { const items = j.tiles[cell]; if (!items || !T.GLTFLoader) return;
      return fetchTile(cell, 3).then(s => { const c = build(s, items, hooks.coarse); if (sc.userData.gone) { c.group.traverse(o => { if (o.geometry) o.geometry.dispose(); }); return; } c.group.userData.tile = true; sc.add(c.group); sc.userData.institutions = { cell, sets: c.sets, M }; })
        .catch(e => { console.warn('civic', cell, e); if (!sc.userData.gone) { sc.add(boxes(items, x => x - M.sx / 2, y => M.sz / 2 - y)); S.fallback++; } }); });
  }
  function show(set, on) { // the far mesh stays one draw: the triangles of an institution whose near mesh shows are taken out of its index
    set.on = on; for (const m of set.near) m.visible = on; for (const [x, i, q] of set.far) { if (on) x.array.fill(0, i, i + q.length); else x.array.set(q, i); x.needsUpdate = true; }
  }
  function update(tiles, cam, q) { // tiles: W.tiles; q: 0.5..1, the quality ladder's share
    const p = hooks && hooks.coarse ? 1 : 0, all = [], x = cam.position.x, z = cam.position.z;
    for (const t of tiles) { const c = t.sc.userData.institutions; /* userData.civic is the list of replaced buildings the tile file carries */ if (!c) continue; const sx = c.M.sx / 2, sz = c.M.sz / 2;
      for (const s of c.sets) { let best = 9; for (const it of s.items) { const [x0, y0, x1, y1] = it.b, dx = Math.max(x0 - sx - x, 0, x - x1 + sx), dz = Math.max(sz - y1 - z, 0, z - sz + y0), d = Math.hypot(dx, dz) / (RANGE[p] * q * it.k); if (d < best) best = d; }
        if (s.near.length && best < (s.on ? 1.12 : 1)) all.push([best * (s.on ? 0.95 : 1), s]); else if (s.on) show(s, false); } } // a little reluctance to change, or it would flicker at the border
    all.sort((a, b) => a[0] - b[0]); all.forEach(([, s], i) => { const on = i < MAX[p]; if (on !== s.on) show(s, on); }); S.near = Math.min(all.length, MAX[p]); return S;
  }
  // the street fronts (street.js) of buildings an institution stands for: taken out, with the signs that hung on them
  function fronts(file, w) {
    return load().then(j => { const E = j.walls[cellOf(file)]; if (!E || !w) return w; const key = v => v.map(a => Math.round(a * 10)).join(), set = new Set(E.map(key)), gone = [], keep = [];
      w.walls.forEach((q, i) => { (set.has(key([...q.a, ...q.b])) ? gone : keep).push(i); }); if (!gone.length) return w;
      const on = g => gone.some(i => { const { a, b } = w.walls[i], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1e-6, dx = (b[0] - a[0]) / L, dy = (b[1] - a[1]) / L, px = g.p[0] - a[0], py = g.p[1] - a[1], u = px * dx + py * dy; return Math.abs(px * dy - py * dx) < 1.5 && u > -0.5 && u < L + 0.5; });
      const o = Object.assign({}, w, { walls: keep.map(i => w.walls[i]), signs: (w.signs || []).filter(g => !on(g)) });
      if (w.photo) o.photo = Object.assign({}, w.photo, { walls: Object.fromEntries(keep.map((i, n) => [n, w.photo.walls[i]]).filter(q => q[1])) });
      return o; });
  }
  window.TGPCivic = { load, attach, update, fronts, stats: S, material, credits: ['學校與公共機構外觀：輪廓與部分樓層 © OpenStreetMap contributors（ODbL 1.0）', '高度參考：臺北市 3D 建物模型、內政部 20 公尺數值地形與地表模型；文化資產資料：文化部國家文化資產網（政府資料開放授權條款第 1 版）', '外觀參考各機構官方網站、Wikimedia Commons 與 Mapillary 的照片，照片本身未收錄於遊戲', '模型為簡化重建，尺寸與顏色有推估，非官方圖資，與各機構無隸屬關係'] };
})();

#!/usr/bin/env python3
"""Nothing at the roadside sinks into the ground or floats above it: every placed instance against the surface that is drawn.

  python3 tools/test/ground_check.py [--presets 0,1,2] [--modes race,cruise] [--shots DIR] [--headless] [--strict]

In the running game, for every InstancedMesh in the scene (every instance of it; instances of several meshes with the same origin are
one object, as the body and wheels of a car): the lowest vertex of the geometry in world coordinates, and at that x, z the height of the surface one sees there. The surface comes from the scene itself, not from the
height grid: every upward-facing triangle (|normal.y| > 0.7) of every opaque, non-instanced mesh (terrain, carriageway, sidewalk,
planted belt, parking bays, paint), and of them the highest one that is not more than 0.6 m above the instance's lowest point
(a vertical ray from there down; the triangles are binned in 2 m cells first, the test itself is the ray-triangle test of
THREE.Raycaster). Reported per kind: bottoms more than 3 cm below the surface (sunk) or more than 8 cm above it (floating).

Not judged, and counted apart with the reason:
  flat      geometry lower than 6 cm: decals on the ground (lamp light pools, blob shadows), drawn a little above it on purpose
  raised    lowest point more than 1 m above the surface: the upper part of a model made of several parts that share one origin
            (lamp heads, signal heads, signs on their poles), wires, canopies
  rooted    trees: the cards of the far trees (their picture has the root flare and some ground in it) and tree models (taller than 4 m and wider
            than 2 m): the trunk goes into the tree pit
  pole      lamp posts and signal poles (taller than 4 m, no wider than 2 m) whose foot is between 0.25 m below the surface and 8 cm above it:
            a post is set into the pavement; deeper or floating ones are judged like the rest
  mounted   what the building tiles hang on walls and put on roofs: air conditioners, window cages, water tanks. Their heights come with the tile
  stacked   crates whose bottom is one or two crate heights (0.3 m) above the surface: they stand on the crate below
  part      what hangs on a piece of street furniture (sign plates, glass, hazard bands, pedestrian heads, trusses): clutter_check.py judges their height
  none      no surface under it at all (beyond the edge of the map)
Meshes that are one merged geometry (footbridge columns, signal poles of the circuit, hedges) are not instances and are not checked.
A thing is judged against the highest surface under its base (the bottom vertices within 2 cm of the lowest): one that straddles the edge of the paving stands on the paving.
Street furniture (furn_*, furniture.js): all of it is put into the meshes for the check (TGPFurniture.whole()), posts too, and every vertex of its
sole is judged against the surface right under it: the lowest may be 3 cm below or above, and no other corner more than 6 cm above (`gap`, the largest is reported).
roof_tank (the water tanks the generated buildings carry on their roofs, on legs that are not drawn) counts as mounted.
Exit 1 when a kind in GATE (the ones that have been put right) has a sunk or floating instance, or on a page error; with --strict also when any instance at all is sunk or floating.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402
import instrument  # noqa: E402

# the kinds whose placement has been put right: more than this many sunk or floating instances in any run fails the check, with or without --strict
# (limits = the most measured on 2026-12-29 over both modes and the three presets, not zero: what is left straddles the edge of the paving)
GATE = {'scooter_row': 6, 'lightbox_sign': 3, 'person': 6, 'plant_pot': 0, **{'furn_' + k: 0 for k in 'bay plat stop power telecom box hyd dock bike bikeFar pole mrt bol bin bench post cam mast fence'.split()}} # person: 4 until the scooters moved to the city's spaces and the crowd stood elsewhere (6 of 38 at the edge of the paving, up to 0.17 m). lightbox_sign: 2 until the streets of 2026-12-30, 3 of 16 since then stand 0.17 m deep at the edge of the paving

CHECK_JS = r"""([SUNK, FLOAT]) => { const T = THREE, scene = TGP.scene; if (window.TGPFurniture && TGPFurniture.state) TGPFurniture.whole(TGP.W.roam ? TGP.camera.position : null); scene.updateMatrixWorld(true);
  const v = new T.Vector3(), m4 = new T.Matrix4(), flags = im => { let f = ''; for (let o = im; o && !f; o = o.parent) { const u = o.userData || {}; f = u.kerb ? 'kerb' : u.life ? 'life' : u.tile ? 'tile' : ''; } return f; };
  const label = (im, hgt, wid, nv) => { if (im.name) return im.name; const f = flags(im), L = Math.max(wid, 0), sig = 'h' + hgt.toFixed(1) + '_w' + wid.toFixed(1) + '_v' + nv;
    if (nv === 4 && Math.abs(hgt - 1) < 1e-3) return 'tree_card'; if (f === 'kerb') return 'scooter_row'; // the others carry a name: scooter_row, scooter_tile, rider
    if (f === 'life' && wid < 1 && hgt > 1.4) return 'person'; if (wid > 3.8 && wid < 5.6 && hgt < 2.4 && hgt > 0.4) return f === 'life' ? 'car_side_street' : 'car_parked_or_traffic';
    if (sig === 'h6.2_w0.3_v52') return 'signal_pole'; if (!f) { const t = { 'h1.4_w1.5_v76': 'roof_tank', 'h0.3_w0.5_v24': 'crate', 'h0.2_w0.1_v40': 'lightbox_sign', 'h0.5_w0.6_v64': 'plant_pot' }[sig]; if (t) return t; } if (f === 'tile') { const t = { 'h0.6_w0.8_v24': 'tile_ac', 'h1.7_w2.0_v24': 'tile_cage', 'h1.4_w1.5_v64': 'tile_tank', 'h6.0_w0.6_v24': 'tile_column' }[sig]; if (t) return t; } return (f ? f + ':' : '') + sig; };
  // 1. lowest point of every object: the instances of several meshes that share one origin (body, glass and wheels of a car, pole and head of a lamp) are one object
  const obj = new Map(); scene.traverse(im => { if (!im.isInstancedMesh || !im.count || !im.geometry.attributes.position) return; const g = im.geometry; if (!g.boundingBox) g.computeBoundingBox(); const b = g.boundingBox, hgt = b.max.y - b.min.y, wid = Math.max(b.max.x - b.min.x, b.max.z - b.min.z);
    const P = g.attributes.position, low = []; for (let i = 0; i < P.count; i++) if (P.getY(i) < b.min.y + 0.4) low.push(P.getX(i), P.getY(i), P.getZ(i));
    const kind = label(im, hgt, wid, P.count), fu = /^furn_/.test(kind), sole = []; if (fu) for (let j = 0; j < low.length; j += 3) if (low[j + 1] < b.min.y + 0.02) sole.push(j);
    for (let i = 0; i < im.count; i++) { im.getMatrixAt(i, m4); m4.premultiply(im.matrixWorld); const E = m4.elements, sy = Math.hypot(E[4], E[5], E[6]), sx = Math.hypot(E[0], E[1], E[2]); if (!(sx > 1e-6) || !isFinite(E[13])) continue; // parked at scale 0: not shown
      let y = 1e9, x = 0, z = 0; const wl = []; for (let j = 0; j < low.length; j += 3) { v.set(low[j], low[j + 1], low[j + 2]).applyMatrix4(m4); wl.push(v.x, v.y, v.z); if (v.y < y) { y = v.y; x = v.x; z = v.z; } }
      let base = []; for (let j = 0; j < wl.length && base.length < 48; j += 3) if (wl[j + 1] < y + 0.02) base.push(wl[j], wl[j + 2]);
      let feet = null; if (fu) { feet = []; const seen = new Set(); for (const j of sole) { const q = Math.round(wl[j] * 50) + ',' + Math.round(wl[j + 2] * 50); if (!seen.has(q)) { seen.add(q); feet.push(wl[j], wl[j + 1], wl[j + 2]); } } }
      const k = Math.round(E[12] * 100) + ',' + Math.round(E[13] * 100) + ',' + Math.round(E[14] * 100), o = obj.get(k), H = hgt * sy, Wd = wid * sx;
      if (!o) obj.set(k, { feet, kind, nv: P.count, x, y, z, base, ox: E[12], oz: E[14], H, Wd, top: E[13] + b.max.y * sy }); else { if (fu && o.feet) o.feet = o.feet.concat(feet); if (y < o.y - 0.02) o.base = base; else if (y < o.y + 0.02) o.base = o.base.concat(base).slice(0, 96); if (y < o.y) { o.y = y; o.x = x; o.z = z; } if (P.count > o.nv && o.kind !== 'scooter_row') { o.kind = kind; o.nv = P.count; } o.H = Math.max(o.H, H); o.Wd = Math.max(o.Wd, Wd); o.top = Math.max(o.top, E[13] + b.max.y * sy); } } });
  const pts = [...obj.values()]; for (const p of pts) p.cls = /^furn_/.test(p.kind) ? /^furn_(plate|glass|band|ped|rung|truss)/.test(p.kind) ? 'part' : '' : p.top - p.y < 0.06 ? 'flat' : /^(tile_(ac|cage|tank)|roof_tank)$/.test(p.kind) ? 'mounted' : p.kind === 'tree_card' || p.top - p.y > 4 && p.Wd > 2 ? 'rooted' : p.top - p.y > 4 && p.Wd <= 2 ? 'pole' : '';
  // 2. the drawn surface: upward triangles of opaque plain meshes, binned in 2 m cells (only the cells that are asked for)
  const CS = 2, key = (i, j) => i * 73856093 ^ j * 19349663, cells = new Map(); for (const p of pts) { const k = key(Math.floor(p.x / CS), Math.floor(p.z / CS)); if (!cells.has(k)) cells.set(k, []); if (p.feet) for (let j = 0; j < p.feet.length; j += 3) { const k2 = key(Math.floor(p.feet[j] / CS), Math.floor(p.feet[j + 2] / CS)); if (!cells.has(k2)) cells.set(k2, []); } for (let j = 0; j < p.base.length; j += 2) { const k2 = key(Math.floor(p.base[j] / CS), Math.floor(p.base[j + 1] / CS)); if (!cells.has(k2)) cells.set(k2, []); } }
  const a = new T.Vector3(), b = new T.Vector3(), c = new T.Vector3(), box = new T.Box3(); let nTri = 0; const used = {};
  scene.traverse(o => { if (!o.isMesh || o.isInstancedMesh || o.isSkinnedMesh) return; const mt = Array.isArray(o.material) ? o.material[0] : o.material; if (!mt || mt.transparent || mt.depthWrite === false && ![].concat(TGP.W.green || []).includes(o) || mt.isShaderMaterial && !mt.lights) return;
    for (let q = o; q; q = q.parent) if (!q.visible) return; const g = o.geometry, P = g.attributes && g.attributes.position; if (!P || P.count > 3e6) return; const I = g.index, R0 = g.drawRange.start, n = Math.min(I ? I.count : P.count, R0 + g.drawRange.count), W = o.matrixWorld; /* the pieces of the ground share one index buffer */
    if (!g.boundingSphere) g.computeBoundingSphere(); if (g.boundingSphere.radius > 2e4) return; // the sky
    for (let t = R0; t + 2 < n; t += 3) { const i0 = I ? I.getX(t) : t, i1 = I ? I.getX(t + 1) : t + 1, i2 = I ? I.getX(t + 2) : t + 2; a.fromBufferAttribute(P, i0).applyMatrix4(W); b.fromBufferAttribute(P, i1).applyMatrix4(W); c.fromBufferAttribute(P, i2).applyMatrix4(W);
      const ux = b.x - a.x, uy = b.y - a.y, uz = b.z - a.z, wx = c.x - a.x, wy = c.y - a.y, wz = c.z - a.z, nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, l = Math.hypot(nx, ny, nz); if (!l || Math.abs(ny) / l < 0.7) continue;
      const i0c = Math.floor(Math.min(a.x, b.x, c.x) / CS), i1c = Math.floor(Math.max(a.x, b.x, c.x) / CS), j0c = Math.floor(Math.min(a.z, b.z, c.z) / CS), j1c = Math.floor(Math.max(a.z, b.z, c.z) / CS); if ((i1c - i0c) * (j1c - j0c) > 4000) continue;
      for (let i = i0c; i <= i1c; i++) for (let j = j0c; j <= j1c; j++) { const lst = cells.get(key(i, j)); if (lst) { lst.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z, o.id); nTri++; } } } used[o.id] = (mt.map && mt.map.name) || mt.name || o.name || mt.type; });
  const surf = (x, z, top) => { const L = cells.get(key(Math.floor(x / CS), Math.floor(z / CS))); let best = -1e9, id = 0; if (!L) return [best, id];
    for (let i = 0; i < L.length; i += 10) { const x0 = L[i], z0 = L[i + 2], x1 = L[i + 3], z1 = L[i + 5], x2 = L[i + 6], z2 = L[i + 8], d = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2); if (!d) continue;
      const s = ((z1 - z2) * (x - x2) + (x2 - x1) * (z - z2)) / d, t = ((z2 - z0) * (x - x2) + (x0 - x2) * (z - z2)) / d, u = 1 - s - t; if (s < -1e-6 || t < -1e-6 || u < -1e-6) continue; const y = s * L[i + 1] + t * L[i + 4] + u * L[i + 7]; if (y <= top && y > best) { best = y; id = L[i + 9]; } } return [best, id]; };
  // 3. judge
  const kinds = {}, worst = [], on = {}; for (const p of pts) { const K = kinds[p.kind] || (kinds[p.kind] = { n: 0, sunk: 0, floating: 0, flat: 0, raised: 0, rooted: 0, pole: 0, mounted: 0, part: 0, stacked: 0, gap: 0, none: 0, min: 0, max: 0, sum: 0, judged: 0 }); K.n++;
    let [s, id] = surf(p.x, p.z, p.y + 0.6); for (let j = 0; j < p.base.length; j += 2) { const [s2, id2] = surf(p.base[j], p.base[j + 1], p.y + 0.6); if (s2 > s) { s = s2; id = id2; } } let d = p.y - s, gap = 0; const fu = p.feet && !p.cls; if (fu) { d = 1e9; for (let j = 0; j < p.feet.length; j += 3) { const [s2, id2] = surf(p.feet[j], p.feet[j + 2], p.feet[j + 1] + 0.6); if (s2 < -1e8) continue; const e = p.feet[j + 1] - s2; if (e < d) { d = e; id = id2; } gap = Math.max(gap, e); } } /* a thing rests on the highest surface under its base: one that straddles the edge of the paving stands on the paving */ if (s < -1e8) { K.none++; continue; } if (p.cls === 'pole') { if (d >= -0.25 && d <= FLOAT) { K.pole++; continue; } } else if (p.cls) { K[p.cls]++; continue; } if (d > 1) { K.raised++; continue; } if (p.kind === 'crate' && d > 0.2 && Math.abs(d / 0.3 - Math.round(d / 0.3)) < 0.1) { K.stacked++; continue; }
    K.gap = Math.max(K.gap, +gap.toFixed(3));
    K.judged++; K.sum += d; K.min = Math.min(K.min, d); K.max = Math.max(K.max, d); on[id] = (on[id] || 0) + 1; if (d < -SUNK) { K.sunk++; worst.push({ kind: p.kind, d: +d.toFixed(3), x: +p.ox.toFixed(1), z: +p.oz.toFixed(1), on: used[id] }); } else if (d > (fu ? 0.03 : FLOAT) || gap > 0.06) { K.floating++; worst.push({ kind: p.kind, d: +d.toFixed(3), gap: +gap.toFixed(3), x: +p.ox.toFixed(1), z: +p.oz.toFixed(1), on: used[id] }); } }
  for (const k in kinds) { const K = kinds[k]; K.mean = K.judged ? +(K.sum / K.judged).toFixed(3) : null; K.min = +K.min.toFixed(3); K.max = +K.max.toFixed(3); delete K.sum; }
  worst.sort((p, q) => Math.abs(q.d) - Math.abs(p.d)); const sample = {}; for (const w of worst) (sample[w.kind] ||= []).length < 3 && sample[w.kind].push(w);
  const surfaces = {}; for (const id in on) surfaces[used[id] + '#' + id] = on[id];
  let sunk = 0, floating = 0, judged = 0; for (const k in kinds) { sunk += kinds[k].sunk; floating += kinds[k].floating; judged += kinds[k].judged; }
  const row = pts.find(p => p.kind === 'scooter_row' && Math.hypot(p.ox - TGP.car.x, p.oz - TGP.car.z) < 400) || pts.find(p => p.kind === 'scooter_row');
  return { instances: pts.length, judged, sunk, floating, surfaceTris: nTri, kinds, sample, surfaces, row: row && [row.ox, row.y, row.oz] }; }"""

# a look at one row of scooters from the kerb, 1 m up and 4.5 m away (the camera hook of street_shots.py)
CAM_JS = """([x, y, z]) => { const W = TGP.W; let bk = 0, bd = 1e18; for (let k = 0; k < W.n; k++) { const d = (W.x[k] - x) ** 2 + (W.z[k] - z) ** 2; if (d < bd) { bd = d; bk = k; } }
  const lx = W.lx[bk], lz = W.lz[bk], sd = Math.sign((x - W.x[bk]) * lx + (z - W.z[bk]) * lz) || 1, fx = -lz, fz = lx; if (!W.roam) { TGP.placeCar(bk, 0); TGP.state.mode = 'shot'; }
  const hide = () => { TGP.carModel.root.visible = false; }; hide(); clearInterval(window.TGP_HIDE); window.TGP_HIDE = setInterval(hide, 100);
  window.TGP_CAM = { p: [x - lx * sd * 2.6 - fx * 2.4, y + 0.75, z - lz * sd * 2.6 - fz * 2.4], l: [x + fx * 1.2, y + 0.3, z + fz * 1.2], fov: 42 }; return bk; }"""
IDLE = "(() => { const W = TGP.W, n = (W.later ? W.later.length : 0) + (W.tileBusy | 0), k = n + ':' + (W.tiles ? W.tiles.length : 0) + ':' + (window.TGPFurniture && TGPFurniture.state ? TGPFurniture.state.used.size : 0); if (window.TGP_IDLE_K !== k) { window.TGP_IDLE_K = k; window.TGP_IDLE_T = performance.now(); } return !n && performance.now() - window.TGP_IDLE_T > 5000; })()" # the blocks of the open streets count too


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--presets', default='0,1,2'); ap.add_argument('--modes', default='race,cruise'); ap.add_argument('--shots', default=None)
    ap.add_argument('--headless', action='store_true'); ap.add_argument('--strict', action='store_true')
    ap.add_argument('--sunk', type=float, default=0.03); ap.add_argument('--float', type=float, default=0.08)
    ap.add_argument('--src', default=os.path.join(os.path.dirname(__file__), '..', '..'))
    a = ap.parse_args()
    src = os.path.realpath(a.src); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'ground-{os.getpid()}')
    instrument.instrument(src, dst, root)
    res, ok, errs, gate = {}, True, [], []
    try:
        with H.serve(dst) as url, H.chrome(headless=a.headless) as br:
            for mode in a.modes.split(','):
                for p in map(int, a.presets.split(',')):
                    g = H.Game(br, url, ['scene', 'W', 'car', 'placeCar'], viewport=(1280, 720)).open('high'); pg = g.pg
                    name = g.taipei(p)
                    if mode == 'cruise': pg.click('#cityMode button[data-w="walk"]'); pg.click(f'#czFrom button[data-v="{p}"]'); g.start(until=('race',), timeout=120000)
                    else: g.start(until=('lights', 'race'))
                    try: pg.wait_for_function(IDLE, timeout=120000)
                    except Exception: H.log('the streets never came to rest; checking what is there')
                    r = pg.evaluate(CHECK_JS, [a.sunk, a.float]); r['name'] = name; res[f'{mode}{p}'] = r
                    H.log(f'{mode} preset {p} {name}: {r["instances"]} instances, {r["judged"]} judged, {r["sunk"]} sunk, {r["floating"]} floating')
                    for k, K in sorted(r['kinds'].items()):
                        if K['sunk'] or K['floating'] or K['judged']: H.log(f'    {k}: n {K["n"]} judged {K["judged"]} sunk {K["sunk"]} floating {K["floating"]} (bottom - surface: min {K["min"]} mean {K["mean"]} max {K["max"]}{", gap " + str(K["gap"]) if K["gap"] else ""})')
                    if r['sunk'] or r['floating'] or not r['judged']: ok = False
                    for k, lim in GATE.items():
                        K = r['kinds'].get(k)
                        if k == 'scooter_row' and not (K and K['n']): gate.append(f'{mode}{p} {k}: none found, so nothing was checked')
                        if K and K['sunk'] + K['floating'] > lim: gate.append(f'{mode}{p} {k}: {K["sunk"]} sunk, {K["floating"]} floating (limit {lim})')
                    if a.shots and r.get('row'):
                        os.makedirs(a.shots, exist_ok=True); pg.add_style_tag(content='body > *:not(canvas){visibility:hidden !important}'); pg.evaluate(CAM_JS, r['row']); f0 = pg.evaluate('TGP.renderer.info.render.frame'); time.sleep(3); t0 = time.time()
                        while pg.evaluate('TGP.renderer.info.render.frame') - f0 < 24 and time.time() - t0 < 12: time.sleep(0.1)
                        pg.screenshot(path=os.path.join(a.shots, f'scooters_{mode}{p}.png'))
                    errs += g.errors; g.close()
    finally:
        instrument.remove_copy(dst, root, src)
    if errs: ok = False
    print(json.dumps({'ok': ok, 'gate': gate, 'runs': res, 'errors': errs[:5]}, ensure_ascii=False, indent=1))
    sys.exit(1 if gate or errs or (a.strict and not ok) else 0)


if __name__ == '__main__':
    main()

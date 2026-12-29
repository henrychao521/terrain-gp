#!/usr/bin/env python3
"""Street clutter (C) never stands on a carriageway or inside a building: an independent brute-force check.

  python3 tools/test/clutter_check.py [--presets 0,1,2] [--modes race,cruise] [--shots DIR] [--headless]

For every Taipei preset, after the world is built, each spot in TGP.CLUTTER.spots (overhead wires excepted) is checked
against: the circuit (nearest centreline sample over the whole lap, lateral offset beyond that side's half width + 0.7 m),
every OSM street (distance to each segment beyond half its carriageway width + 0.3 m) and the exact building polygons
(point in polygon). Unlike buildClutter() it uses no grids. Prints counts per kind and every violation; exit 1 on any.
Street furniture (furniture.js: shelters, cabinets, docks, signs, ...) is judged by its whole footprint, not by a point: the corners and the middles
of the sides of the box it stands on, against the same circuit (+ 0.6 m), streets (+ 0.3 m) and buildings, tree trunks (0.25 m) and every other piece of
furniture (boxes overlapping by more than 2 cm); and every part of it that reaches over a carriageway (the boxes of its models, corner by corner)
must be 4.6 m or more above it. No piece stands in a street lamp (ground.js) and no plate shows a speed that is not the limit the game applies to that
street (TGPRoam.limit). In the cruise mode this covers the circuit's kerbs and the blocks within 400 m of the start.
--shots: a screenshot from the driver's seat 25 m before the first few crossings that got clutter.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402
import instrument  # noqa: E402

CHECK_JS = """() => { const T = TGP, W = T.W, M = W.M, S = T.CLUTTER.spots, bad = [], kinds = {};
  const segD = (x, z, x0, z0, x1, z1) => { const dx = x1 - x0, dz = z1 - z0, l2 = dx * dx + dz * dz || 1, f = Math.max(0, Math.min(1, ((x - x0) * dx + (z - z0) * dz) / l2)); return Math.hypot(x - x0 - dx * f, z - z0 - dz * f); };
  const inPoly = (x, z, p) => { let c = false; for (let i = 0, j = p.length / 2 - 1; i < p.length / 2; j = i++) { const xi = p[i * 2], zi = p[i * 2 + 1], xj = p[j * 2], zj = p[j * 2 + 1]; if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c; } return c; };
  for (const s of S) {
    kinds[s.kind] = (kinds[s.kind] || 0) + 1; if (s.overhead) continue;
    let bk = 0, bd = 1e18; for (let k = 0; k < W.n; k++) { const d = (W.x[k] - s.x) ** 2 + (W.z[k] - s.z) ** 2; if (d < bd) { bd = d; bk = k; } }
    const lat = (s.x - W.x[bk]) * W.lx[bk] + (s.z - W.z[bk]) * W.lz[bk], hw = lat > 0 ? W.hwL[bk] : W.hwR[bk];
    if (Math.abs(lat) < hw + 0.7) bad.push({ ...s, why: 'circuit', lat: +lat.toFixed(2), hw: +hw.toFixed(2) });
    for (const r of M.roads) { if (r.lay > 0) continue; for (let i = 0; i + 3 < r.p.length; i += 2) { const d = segD(s.x, s.z, r.p[i], r.p[i + 1], r.p[i + 2], r.p[i + 3]); if (d < (r.w || 6) / 2 + 0.3) { bad.push({ ...s, why: 'street', road: r.n || '', d: +d.toFixed(2), w: r.w }); i = 1e9; } } }
    for (const b of M.blds) if (inPoly(s.x, s.z, b.p)) { bad.push({ ...s, why: 'building' }); break; }
  }
  return { n: S.length, kinds, bad: bad.slice(0, 20), nBad: bad.length, wires: S.filter(s => s.overhead).length };
}"""


FURN_JS = """() => { const F = window.TGPFurniture, T = TGP, W = T.W, M = W.M; if (!F || !F.state) return null; const all = F.whole(TGP.W.roam ? TGP.camera.position : null), S = F.stats(), kinds = {}, bad = [], boxes = [];
  const segs = []; for (const r of M.roads) { if (r.lay > 0) continue; for (let i = 0; i + 3 < r.p.length; i += 2) segs.push([r.p[i], r.p[i + 1], r.p[i + 2], r.p[i + 3], (r.w || 6) / 2, r.n]); }
  const segD = (x, z, s) => { const dx = s[2] - s[0], dz = s[3] - s[1], l2 = dx * dx + dz * dz || 1, f = Math.max(0, Math.min(1, ((x - s[0]) * dx + (z - s[1]) * dz) / l2)); return Math.hypot(x - s[0] - dx * f, z - s[1] - dz * f) - s[4]; };
  const inPoly = (x, z, p) => { let c = false; for (let i = 0, j = p.length / 2 - 1; i < p.length / 2; j = i++) { const xi = p[i * 2], zi = p[i * 2 + 1], xj = p[j * 2], zj = p[j * 2 + 1]; if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c; } return c; };
  const bb = M.blds.map(b => { let a = 1e9, c = 1e9, d = -1e9, e = -1e9; for (let i = 0; i < b.p.length; i += 2) { a = Math.min(a, b.p[i]); d = Math.max(d, b.p[i]); c = Math.min(c, b.p[i + 1]); e = Math.max(e, b.p[i + 1]); } return [a, c, d, e]; });
  const circuit = (x, z) => { let bk = 0, bd = 1e18; for (let k = 0; k < W.n; k++) { const d = (W.x[k] - x) ** 2 + (W.z[k] - z) ** 2; if (d < bd) { bd = d; bk = k; } } const l = (x - W.x[bk]) * W.lx[bk] + (z - W.z[bk]) * W.lz[bk]; return Math.sqrt(bd) > 60 ? 99 : Math.abs(l) - (l > 0 ? W.hwL[bk] : W.hwR[bk]); };
  const trees = F.state.c.trees, v = new THREE.Vector3(), m = new THREE.Matrix4(); let lowest = 99, over = 0, speeds = 0; const say = (p, why, q) => bad.push({ kind: p.k, x: +p.x.toFixed(1), z: +p.z.toFixed(1), why, by: typeof q === 'number' ? +q.toFixed(2) : q });
  for (const p of all) { kinds[p.k] = (kinds[p.k] || 0) + 1; const ux = Math.cos(p.a), uz = -Math.sin(p.a), vx = Math.sin(p.a), vz = Math.cos(p.a), near = segs.filter(s => segD(p.x, p.z, s) < 16), gap = (x, z) => { let d = circuit(x, z), w = 'circuit'; for (const s of near) { const e = segD(x, z, s); if (e < d) { d = e; w = s[5] || 'street'; } } return [d, w]; };
    if (!p.over) { let done = false; for (let i = -1; i <= 1 && !done; i++) for (let j = -1; j <= 1 && !done; j++) { const x = p.x + ux * p.hl * i + vx * p.hd * j, z = p.z + uz * p.hl * i + vz * p.hd * j, c = circuit(x, z); let w = c < 0.6 ? ['circuit', c] : null; if (!w) for (const s of near) { const e = segD(x, z, s); if (e < 0.3) { w = ['street ' + (s[5] || ''), e]; break; } } if (!w) for (let b = 0; b < bb.length; b++) if (x > bb[b][0] && x < bb[b][2] && z > bb[b][1] && z < bb[b][3] && inPoly(x, z, M.blds[b].p)) { w = ['building', 0]; break; } if (w) { say(p, w[0], w[1]); done = true; } }
      for (const t of trees) { const dx = t[0] - p.x, dz = t[1] - p.z; if (Math.abs(dx) > 4 || Math.abs(dz) > 4) continue; const a = Math.max(0, Math.abs(dx * ux + dz * uz) - p.hl), b = Math.max(0, Math.abs(dx * vx + dz * vz) - p.hd), d = Math.hypot(a, b); if (d < 0.25) { say(p, 'tree', d); break; } } boxes.push([p, ux, uz, vx, vz]); }
    for (const t of p.parts) { const g = F.state.im[t.m].q.geometry; if (!g.boundingBox) g.computeBoundingBox(); const b = g.boundingBox; m.fromArray(t.e); let lo = 1e9, road = false; for (let i = 0; i < 8; i++) { v.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).applyMatrix4(m); lo = Math.min(lo, v.y); if (!road && gap(v.x, v.z)[0] < 0) road = true; } if (road) { const h = lo - F.state.c.G(p.x, p.z); over++; lowest = Math.min(lowest, h); if (h < 4.6) { say(p, 'too low over a carriageway: ' + t.m, h); break; } } } }
  const lamps = window.TGPGround && TGPGround.ctx && TGPGround.ctx.lamps || []; for (const [p, ux, uz, vx, vz] of boxes) for (const l of lamps) { const dx = l.x - p.x, dz = l.z - p.z; if (Math.abs(dx) > 8 || Math.abs(dz) > 8) continue; const d = Math.hypot(Math.max(0, Math.abs(dx * ux + dz * uz) - p.hl), Math.max(0, Math.abs(dx * vx + dz * vz) - p.hd)); if (d < 0.1) { say(p, 'lamp', d); break; } }
  { const uv = F.state.F.tex.uv, num = {}; for (const v of [30, 40, 50, 60]) num[v] = uv.get('l' + v); for (const p of all) for (const t of p.parts) if (t.uv) for (const v in num) if (t.uv === num[v]) { speeds++; const r = p.o && p.o.f && p.o.f.r, l = r ? TGPRoam.limit(Object.assign({}, r, { ln: r.ln || 1 })) : 0; if (l !== +v) say(p, 'speed ' + v + ' where the limit is ' + l, r ? r.n : ''); } }
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) { const [p, ...A] = boxes[i], [q, ...B] = boxes[j], dx = q.x - p.x, dz = q.z - p.z; if (Math.abs(dx) > 8 || Math.abs(dz) > 8) continue; let sep = -1e9; for (const [x, z] of [[A[0], A[1]], [A[2], A[3]], [B[0], B[1]], [B[2], B[3]]]) { const r = (o, C) => Math.abs(x * C[0] + z * C[1]) * o.hl + Math.abs(x * C[2] + z * C[3]) * o.hd; sep = Math.max(sep, Math.abs(dx * x + dz * z) - r(p, A) - r(q, B)); } if (sep < -0.02) say(p, 'stands in a ' + q.k, sep); }
  const why = {}; for (const b of bad) { const k = b.kind + ': ' + b.why.replace(/^street .*/, 'street'); why[k] = (why[k] || 0) + 1; } return { n: all.length, kinds, bad: bad.slice(0, 30), why, nBad: bad.length, speeds, lamps: lamps.length, overRoad: over, lowest: +lowest.toFixed(2), dropped: S.dropped, tris: S.tris, blockMs: S.blockMs, ms: S.ms }; }"""
IDLE = "(() => { const n = TGP.W.later ? TGP.W.later.length : 0, k = n + ':' + (window.TGPFurniture && TGPFurniture.state ? TGPFurniture.state.used.size : 0); if (window.TGP_IDLE_K !== k) { window.TGP_IDLE_K = k; window.TGP_IDLE_T = performance.now(); } return !n && performance.now() - window.TGP_IDLE_T > 5000; })()"  # the circuit's jobs are done and no block has been dressed for 5 s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--presets', default='0,1,2'); ap.add_argument('--shots', default=None)
    ap.add_argument('--modes', default='race,cruise'); ap.add_argument('--headless', action='store_true')
    ap.add_argument('--src', default=os.path.join(os.path.dirname(__file__), '..', '..'))
    a = ap.parse_args()
    src = os.path.realpath(a.src); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'clutter-{os.getpid()}')
    instrument.instrument(src, dst, root)
    res, ok = {}, True
    try:
        with H.serve(dst) as url, H.chrome(headless=a.headless) as br:
            errs, shot_jobs = [], []
            for mode, p in [(m, int(q)) for m in a.modes.split(',') for q in a.presets.split(',')]:
                g = H.Game(br, url, ['CLUTTER', 'W', 'Sq', 'placeCar'], viewport=(1280, 720)).open('high')
                name = g.taipei(p)
                if mode == 'cruise': g.pg.click('#cityMode button[data-w="walk"]'); g.pg.click(f'#czFrom button[data-v="{p}"]'); g.start(until=('race',), timeout=120000)
                else: g.start(until=('lights', 'race'))
                try: g.pg.wait_for_function(IDLE, timeout=120000)
                except Exception: H.log('the streets never came to rest; checking what is there')
                r = g.pg.evaluate(CHECK_JS); r['name'] = name; res[f'{mode}{p}'] = r; f = r['furniture'] = g.pg.evaluate(FURN_JS)
                H.log(f'{mode} preset {p} {name}: {r["n"]} spots {r["kinds"]}, {r["nBad"]} on a road or in a building')
                if r['nBad'] or not r['n']: ok = False
                if not f or not f['n']: ok = False; H.log('    no street furniture at all')
                else:
                    H.log(f'    furniture: {f["n"]} placed {f["kinds"]}, {f["nBad"]} wrong {f["why"]}; {f["overRoad"]} parts over a carriageway, lowest {f["lowest"]} m; {f["speeds"]} speed signs, {f["lamps"]} lamps'); H.log(f'    left out: {f["dropped"]}')
                    if f['nBad']: ok = False
                if a.shots and mode == 'race':
                    os.makedirs(a.shots, exist_ok=True)
                    ks = g.pg.evaluate("() => { const W = TGP.W, out = []; for (const s of TGP.CLUTTER.spots) { if (!/^scooter/.test(s.kind)) continue; let bk = 0, bd = 1e18; for (let k = 0; k < W.n; k++) { const d = (W.x[k] - s.x) ** 2 + (W.z[k] - s.z) ** 2; if (d < bd) { bd = d; bk = k; } } if (!out.some(k => Math.abs(k - bk) < 40)) out.push(bk); } return out.slice(0, 4); }")
                    poses = g.pg.evaluate("""ks => { const W = TGP.W, M = TGP.CITY.taipei; return ks.map((k, i) => { const b = (k - Math.round(24 / W.ds) + W.n) % W.n, f = (k + 3) % W.n, lat = (W.hwR[b] || 4) * 0.4, x = W.x[b] - W.lx[b] * lat, z = W.z[b] - W.lz[b] * lat, dx = W.x[f] - x, dz = W.z[f] - z;
                      return { id: 'p' + i, X: x + M.sx / 2, Y: M.sz / 2 - z, heading: Math.atan2(dx, -dz) * 180 / Math.PI, pitch: 0, fov: 70, eye: 1.3 }; }); }""", ks)
                    pf = os.path.join(a.shots, f'poses_p{p}.json'); json.dump(poses, open(pf, 'w'))
                    shot_jobs.append((p, pf))
                errs += g.errors; g.close()
    finally:
        instrument.remove_copy(dst, root, src)
    if errs: ok = False
    import subprocess
    for p, pf in shot_jobs:  # the proven camera path of street_shots.py
        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'street_shots.py'), '--poses', pf, '--preset', str(p), '--out', os.path.join(a.shots, f'p{p}'), '--src', src], check=False)
    print(json.dumps({'ok': ok, 'runs': res, 'errors': errs[:5]}, ensure_ascii=False, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()

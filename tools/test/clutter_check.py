#!/usr/bin/env python3
"""Street clutter (C) never stands on a carriageway or inside a building: an independent brute-force check.

  python3 tools/test/clutter_check.py [--presets 0,1,2] [--shots DIR]

For every Taipei preset, after the world is built, each spot in TGP.CLUTTER.spots (overhead wires excepted) is checked
against: the circuit (nearest centreline sample over the whole lap, lateral offset beyond that side's half width + 0.7 m),
every OSM street (distance to each segment beyond half its carriageway width + 0.3 m) and the exact building polygons
(point in polygon). Unlike buildClutter() it uses no grids. Prints counts per kind and every violation; exit 1 on any.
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--presets', default='0,1,2'); ap.add_argument('--shots', default=None)
    ap.add_argument('--src', default=os.path.join(os.path.dirname(__file__), '..', '..'))
    a = ap.parse_args()
    src = os.path.realpath(a.src); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'clutter-{os.getpid()}')
    instrument.instrument(src, dst, root)
    res, ok = {}, True
    try:
        with H.serve(dst) as url, H.chrome() as br:
            errs, shot_jobs = [], []
            for p in map(int, a.presets.split(',')):
                g = H.Game(br, url, ['CLUTTER', 'W', 'Sq', 'placeCar'], viewport=(1280, 720)).open('high')
                name = g.taipei(p); g.start(until=('lights', 'race'))
                r = g.pg.evaluate(CHECK_JS); r['name'] = name; res[p] = r
                H.log(f'preset {p} {name}: {r["n"]} spots {r["kinds"]}, {r["nBad"]} on a road or in a building')
                if r['nBad'] or not r['n']: ok = False
                if a.shots:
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
    print(json.dumps({'ok': ok, 'presets': res, 'errors': errs[:5]}, ensure_ascii=False, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()

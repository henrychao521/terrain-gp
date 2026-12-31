#!/usr/bin/env python3
"""Shoot street fronts of the game straight on, framed like the photo panels of tools/streetview/elevation.py.

  python3 tools/test/wall_shots.py --pick pick_p0.json --preset 0 --out DIR [--ids sv0_0263_0,sv0_0046_0 | --every 20] [--weather overcast]
         [--ppm 14] [--oblique] [--trees]

For each front of a pick file: a long lens on the wall's own normal, everything nearer than 14 m to the wall clipped away (the houses
across the street, trees), so what is seen is the front as the game draws it, to scale. --oblique: a driver's view along the street
instead (eye 1.6 m, 24 m before the front). Writes <out>/<id>.png and <out>/shots.json with the metres each picture covers.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402
import instrument  # noqa: E402

JS = """([f, o, w, h, ob, trees]) => { const T = TGP, M = T.CITY.taipei, X = x => x - M.sx / 2, Z = y => (M.z0 ?? M.sz / 2) - y, W = T.W;
  const mu = f.L / 2, cx = X(f.o[0] + f.u[0] * mu), cz = Z(f.o[1] + f.u[1] * mu), nx = f.n[0], nz = -f.n[1], ux = f.u[0], uz = -f.u[1]; let bk = 0, bd = 1e18;
  for (let k = 0; k < W.n; k++) { const d = (W.x[k] - cx) ** 2 + (W.z[k] - cz) ** 2; if (d < bd) { bd = d; bk = k; } }
  T.placeCar((bk + 80) % W.n, 0); T.state.mode = 'shot'; T.car.k = bk; const cam = T.camera;
  if (!trees) for (const c of W.group.children) if (!c.userData.tile) { if (c.userData.wsVis === undefined) c.userData.wsVis = c.visible; c.visible = c.userData.wsVis && c.isMesh && !c.isInstancedMesh && c.receiveShadow && !c.castShadow; }
  if (ob) { const s = f.near ? 1 : 1, q = [cx + nx * 11 - ux * (mu + 16), T.Sq(cx, cz, bk) + 1.7, cz + nz * 11 - uz * (mu + 16)]; window.TGP_CAM = { p: q, l: [cx + ux * mu * .4, q[1] + 2.5, cz + uz * mu * .4], fov: 55 }; cam.near = 0.3; cam.updateProjectionMatrix(); return { k: bk, off: Math.sqrt(bd) }; }
  const mg = Math.min(9, Math.max(4, f.L * .3)), top = Math.min(f.H + 5, 70), wide = f.L + 2 * mg, tall = top + 1.2, D = 150, span = Math.max(tall, wide * h / w), fov = 2 * Math.atan(span / 2 / D) * 180 / Math.PI, y = f.zg + (top - 1.2) / 2;
  window.TGP_CAM = { p: [cx + nx * D, y, cz + nz * D], l: [cx, y, cz], fov }; cam.near = D - 14; cam.updateProjectionMatrix(); return { k: bk, off: Math.sqrt(bd), span }; }"""

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--pick', required=True); ap.add_argument('--preset', type=int, default=0); ap.add_argument('--out', required=True); ap.add_argument('--ids'); ap.add_argument('--every', type=int, default=0)
    ap.add_argument('--weather', default='overcast'); ap.add_argument('--size', default='900x900'); ap.add_argument('--quality', default='high'); ap.add_argument('--settle', type=float, default=0.7); ap.add_argument('--oblique', action='store_true'); ap.add_argument('--trees', action='store_true')
    ap.add_argument('--src', default=os.path.join(os.path.dirname(__file__), '..', '..')); a = ap.parse_args()
    w, h = map(int, a.size.split('x')); F = {f"{f['key'].replace(':', '_')}_{f['front']}": f for f in json.load(open(a.pick))['fronts']}; ids = a.ids.split(',') if a.ids else list(F)[::a.every or 1]; os.makedirs(a.out, exist_ok=True)
    src = os.path.realpath(a.src); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'walls-{os.getpid()}'); instrument.instrument(src, dst, root); info = {}
    try:
        with H.serve(dst) as url, H.chrome() as br:
            g = H.Game(br, url, ['TGP_CAM'], viewport=(w, h)); g.open(a.quality)
            g.pg.evaluate("v => { const s = document.querySelector('#weather'); s.value = v; s.dispatchEvent(new Event('change')); }", a.weather); g.taipei(a.preset); g.start()
            g.pg.add_style_tag(content='body > *:not(canvas){visibility:hidden !important}'); t0 = time.time()
            while time.time() - t0 < 40 and g.pg.evaluate("() => TGP.W.tiles.length < TGP.W.activeTiles.length"): time.sleep(0.5)
            for i in ids:
                f = {k: F[i][k] for k in ('n', 'u', 'o', 'L', 'H', 'zg', 'near')}; info[i] = g.pg.evaluate(JS, [f, None, w, h, a.oblique, a.trees or a.oblique]); time.sleep(a.settle); g.pg.screenshot(path=os.path.join(a.out, i + '.png'))
            st = g.pg.evaluate("() => TGP.W.tiles.map(t => t.sc.userData.street || null)"); json.dump({'info': info, 'errors': g.errors, 'street': st, 'src': H.git_info(src)}, open(os.path.join(a.out, 'shots.json'), 'w'), indent=1)
            print(json.dumps({'ok': not g.errors, 'n': len(ids), 'walls': sum((s or {}).get('walls', 0) for s in st), 'quads': sum((s or {}).get('quads', 0) for s in st), 'errors': g.errors[:4]}, ensure_ascii=False))
    finally: instrument.remove_copy(dst, root, src)
if __name__ == '__main__': main()

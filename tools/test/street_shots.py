#!/usr/bin/env python3
"""Shoot the game from street-photo poses (Mapillary comparison, colour calibration).

  python3 tools/test/street_shots.py --poses poses.json --out 目錄 [--preset 0] [--weather overcast|dry|rain]
         [--tone '{"wb": [1, 1, 1], "sat": 1, "con": 1}'] [--exposure 0.95] [--size 1024x576] [--quality high]

poses.json: a list of {"id", "X", "Y", "heading", "pitch", "fov", "eye"} in data coordinates (m east / north of
TWD97 E 299000 / N 2766400), heading in degrees clockwise from north, fov horizontal. Writes <out>/<id>.png and
<out>/shots.json (settings used). Opens Chrome with a window, like the other browser checks (harness.py).
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402
import instrument  # noqa: E402

POSE_JS = """([p, w, h]) => { const M = TGP.CITY.taipei, x = p.X - M.sx / 2, z = (M.z0 ?? M.sz / 2) - p.Y, hd = p.heading * Math.PI / 180, W = TGP.W;
  let bk = 0, bd = 1e18; for (let k = 0; k < W.n; k++) { const d = (W.x[k] - x) ** 2 + (W.z[k] - z) ** 2; if (d < bd) { bd = d; bk = k; } }
  TGP.placeCar(bk, 0); TGP.state.mode = 'shot'; if (W.roam) { TGP.car.x = x; TGP.car.z = z; } // unseen; the shadow map and, in the free map, the loaded tiles follow the car: far from the circuit there is only bare ground otherwise
  const hide = () => { TGP.carModel.root.visible = false; if (window.TGP_CLEAN) { if (W.lineMesh) W.lineMesh.visible = false; for (const o of (TGP.RACE.cars || [])) { const m = o.model || o.mdl; if (m && m.root) m.root.visible = false; } W.group.traverse(o => { if (o.userData.race) o.visible = false; }); } }; hide(); clearInterval(window.TGP_HIDE); window.TGP_HIDE = setInterval(hide, 100);
  const y = TGP.Sq(x, z, bk) + (p.eye || 1.5), vf = 2 * Math.atan(Math.tan((p.fov || 70) * Math.PI / 360) / (w / h)) * 180 / Math.PI, pt = (p.pitch || 0) * Math.PI / 180;
  window.TGP_CAM = { p: [x, y, z], l: [x + Math.sin(hd) * 10, y + Math.tan(pt) * 10, z - Math.cos(hd) * 10], fov: vf }; return { k: bk, off: Math.sqrt(bd) }; }"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--poses', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--preset', type=int, default=0); ap.add_argument('--weather', default='overcast')
    ap.add_argument('--tone', default=None); ap.add_argument('--exposure', type=float, default=None)
    ap.add_argument('--size', default='1024x576'); ap.add_argument('--quality', default='high')
    ap.add_argument('--settle', type=float, default=2.5); ap.add_argument('--src', default=os.path.join(os.path.dirname(__file__), '..', '..'))
    ap.add_argument('--aces', action='store_true', help='old ACES tone curve, for before/after')
    ap.add_argument('--clean', action='store_true', help='no barriers, racing line, gantry or cars: the street as it is'); ap.add_argument('--headless', action='store_true'); ap.add_argument('--tod', default='day'); ap.add_argument('--walk', action='store_true', help='the streets of the leisure mode, with traffic and parked cars, instead of the circuit')
    a = ap.parse_args()
    w, h = map(int, a.size.split('x')); poses = json.load(open(a.poses)); os.makedirs(a.out, exist_ok=True)
    src = os.path.realpath(a.src); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'shots-{os.getpid()}')
    instrument.instrument(src, dst, root)
    try:
        with H.serve(dst) as url, H.chrome(headless=a.headless) as br:
            g = H.Game(br, url, ['TGP_CAM', 'setTone'], viewport=(w, h))
            if a.aces: g.pg.add_init_script("window.TGP_TONE = 'aces'")
            if a.clean: g.pg.add_init_script('window.TGP_CLEAN = 1')
            g.open(a.quality)
            g.pg.evaluate("v => { const s = document.querySelector('#tod'); s.value = v; s.dispatchEvent(new Event('change')); }", a.tod)
            g.pg.evaluate("v => { const s = document.querySelector('#weather'); s.value = v; s.dispatchEvent(new Event('change')); }", a.weather)
            g.taipei(a.preset)
            if a.walk: g.pg.click('#cityMode button[data-w="walk"]'); g.pg.click(f'#czFrom button[data-v="{a.preset}"]'); g.start(until=('race',), timeout=120000)
            else: g.start()
            g.pg.add_style_tag(content='body > *:not(canvas){visibility:hidden !important}')
            # the streets are built a little each frame: shots taken before that is done show bare blocks, and how long it takes depends on the frame rate
            g.pg.wait_for_function("(() => { const W = TGP.W, n = (W.later ? W.later.length : 0) + (W.tileBusy | 0), k = n + ':' + (W.tiles ? W.tiles.length : 0); if (window.TGP_IDLE_K !== k) { window.TGP_IDLE_K = k; window.TGP_IDLE_T = performance.now(); } return !n && performance.now() - window.TGP_IDLE_T > 2500; })()", timeout=120000)
            frame = lambda: g.pg.evaluate('TGP.renderer.info.render.frame')
            if a.tone: g.pg.evaluate("t => TGP.setTone(t)", json.loads(a.tone))
            if a.exposure is not None: g.pg.evaluate("e => { TGP.renderer.toneMappingExposure = e; }", a.exposure)
            info = {}
            for p in poses:
                info[p['id']] = g.pg.evaluate(POSE_JS, [p, w, h])
                if a.walk: g.pg.wait_for_function("(() => { const W = TGP.W, n = (W.later ? W.later.length : 0) + (W.tileBusy | 0), k = n + ':' + (W.tiles ? W.tiles.length : 0); if (window.TGP_IDLE_K !== k) { window.TGP_IDLE_K = k; window.TGP_IDLE_T = performance.now(); } return !n && performance.now() - window.TGP_IDLE_T > 1500; })()", timeout=120000)  # the tiles there
                f0 = frame(); time.sleep(a.settle); t0 = time.time()
                while frame() - f0 < 24 and time.time() - t0 < 12: time.sleep(0.1)  # near models and tile detail follow the camera every 0.3 s of game time: a slow renderer needs longer
                g.pg.screenshot(path=os.path.join(a.out, p['id'] + '.png'))
            json.dump({'poses': os.path.realpath(a.poses), 'weather': a.weather, 'tone': a.tone, 'exposure': a.exposure, 'aces': a.aces, 'size': [w, h],
                       'quality': a.quality, 'info': info, 'errors': g.errors, 'src': H.git_info(src)}, open(os.path.join(a.out, 'shots.json'), 'w'), ensure_ascii=False, indent=1)
            print(json.dumps({'ok': not g.errors, 'n': len(poses), 'out': a.out, 'errors': g.errors[:5]}, ensure_ascii=False))
    finally:
        instrument.remove_copy(dst, root, src)

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Crash prototype demo and check (Rapier contacts, parts coming off, debris).

  python3 tools/test/crash_demo.py --out 目錄 [--preset 0] [--video] [--headless]

Three scenes on a Taipei preset, level 'pro' (wheels can come off), each from a fresh placement:
  wall   the car aimed 0.7 rad into the barrier at 45 m/s
  rear   the car 9 m behind a computer car, 18 m/s faster, same heading
  side   the car alongside a computer car at its speed, sliding 8 m/s sideways into it
Every 50 ms the page records the car's speed, yaw rate, damage bits, debris count and the other car's speed and
shove; <out>/crash.json holds the series and a summary, <out>/<scene>_<n>.png frames, <out>/video/*.webm with
--video. Checks: Rapier on, the wall scene loses ≥ 30 % of its speed and spins, a part comes off at that speed,
the rear scene speeds the other car up or shoves it, debris never over the cap and gone 6 s later, no page errors.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402
import instrument  # noqa: E402

SETUP_JS = """() => { const T = TGP; T.setup.level = 'pro'; return { on: T.PHYS.on, walls: T.PHYS.wall ? T.PHYS.wall.live.size : -1 }; }"""

# place the car for one scene; returns where it went (the opponent's index for the opponent scenes)
PLACE_JS = """([scene, k0]) => { const T = TGP, c = T.car, W = T.W;
  T.repairCar(T.carModel, c); T.PHYS.debris && T.PHYS.debris.clear(); T.PHYS.stat.hits = 0;
  const near = (x, z) => { let b = 0, d = 1e18; for (let k = 0; k < W.n; k++) { const e = (W.x[k] - x) ** 2 + (W.z[k] - z) ** 2; if (e < d) { d = e; b = k; } } return b; };
  if (scene === 'wall') { T.placeCar(k0, 0); c.psi += 0.7; c.vx = 45; c.vy = 0; c.r = 0; return { k: k0 }; }
  const live = T.RACE.cars.filter(o => o.x !== undefined && T.state.t >= o.delay && o.v > 8);
  if (!live.length) return { err: 'no computer car moving' };
  const o = live[0], cp = Math.cos(o.psi), sp = Math.sin(o.psi);
  if (scene === 'rear') {
    const x = o.x - cp * 9, z = o.z + sp * 9; T.placeCar(near(x, z), 0); Object.assign(c, { x, z, psi: o.psi, vx: o.v + 18, vy: 0, r: 0 });
  } else { // side: alongside it 2.3 m to its right (0.4 m apart) at its speed, sliding 8 m/s sideways into it
    // on whichever side has the room (lat > 0 is left of the centreline): never start inside the barrier
    const k = o.k % W.n, side = (o.lat || 0) - 2.3 > -(W.hwR[k] - 1.3) ? 1 : -1, x = o.x + sp * 2.3 * side, z = o.z + cp * 2.3 * side;
    T.placeCar(near(x, z), 0); Object.assign(c, { x, z, psi: o.psi, vx: o.v, vy: 8 * side, r: 0 });
  }
  return { opp: T.RACE.cars.indexOf(o), oppV: o.v, oppLat: o.lat, hwL: W.hwL[o.k % W.n], hwR: W.hwR[o.k % W.n] };
}"""

REC_JS = """(opp) => { const T = TGP; window.__R = []; clearInterval(window.__RT); const t0 = performance.now();
  window.__RT = setInterval(() => { const c = T.car, o = opp >= 0 ? T.RACE.cars[opp] : null;
    __R.push({ t: +((performance.now() - t0) / 1000).toFixed(2), v: +Math.hypot(c.vx, c.vy).toFixed(2), r: +c.r.toFixed(2), dmg: T.carModel.dmg | 0,
      deb: T.PHYS.debris ? T.PHYS.debris.count : 0, hits: T.PHYS.stat.hits,
      ov: o ? +o.v.toFixed(2) : null, okl: o ? +(o.kLat || 0).toFixed(2) : null, odmg: o ? o.model.dmg | 0 : null }); }, 50); return true; }"""

STOP_JS = """() => { clearInterval(window.__RT); const s = TGP.PHYS.stat; return { series: window.__R, stepMs: s.steps ? +(s.ms / s.steps).toFixed(4) : null, cap: TGP.PHYS.debris ? TGP.PHYS.debris.maxPieces : null }; }"""


class Rec:
    """browser.new_page with video recording (harness.Game makes its own page)."""
    def __init__(self, br, vdir, size): self.br, self.vdir, self.size = br, vdir, size
    def new_page(self, **kw): return self.br.new_page(record_video_dir=self.vdir, record_video_size={'width': self.size[0], 'height': self.size[1]}, **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True); ap.add_argument('--preset', type=int, default=0)
    ap.add_argument('--video', action='store_true'); ap.add_argument('--headless', action='store_true')
    ap.add_argument('--wall-k', type=int, default=None, help='centreline index for the wall scene (default: a tenth of the lap)')
    ap.add_argument('--src', default=os.path.join(os.path.dirname(__file__), '..', '..'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    src = os.path.realpath(a.src); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'crash-{os.getpid()}')
    instrument.instrument(src, dst, root)
    out = {'src': H.git_info(src), 'scenes': {}, 'fails': []}
    size = (1280, 720)
    try:
        with H.serve(dst) as url, H.chrome(headless=a.headless) as br:
            g = H.Game(Rec(br, os.path.join(a.out, 'video'), size) if a.video else br, url,
                       ['PHYS', 'car', 'carModel', 'RACE', 'placeCar', 'repairCar'], viewport=size).open('high')
            g.taipei(a.preset); g.race_mode('ai'); g.controls(aiCount=3, previewOn=False)
            g.start(until=('race',))
            g.pg.wait_for_function('TGP.PHYS.on', timeout=60000)
            out['setup'] = g.pg.evaluate(SETUP_JS)
            time.sleep(6)  # the computer cars get going
            wall_k = a.wall_k if a.wall_k is not None else g.pg.evaluate('Math.floor(TGP.W.n / 10)')
            for scene in ('wall', 'rear', 'side'):
                pl = g.pg.evaluate(PLACE_JS, [scene, wall_k])
                if pl.get('err'):
                    out['fails'].append(f'{scene}: {pl["err"]}'); continue
                g.pg.evaluate(REC_JS, pl.get('opp', -1))
                for i in range(6):
                    time.sleep(0.5); g.pg.screenshot(path=os.path.join(a.out, f'{scene}_{i}.png'))
                time.sleep(4.5)
                r = g.pg.evaluate(STOP_JS); r['place'] = pl
                ser = r['series']; v0 = ser[0]['v'] if ser else 0
                r['summary'] = {'v0': 45 if scene == 'wall' else v0, 'vMin1s': min((p['v'] for p in ser if p['t'] <= 1.0), default=None), 'rMax': max((abs(p['r']) for p in ser), default=0),
                                'dmg': ser[-1]['dmg'] if ser else 0, 'debMax': max((p['deb'] for p in ser), default=0), 'debEnd': ser[-1]['deb'] if ser else 0,
                                'hits': ser[-1]['hits'] if ser else 0,
                                'oppDv': (max(p['ov'] for p in ser) - ser[0]['ov']) if ser and ser[0]['ov'] is not None else None,
                                'oppShove': max((abs(p['okl']) for p in ser if p['okl'] is not None), default=None)}
                out['scenes'][scene] = r
                H.log(f'{scene}: {r["summary"]}')
            out['errors'] = g.errors
            g.close()
    finally:
        instrument.remove_copy(dst, root, src)
    S = {k: v['summary'] for k, v in out['scenes'].items()}
    f = out['fails']
    if not out.get('setup', {}).get('on'): f.append('Rapier was not on')
    w = S.get('wall')
    if w:
        if not (w['vMin1s'] is not None and w['vMin1s'] < 0.7 * w['v0']): f.append(f'wall: speed {w["v0"]} → {w["vMin1s"]} (want < 70 %)')
        if w['rMax'] < 1: f.append(f'wall: yaw rate {w["rMax"]} (want ≥ 1 rad/s)')
        if not w['dmg']: f.append('wall: nothing came off')
    rr = S.get('rear')
    if rr and not ((rr['oppDv'] or 0) > 1 or (rr['oppShove'] or 0) > 0.3): f.append(f'rear: the other car did not react {rr}')
    for k, s in S.items():
        cap = out['scenes'][k]['cap']
        if cap is not None and s['debMax'] > cap: f.append(f'{k}: {s["debMax"]} pieces over the cap {cap}')
        ser = out['scenes'][k]['series']; last = max((ser[i]['t'] for i in range(1, len(ser)) if ser[i]['deb'] > ser[i - 1]['deb']), default=0)
        if s['debEnd'] and ser[-1]['t'] - last > 5.5: f.append(f'{k}: {s["debEnd"]} pieces still there {ser[-1]["t"] - last:.1f} s after the last ones came')
    if out.get('errors'): f.append('page errors: ' + '; '.join(out['errors'][:3]))
    out['ok'] = not f
    json.dump(out, open(os.path.join(a.out, 'crash.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({'ok': out['ok'], 'fails': f, 'summary': S}, ensure_ascii=False, indent=1))
    sys.exit(0 if out['ok'] else 1)


if __name__ == '__main__':
    main()

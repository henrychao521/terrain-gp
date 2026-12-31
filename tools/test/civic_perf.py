#!/usr/bin/env python3
"""What the institution models cost: python3 tools/test/civic_perf.py [--base CHECKOUT] [--secs 6] [--out FILE]

Stands at four places in the two fullest tiles (t_4_5: Presidential Office, Foreign Ministry, university hospital; t_4_6: main station, Control Yuan) in the
free-driving map (headless Chrome), as a computer (1280 x 720) and as a phone (390 x 844, touch, processor slowed 4 times: a stand-in, not a phone), and measures the
whole frame: from the start of the game's frame callback until the graphics chip has drawn it (a pixel is read back), so the screen's refresh rate plays no part.
Sides: with the models; without them (civic.js left out: there are gaps where they stand); and, with --base, a checkout from before. Draw calls and
triangles are those of all passes of one frame, shadows included. Traffic is not the same in two runs: small differences mean nothing."""
import argparse, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument  # noqa: E402

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
AT = {'t_4_5 中山南路 at the hospital': (3283, 3990, 92), 't_4_5 凱達格蘭大道 at the ministry': (3176.8, 3823.1, 234), 't_4_6 忠孝西路 at the station': (3090, 4668, 42), 't_4_6 中山南路 crossing': (3445, 4517, 145)}
RAF = """(() => { const raf = window.requestAnimationFrame.bind(window); window.PERF = null; window.requestAnimationFrame = f => raf(t => { const R = window.TGP && TGP.renderer, P = window.PERF; if (!R || !P) return f(t);
  const gl = R.getContext(), px = P.px, i = R.info; i.autoReset = false; i.reset(); const t0 = performance.now(); f(t); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); if (i.render.calls) { P.ms.push(performance.now() - t0); P.calls.push(i.render.calls); P.tris.push(i.render.triangles); } }); })()"""
PUT = """([X,Y,h]) => { const W=TGP.W, x=X-W.sx/2, z=(W.z0??W.sz/2)-Y, a=h*Math.PI/180; let bk=0,bd=1e18; for(let k=0;k<W.n;k++){const d=(W.x[k]-x)**2+(W.z[k]-z)**2; if(d<bd){bd=d;bk=k;}} TGP.placeCar(bk,0); TGP.state.mode='shot'; TGP.car.x=x; TGP.car.z=z; TGP.carModel.root.visible=false;
  const y=TGP.Sq(x,z,bk)+1.5; window.TGP_CAM={p:[x,y,z],l:[x+Math.sin(a)*10,y+1,z-Math.cos(a)*10],fov:60}; }"""
IDLE = """(() => { const W=TGP.W, k=(W.later?W.later.length:0)+(W.tileBusy|0)+':'+(W.tiles?W.tiles.length:0); if(window.IK!==k){window.IK=k;window.IT=performance.now();} return performance.now()-window.IT>3000; })()"""


def side(br, url, name, phone, secs, out):
    g = H.Game(br, url, ['TGP_CAM', 'placeCar'], viewport=(390, 844) if phone else (1280, 720)); g.pg.add_init_script(RAF)
    if phone: g.pg.add_init_script("const mm=window.matchMedia.bind(window); window.matchMedia=q=>/coarse/.test(q)?{matches:true,addEventListener(){},addListener(){},removeEventListener(){}}:mm(q);")
    if name == 'without': g.pg.route('**/civic.js*', lambda r: r.fulfill(status=200, content_type='text/javascript', body=''))
    g.open('low' if phone else 'high'); g.taipei(0); g.pg.click('#cityMode button[data-w="walk"]'); g.pg.click('#czFrom button[data-v="0"]'); g.start(until=('race',), timeout=180000)
    if phone: g.pg.context.new_cdp_session(g.pg).send('Emulation.setCPUThrottlingRate', {'rate': 4})
    for at, p in AT.items():
        g.pg.evaluate(PUT, list(p)); time.sleep(1); g.pg.wait_for_function(IDLE, timeout=120000, polling=200); time.sleep(2)
        g.pg.evaluate("window.PERF={px:new Uint8Array(4),ms:[],calls:[],tris:[]}"); time.sleep(secs); q = g.pg.evaluate("(()=>{const P=window.PERF; window.PERF=null; TGP.renderer.info.autoReset=true; const s=(a,f)=>{const b=[...a].sort((x,y)=>x-y); return b[Math.floor((b.length-1)*f)];}; return {frames:P.ms.length,ms_p50:s(P.ms,.5),ms_p95:s(P.ms,.95),calls:s(P.calls,.5),tris:s(P.tris,.5),near:window.TGPCivic?TGPCivic.stats.near:0}; })()")
        out.append(dict(side=name, phone=phone, at=at, **{k: round(v, 1) for k, v in q.items()})); print(json.dumps(out[-1], ensure_ascii=False), flush=True)
    if g.errors: print('errors', name, g.errors[:3])
    g.pg.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--base'); ap.add_argument('--secs', type=float, default=6); ap.add_argument('--runs', type=int, default=2); ap.add_argument('--out'); a = ap.parse_args(); res = []; made = []
    def copy(src, tag): d = os.path.join(instrument.DEFAULT_OUT_ROOT, f'perf-{tag}-{os.getpid()}'); instrument.instrument(os.path.realpath(src), d, instrument.DEFAULT_OUT_ROOT); made.append(d); return d
    try:
        with H.serve(copy(ROOT, 'new')) as url, H.serve(copy(a.base or ROOT, 'base')) as base, H.chrome(headless=True) as br:
            print(br.version, os.getloadavg())
            for r in range(a.runs):
                for phone in (False, True):
                    for name, u in [('with', url), ('without', url)] + [('before', base)] * bool(a.base): side(br, u, name, phone, a.secs, res)
    finally:
        for d in made: shutil.rmtree(d, ignore_errors=True)
    best = {}  # of the runs the quicker one: other work on the machine only ever makes a frame longer
    for q in res: k = (q['phone'], q['at'], q['side']); best[k] = min(best.get(k, q), q, key=lambda v: v['ms_p50'])
    print('\nplace, side: ms middle / 95 %, draw calls, thousand triangles, near models')
    for (ph, at, s), q in sorted(best.items(), key=lambda v: (v[0][0], v[0][1], v[0][2])): print(f"{'phone' if ph else 'computer':8} {at:36} {s:8} {q['ms_p50']:6} /{q['ms_p95']:6}  {q['calls']:6.0f}  {q['tris'] / 1000:7.0f}  {q['near']}")
    if a.out: json.dump(res, open(a.out, 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__': main()

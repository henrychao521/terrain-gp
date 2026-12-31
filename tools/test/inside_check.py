#!/usr/bin/env python3
"""Nothing that stands on the ground has its middle inside a building: trees, street lamps, parked cars and scooters, post boxes, cabinets, bus poles and the rest of the street furniture.

  python3 tools/test/inside_check.py [--src DIR] [--places slug,slug]      exit 1 on any

The buildings do not come from the game: they are read from models/taipei/footprints.json (the tiles as built, the colliders of the institutions) and from the outlines of the
institution records themselves (data/civic), those in the place of a landmark included. Trees, lamps (not those on a viaduct: a market stands under one) and parked vehicles are asked for the whole map, the street furniture
(laid out block by block) within 400 m of each of --places.
"""
import argparse, json, os, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument  # noqa: E402
HERE = os.path.dirname(os.path.abspath(__file__))
ASK = """async () => { const F=TGPFurniture.state, M=TGP.W.M, P=TGPPark, R=TGPRoam, o={}; o.tree=F.c.trees.map(t=>[t[0],t[1]]);
 const L=TGPGround.lay(-1e4,-1e4,1e4,1e4); while(!L.next().done); o.lamp=TGPGround.ctx.lamps.filter(l=>l.y-TGPGround.ctx.H(l.x,l.z)<2.5).map(l=>[l.x,l.z]); o.unlit=TGPGround.ctx.unlit;
 o.scooter=M.park.scooters.map(s=>P.put(s)).filter(Boolean).map(p=>[p.x,p.z]); o.car=[]; for(const k of R.net.sm.runs.keys()) for(const b of R.bays(k)) if(b.o) o.car.push([b.o.x,b.o.z]);
 o.spot=TGP.CLUTTER.spots.filter(s=>!s.overhead).map(s=>[s.x,s.z]); const u=o.unlit, up=TGPGround.ctx.lamps.length-o.lamp.length; delete o.unlit; return {o,u,up,sx:M.sx,sz:M.sz}; }"""
GO = """([x,y]) => { const W=TGP.W,X=x-W.sx/2,Z=W.sz/2-y; TGP.state.mode='shot'; TGP.car.x=X; TGP.car.z=Z; window.TGP_CAM={p:[X,30,Z],l:[X+10,20,Z+10],fov:60}; window.TGP_IDLE_K=null; }"""
IDLE = """() => { const B=[...TGPRoam.blocks.map.values()], n=TGPFurniture.state.all.length, k=B.length+':'+n+':'+B.some(o=>!o.done||!o.furn); if(window.TGP_IDLE_K!==k){window.TGP_IDLE_K=k;window.TGP_IDLE_T=performance.now();} return performance.now()-window.TGP_IDLE_T>6000; }"""
FURN = """([x,y]) => { const W=TGP.W,X=x-W.sx/2,Z=W.sz/2-y; return TGPFurniture.state.all.filter(p=>!p.over&&Math.hypot(p.x-X,p.z-Z)<400).map(p=>[p.k,p.x,p.z]); }"""


def polygons(src):
    from shapely.geometry import Polygon
    fp = json.load(open(os.path.join(src, 'models/taipei/footprints.json'))); osm = json.load(open(os.path.join(src, 'data/taipei_osm.json'))); out = []
    ring = lambda v: Polygon([(v[i] / 10, v[i + 1] / 10) for i in range(0, len(v) - 1, 2)]).buffer(0)
    for t in fp['tiles'].values(): out += [('building', ring(b[1:])) for b in t['b'] if len(b) > 6]
    out += [('institution', ring(b[1:])) for b in fp.get('civic', []) if len(b) > 6]
    sys.path.insert(0, os.path.join(src, 'tools/blender'))
    import build_civic as C
    ix = {i['s'] for L in json.load(open(os.path.join(src, 'models/taipei/civic/index.json')))['tiles'].values() for i in L}; at = {}
    for r, _ in C.records():
        if r['slug'] not in ix: continue
        c = r.get('claims') or {}
        if c.get('by') == 'none' and not (c.get('landmarks') or c.get('solid')): Q = []  # a gate or a wall: its colliders above
        else: Q = C.claims.outlines({**r, 'claims': None})
        out += [(r['slug'], Polygon(p, h).buffer(0)) for p, h in Q]; at[r['slug']] = r['at'] if r.get('at') else [sum(v) / len(r['ring']) for v in zip(*r['ring'])] if r.get('ring') else None
    return out, at, len(osm['landmarks'])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--src', default=os.path.join(HERE, '..', '..')); ap.add_argument('--out')
    ap.add_argument('--places', default='cbc,ntu_gate,concert_hall,guest_house,s_w407652691,s_r4790917,s_r7340863,city_hall,s_w360055530,s_r4793821'); a = ap.parse_args()
    from shapely import STRtree, points
    src = os.path.realpath(a.src); P, at, nl = polygons(src); T = STRtree([p for _, p in P]); print(len(P), 'outlines', flush=True)
    def inside(L):
        if not L: return []
        q = points(L); i, j = T.query(q, predicate='within'); hit = {}
        for a_, b in zip(i, j): hit.setdefault(int(a_), P[b][0])
        return [(L[k], n) for k, n in hit.items()]
    root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'inside-{os.getpid()}'); instrument.instrument(src, dst, root); bad = 0; res = {}
    def tell(kind, L):
        nonlocal bad
        b = inside(L); bad += len(b); res[kind] = {'n': len(L), 'inside': [[round(x, 1), round(y, 1), n] for (x, y), n in b]}; by = {}
        for _, n in b: by[n] = by.get(n, 0) + 1
        print(f"{'FAIL' if b else 'ok  '} {kind}: {len(b)} of {len(L)} inside a building", dict(sorted(by.items(), key=lambda q: -q[1])[:12]) or '', [[round(v) for v in p] for p, _ in b[:4]] or '', flush=True)
    try:
        with H.serve(dst) as url, H.chrome(headless=True) as br:
            g = H.Game(br, url, ['CLUTTER', 'W', 'TGP_CAM', 'placeCar', 'car', 'state'], viewport=(640, 360)); g.open('high'); g.taipei(0); g.pg.click('#cityMode button[data-w="walk"]'); g.pg.click('#czFrom button[data-v="0"]'); g.start(until=('race',), timeout=120000)
            g.pg.wait_for_function('() => window.TGPFurniture && TGPFurniture.state && TGPGround.ctx && TGPGround.ctx.lamps && TGPRoam.net && TGPPark.ready(TGP.W.group) && !(TGP.W.later || []).length', timeout=240000)
            r = g.pg.evaluate(ASK); xy = lambda L: [(x + r['sx'] / 2, r['sz'] / 2 - z) for x, z in L]
            for k, L in r['o'].items(): tell(k, xy(L))
            print('     lamps on a viaduct, above what stands under it, not judged:', r['up'], '; lamps of the data with nowhere to stand:', r['u'])
            for s in a.places.split(','):
                if not at.get(s): print('no place', s); continue
                g.pg.evaluate(GO, at[s])
                try: g.pg.wait_for_function(IDLE, timeout=90000)
                except Exception: print('   the blocks at', s, 'did not come to rest; what is there is checked')
                f = g.pg.evaluate(FURN, at[s]); kinds = {}
                for k, *_ in f: kinds[k] = kinds.get(k, 0) + 1
                tell('furniture ' + s, xy([q[1:] for q in f])); print('      ', kinds)
                if not f: bad += 1; print('FAIL no furniture at all')
            if g.errors: bad += 1; print('FAIL errors', g.errors[:3])
            if a.out: json.dump(res, open(a.out, 'w'), ensure_ascii=False)
            print('done,', bad, 'wrong', flush=True); threading.Timer(8, lambda: (instrument.remove_copy(dst, root, src), os._exit(1 if bad else 0))).start()  # Chrome sometimes never closes
    finally: instrument.remove_copy(dst, root, src)
    os._exit(1 if bad else 0)


if __name__ == '__main__': main()

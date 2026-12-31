#!/usr/bin/env python3
"""The institution models in the running game (civic.js): python3 tools/test/civic_run.py [--slug zongtongfu]

Stands beside one institution in the free-driving map (headless Chrome), as a computer and as a phone, and checks: its tile brings it; the near mesh shows
beside it and the far one from a distance, never both; its lettering takes the right letters from the picture, upright and not mirrored; thin parts are left out on the phone; nothing stays in memory when the tile is dropped; and with the
file blocked a plain box stands in its place. The exit code is the number of failed checks."""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
import build_civic as C  # noqa: E402

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
LOOK = """([x,y,back]) => { const W=TGP.W, X=x-W.sx/2, Z=W.sz/2-y; let bk=0,bd=1e18; for(let k=0;k<W.n;k++){const d=(W.x[k]-X-back)**2+(W.z[k]-Z)**2; if(d<bd){bd=d;bk=k;}} TGP.placeCar(bk,0); TGP.state.mode='shot'; TGP.car.x=X+back; TGP.car.z=Z; window.TGP_CAM={p:[X+back,14,Z],l:[X,12,Z],fov:60}; }"""
STATE = """slug => { const out={near:0,far:0,tris:0,have:false,box:0}; for(const T of TGP.W.tiles||[]){ const c=T.sc.userData.institutions; if(c) for(const s of c.sets) if(s.items.some(i=>i.s===slug)){ out.have=true; out.on=s.on; out.near=s.near.filter(m=>m.visible).length; out.tris=s.near.reduce((a,m)=>a+m.geometry.index.count/3,0); out.far=s.far.reduce((a,[x,i,q])=>a+(x.array.slice(i,i+q.length).some(v=>v)?1:0),0); } } out.box=TGPCivic.stats.fallback; out.geo=TGP.renderer.info.memory.geometries; return out; }"""
# every letter is one square: which cell of text.webp it shows (as the picture is loaded), and which way up it stands
LETTERS = """([slug,chars,cols,rows]) => { const out={n:0,read:'',wrong:'',down:0,mirrored:0}; let pic=null; for(const T of TGP.W.tiles||[]){ const c=T.sc.userData.institutions; if(c) for(const s of c.sets) if(s.items.some(i=>i.s===slug)) for(const m of s.near) if(m.material.name==='civic_text'){
  pic=m.material.alphaMap; if(!pic||!pic.image) return {n:0,read:'',wrong:'no picture',down:0,mirrored:0}; const p=m.geometry.attributes.position, u=m.geometry.attributes.uv, N=m.geometry.attributes.normal, q=m.geometry.index.array, seen=new Set(), V=(a,i,k)=>k===0?a.getX(i):k===1?a.getY(i):a.getZ(i);
  for(let t=0;t<q.length;t+=3){ const v=[q[t],q[t+1],q[t+2]], img=i=>{const y=u.getY(i); return pic.flipY?1-y:y;}, cu=(u.getX(v[0])+u.getX(v[1])+u.getX(v[2]))/3, cv=(img(v[0])+img(v[1])+img(v[2]))/3, ch=chars[Math.floor(cv*rows)*cols+Math.floor(cu*cols)]||'?';
    out.n++; if(t%6===0||q.length%6) out.read+=ch; const hi=v.reduce((a,b)=>p.getY(a)>=p.getY(b)?a:b), lo=v.reduce((a,b)=>p.getY(a)<p.getY(b)?a:b); if(img(hi)>=img(lo)) out.down++;
    let d=0; const n=[N.getX(v[0]),N.getY(v[0]),N.getZ(v[0])]; for(const [a,b] of [[0,1],[1,2],[2,0]]) d+=((p.getX(v[b])-p.getX(v[a]))*n[2]-(p.getZ(v[b])-p.getZ(v[a]))*n[0])*(u.getX(v[b])-u.getX(v[a])); if(d<0) out.mirrored++; } } } return out; }"""
COUNT = """() => { let n=0; window.CIVIC_GONE=0; for(const T of TGP.W.tiles||[]) T.sc.traverse(o=>{ if(o.userData.civic==='near'||o.userData.civic==='far'){ n++; o.geometry.addEventListener('dispose',()=>window.CIVIC_GONE++); } }); return n; }"""
bad = []
def check(ok, what, more=''): print('ok  ' if ok else 'FAIL', what, more, flush=True); ok or bad.append(what)
def game(br, url, phone, block=None):
    g = H.Game(br, url, ['TGP_CAM', 'placeCar'], viewport=(800, 400))
    if phone: g.pg.add_init_script("const mm=window.matchMedia.bind(window); window.matchMedia=q=>/coarse/.test(q)?{matches:true,addEventListener(){},addListener(){},removeEventListener(){}}:mm(q);")
    if block: g.pg.route('**/' + block, lambda r: r.abort())
    g.open('high'); g.taipei(0); g.pg.click('#cityMode button[data-w="walk"]'); g.pg.click('#czFrom button[data-v="0"]'); g.start(until=('race',), timeout=120000); return g
def wait(g, slug, f, secs=60):
    t = time.time(); s = {}
    while time.time() - t < secs:
        s = g.pg.evaluate(STATE, slug)
        if f(s): return s
        time.sleep(0.4)
    return s
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--slug', default='zongtongfu'); a = ap.parse_args()
    ix = json.load(open(os.path.join(ROOT, 'models/taipei/civic/index.json'))); t, it = next((t, i) for t, L in ix['tiles'].items() for i in L if i['s'] == a.slug); x0, y0, x1, y1 = it['b']; rec = {r['slug']: r for r, _ in C.records()}; words = ''.join(q['v'] for i in ix['tiles'][t] if i['s'] == a.slug or it.get('g') and i.get('g') == it['g'] for q in rec[i['s']].get('text') or []).replace(' ', ''); thin = next(q for q in C.load(os.path.join(C.D, 'index.json'))['items'].values() if q['slug'] == a.slug); mid = [(x0 + x1) / 2, (y0 + y1) / 2]; k = it.get('k', 1)
    dst = os.path.join(instrument.DEFAULT_OUT_ROOT, f'civic-{os.getpid()}'); instrument.instrument(ROOT, dst, instrument.DEFAULT_OUT_ROOT); half = (x1 - x0) / 2; tris = {}
    try:
        with H.serve(dst) as url, H.chrome(headless=True) as br:
            for phone in (False, True):
                n = 'phone' if phone else 'computer'; R = (120 if phone else 220) * k; g = game(br, url, phone)
                g.pg.evaluate(LOOK, [*mid, half + R * 0.4]); s = wait(g, a.slug, lambda s: s['have'] and s['on']); check(s['have'] and s['near'] > 0 and s['far'] == 0, f'{n}: near mesh beside it, far one hidden', s); tris[phone] = s['tris']
                if words:
                    L = g.pg.evaluate(LETTERS, [a.slug, C.load(C.GLYPHS)['chars'], C.COLS, C.ROWS]); odd = sorted({c for c in L['read'] if c not in words}); check(L['n'] > 0 and not odd and not L['down'] and not L['mirrored'] and set(L['read']) <= set(words), f'{n}: lettering', {**L, 'odd': odd})
                g.pg.evaluate(LOOK, [*mid, half + min(R * 1.25, 460 if phone else 800)]); s = wait(g, a.slug, lambda s: s['have'] and not s['on'], 15); check(s['have'] and s['near'] == 0 and s['far'] > 0, f'{n}: far mesh at {min(R * 1.25, 460 if phone else 800):.0f} m', s)
                if phone:
                    n0 = g.pg.evaluate(COUNT); g.pg.evaluate(LOOK, [mid[0] + 1800, mid[1] - 900, 0]); s = wait(g, a.slug, lambda s: not s['have'], 30); gone = g.pg.evaluate('window.CIVIC_GONE'); check(not s['have'] and gone > 0, 'phone: thrown away with its tile', f'{gone} of {n0} meshes near the start')
                check(not g.errors, f'{n}: no errors', g.errors[:3]); g.pg.close()
            check(tris[True] < tris[False] or thin['near'] == thin['near_phone'], 'phone: thin parts left out', f'{tris[True]:.0f} of {tris[False]:.0f} triangles' + ('' if thin['near'] != thin['near_phone'] else ' (the model has none)'))
            g = game(br, url, False, 'c' + t[1:] + '.gltf'); g.pg.evaluate(LOOK, [*mid, half + 80]); s = wait(g, a.slug, lambda s: s['box'] > 0); check(s['box'] > 0 and not s['have'], 'file blocked: a plain box after the retries', s); g.pg.close()
    finally:
        import shutil; shutil.rmtree(dst, ignore_errors=True)
    sys.exit(len(bad))
if __name__ == '__main__': main()

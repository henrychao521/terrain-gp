#!/usr/bin/env python3
"""Where the patrol cars have their beats (PLACES in police.js): finds the places beside the first five, on the streets as they are now.

  python3 tools/test/police_homes.py [--new N] [--write]        a few minutes, headless; --write puts the list into police.js

The first five stay as they are: they were found for the 5600 x 4200 m map (police_check.py homes). The game uses the five of the list that are nearest to
the player. The new ones are taken from about 900 places on real streets (secondary or higher, near the starting places tertiary as well): those that make the
mean way along the streets from the nearest of the list to any place in the city (300 of them, drawn at random by street length, always the same ones) as
short as it can get, while each starting place of the walk has one within about 800 m along the streets. Six new ones for 51 km2 is the density the first
five had on 23.5 km2, and as many for the same length of streets is what --new is by default: 11 places on 560 km of lanes.
Where the bridges are closed (永和) the streets are a part of their own, and only cars that have their place there can come: each such part with a starting place
of the walk gets places of its own as well, at least five, found in the same way, so that all five cars are there. Run it again whenever the streets have changed. Prints one line of JSON: the list, and for each part the mean way,
the way to each starting place, and what the five nearest alone would give (the cars that are really there)."""
import argparse, json, os, re, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument
FIND = """async ([NEW,STARTS])=>{const P=TGPPolice,N=TGPRoam.net,M=N.M,X=N.X,Z=N.Z,nap=()=>new Promise(r=>setTimeout(r,0));
 const parts=[...new Set(N.live.map(e=>e.pt))].sort((a,b)=>a-b),out={map:[M.sx,M.sz],places:[],parts:[]};for(const pt of parts){const E=N.live.filter(e=>e.pt===pt),main=pt===parts[0],km=E.reduce((a,e)=>a+e.l,0)/1000,ST=STARTS.filter(([x,z,hx,hz])=>P.near(x,z,hx,hz).pt===pt);if(!main&&!ST.length)continue;const R=await search(E,main?P.PLACES.slice(0,5):[],ST,main?NEW??Math.max(0,Math.round(11*km/560)-5):Math.max(5,Math.round(11*km/560)),main?2:3);out.places.push(...R.places);out.parts.push(R);}return out;
 async function search(E,OLD,STARTS,NEW,CL){let r=12345;const rnd=()=>(r=(r*1103515245+12345)&0x7fffffff)/0x7fffffff;
 const drawer=f=>{const L=E.filter(f),C=[];let s=0;for(const e of L)C.push(s+=e.l);return()=>{const v=rnd()*s;let a=0,b=L.length-1;while(a<b){const m=(a+b)>>1;if(C[m]<v)a=m+1;else b=m;}return L[a];};};
 const anyPlace=drawer(e=>e.r.c<=3),good=drawer(e=>e.r.c<=CL&&e.l>25&&!/橋|快速|高架|地下|隧道/.test(e.r.n));
 const T=[],TP=[];for(let i=0;i<300;i++){const e=anyPlace(),f=rnd()*e.l,x=X[e.a]+e.tx*f-e.tz*3,z=Z[e.a]+e.tz*f+e.tx*3;TP.push([x,z]);T.push(P.field(x,z,e.tx,e.tz));if(i%30===0)await nap();}
 const S=STARTS.map(([x,z,hx,hz])=>P.field(x,z,hx,hz));
 const row=e=>[Math.round(X[e.a]+e.tx*e.l/2+M.sx/2),Math.round(M.z0-Z[e.a]-e.tz*e.l/2),+e.tx.toFixed(2),+e.tz.toFixed(2)];
 const cand=[];for(let i=0;i<700;i++)cand.push(good());for(const s of S)for(const e of E)if(e.r.c<=3&&e.l>20&&s.D[e.id]<760&&s.D[e.id]>250&&rnd()<.4)cand.push(e);
 const H0=P.HOMES[0],from=[];for(const h of [...OLD,...cand.map(row)]){P.HOMES[0]=h;const o=P.make(0);from.push({h,d:T.map(F=>Math.min(P.way(o,F).d,2e4)),s:S.map(F=>P.way(o,F).d)});if(from.length%40===0)await nap();}P.HOMES[0]=H0;
 const old=from.slice(0,OLD.length),C=from.slice(OLD.length),d0=T.map((_,t)=>Math.min(...old.map(o=>o.d[t]))),s0=S.map((_,k)=>Math.min(...old.map(o=>o.s[k])));
 const cost=h=>{let a=0;for(let t=0;t<T.length;t++){let m=d0[t];for(const i of h)if(C[i].d[t]<m)m=C[i].d[t];a+=m;}a/=T.length;for(let k=0;k<S.length;k++){let m=s0[k];for(const i of h)if(C[i].s[k]<m)m=C[i].s[k];if(m>760)a+=(m-760)*5+500;}return a;};
 let best=[],bc=1e9;for(let run=0;run<4;run++){let h=Array.from({length:NEW},()=>Math.floor(rnd()*C.length)),c=cost(h);for(let it=0;it<6;it++){let any=false;for(let k=0;k<NEW;k++){for(let i=0;i<C.length;i++){const g=h.slice();g[k]=i;const q=cost(g);if(q<c-1e-6){c=q;h=g;any=true;}}await nap();}if(!any)break;}if(c<bc){bc=c;best=h;}}
 const L=[...old,...best.map(i=>C[i]).sort((a,b)=>a.h[0]-b.h[0])],W=T.map((_,t)=>Math.min(...L.map(o=>o.d[t]))),five=T.map((_,t)=>{const[x,z]=TP[t];return Math.min(...L.slice().sort((a,b)=>Math.hypot(a.h[0]-M.sx/2-x,M.z0-a.h[1]-z)-Math.hypot(b.h[0]-M.sx/2-x,M.z0-b.h[1]-z)).slice(0,5).map(o=>o.d[t]));}),q=(A,f)=>Math.round(A.slice().sort((a,b)=>a-b)[Math.floor(A.length*f)]),mean=A=>Math.round(A.reduce((a,b)=>a+b,0)/A.length);
 const near=h=>{const e=E.reduce((b,e)=>{const x=X[e.a]+e.tx*e.l/2+M.sx/2-h[0],y=M.z0-Z[e.a]-e.tz*e.l/2-h[1],d=x*x+y*y;return d<b[0]?[d,e]:b;},[1e18,null])[1];return e.r.n;};
 return{live_km:+(E.reduce((a,e)=>a+e.l,0)/1000).toFixed(1),candidates:C.length,places:L.map(o=>o.h),streets:L.map(o=>near(o.h)),mean_way_m:mean(W),p50:q(W,.5),p90:q(W,.9),max:Math.round(Math.max(...W)),mean_way_first_five_m:OLD.length?mean(d0):undefined,mean_way_of_the_five_nearest_m:mean(five),to_starts_m:S.map((_,k)=>Math.round(Math.min(...L.map(o=>o.s[k]))))};}}"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--new', type=int, help='places beside the first five in the largest part'); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
    src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'homes-{os.getpid()}'); instrument.instrument(src, dst, root); code = 1
    try:
        with H.serve(dst) as url, H.chrome(headless=True) as br:
            starts, q = [], 0
            while True:  # every starting place of the walk in turn: where the car is put, and the way it faces
                g = H.Game(br, url, ['CZ', 'W', 'car'], viewport=(500, 300)); g.open('low'); pg = g.pg
                pg.wait_for_function("TGP.CITY.taipei && !document.querySelector('#btnStart').disabled", timeout=120000)
                pg.click('.step[data-pane="map"]'); pg.click('#cityMode button[data-w="walk"]'); n = pg.locator('#czFrom button').count(); pg.click(f'#czFrom button[data-v="{q}"]'); g.start(until=('race',), timeout=180000)
                starts.append(pg.evaluate('()=>[TGP.car.x,TGP.car.z,Math.cos(TGP.car.psi),-Math.sin(TGP.car.psi)]')); q += 1
                if q >= n: break
                pg.close()
            r = pg.evaluate(FIND, [a.new, starts]); r['errors'] = g.errors[:4]; print(json.dumps(r, ensure_ascii=False), flush=True); code = 0
            if a.write:
                p = os.path.join(src, 'police.js'); s = open(p, encoding='utf-8').read(); t, k = re.subn(r'/\*PLACES\*/.*?/\*END\*/', lambda m: '/*PLACES*/' + ', '.join(json.dumps(h) for h in r['places']) + '/*END*/', s, flags=re.S)
                if k != 1: raise SystemExit('police.js: the mark /*PLACES*/ ... /*END*/ is not there exactly once')
                open(p, 'w', encoding='utf-8').write(t); print('police.js written', file=sys.stderr)
    except BaseException: traceback.print_exc(); code = 2
    finally: instrument.remove_copy(dst, root, src); sys.stdout.flush(); os._exit(code)  # closing Chrome can hang for minutes


if __name__ == '__main__': main()

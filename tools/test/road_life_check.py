#!/usr/bin/env python3
"""Lines and traffic of one Taipei circuit, and of free driving opened straight from the start page.
usage: road_life_check.py [preset 0|1|2] [race|walk]
race: no solid line or arrow on a zebra, no waiting car or parked car on a lane where traffic drives, no two moving cars in one another (scooters: rider_traffic_check.py), no parked car on the paving, a scooter or a tree.
walk: free driving as the first world of the page: every block dressed without an error, no car appearing close in front of the player."""
import json, os, sys
import harness as H, instrument
RACE = """async()=>{const W=TGP.W,B=TGPLife.state,o={over:W.marks.over,arrows:W.marks.arrows,flow:B.flow.reduce((a,l)=>a+l.cars.length,0),waiting:B.cars.length,parked:B.parked.length};
 const pos=(l,s)=>{let i=0;while(i+2<l.cum.length&&l.cum[i+1]<s)i++;const f=(s-l.cum[i])/(l.cum[i+1]-l.cum[i]||1);return[l.p[i][0]+(l.p[i+1][0]-l.p[i][0])*f,l.p[i][1]+(l.p[i+1][1]-l.p[i][1])*f];},P=[];for(const l of B.flow)for(let s=0;s<l.L;s+=1)P.push(pos(l,s));
 const hit=(x,z,m)=>P.some(p=>Math.abs(p[0]-x)<m&&Math.abs(p[1]-z)<m&&Math.hypot(p[0]-x,p[1]-z)<m);o.n_waiting=0;for(const l of B.lanes)for(const c of l.cars){const p=pos(l,c.stop);if(hit(p[0],p[1],1.9))o.n_waiting++;}
 o.n_parked=B.parked.filter(c=>[-2,0,2].some(f=>hit(c.x+c.tx*f,c.z+c.tz*f,1.6))).length;{const W=TGP.W,Pk=TGPPark.state,on=(c,x,z,m)=>Math.abs((x-c.x)*c.tx+(z-c.z)*c.tz)<2.3+m&&Math.abs((x-c.x)*c.tz-(z-c.z)*c.tx)<.95+m,S=W.M.park&&Pk?W.M.park.scooters.map(q=>TGPPark.put(q)).filter(Boolean):[];o.n_on_scooter=B.parked.filter(c=>S.some(p=>on(c,p.x,p.z,.3))).length;o.n_on_tree=Pk?B.parked.filter(c=>(Pk.c.trees||[]).some(t=>on(c,t[0],t[1],.1))).length:0;o.n_on_paving=Pk?B.parked.filter(c=>[[2.2,.8],[2.2,-.8],[-2.2,.8],[-2.2,-.8]].some(([f,t])=>{const x=c.x+c.tx*f-c.tz*t,z=c.z+c.tz*f+c.tx*t;return Pk.c.G(x,z)>Pk.c.H(x,z)+.05;})).length:0;}o.n_overlap=0;const seen=new Set();for(let t=0;t<40;t++){await new Promise(r=>setTimeout(r,250));const L=[];B.flow.forEach((l,i)=>l.cars.forEach((c,j)=>c.type!=='moto'&&L.push([-1.5,0,1.5].map(d=>pos(l,Math.max(0,Math.min(l.L-.01,c.s+d)))))));for(let a=0;a<L.length;a++)for(let b=a+1;b<L.length;b++)if(L[a].some(u=>L[b].some(v=>Math.hypot(u[0]-v[0],u[1]-v[1])<1.6)))seen.add(a+','+b);}o.n_overlap=seen.size;return o;}"""
WALK = """async()=>{const R=TGPRoam,T=R.traffic,on=new Map();let pop=0,n=0,near=1e9;const t0=performance.now(),D=[];let tl=t0;while(performance.now()-t0<25000){await new Promise(r=>requestAnimationFrame(r));const t=performance.now();D.push(t-tl);tl=t;const late=R.time-T.jump>3.5;for(const c of T.cars){const was=on.get(c);if(c.on&&!was){n++;const x=c.x-T.me.x,z=c.z-T.me.z,d=Math.hypot(x,z);if(late&&d<140&&(x*T.me.hx+z*T.me.hz)/d>0.45){pop++;near=Math.min(near,d);}}on.set(c,c.on);}}
 D.sort((a,b)=>a-b);const o={cars:T.cars.filter(c=>c.on).length,spawned:n,n_pop:pop,nearest:near<1e9?Math.round(near):null,blocks:[...R.blocks.map.values()].filter(b=>b.done).length,drove:Math.round(Math.hypot(T.me.x-window.X0[0],T.me.z-window.X0[1])),frame_ms:[D[D.length>>1],D[D.length*.95|0]].map(v=>+v.toFixed(1))};return o;}"""
def main():
    p = int(sys.argv[1]) if len(sys.argv) > 1 else 0; mode = sys.argv[2] if len(sys.argv) > 2 else 'race'
    src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'roadlife-{os.getpid()}'); instrument.instrument(src, dst, root); ok = False
    try:
        with H.serve(dst) as url, H.chrome(headless=True) as br:
            g = H.Game(br, url, ['CZ', 'W', 'czAuto', 'car'], viewport=(960, 540), dpr=1); g.open('high'); pg = g.pg
            if mode == 'walk': pg.click('.step[data-pane="map"]'); pg.click('#cityMode button[data-w="walk"]'); pg.click(f'#czFrom button[data-v="{p}"]'); g.start(until=('race',), timeout=120000); pg.evaluate("()=>{window.X0=[TGP.car.x,TGP.car.z];TGP.czAuto(true,true)}"); r = pg.evaluate(WALK)
            else: g.taipei(p); g.start(until=('lights', 'race')); pg.wait_for_function("()=>TGPLife.state&&TGPLife.state.flow", timeout=60000); r = pg.evaluate(RACE)
            ok = not g.errors and not any(r[k] for k in r if k.startswith('n_')) and (mode == 'walk' and r['blocks'] > 4 and r['cars'] > 10 or mode == 'race' and r['over'] == [0, 0])
            print(json.dumps({'preset': p, 'mode': mode, 'ok': ok, **r, 'errors': g.errors[:4]}, ensure_ascii=False), flush=True)
            instrument.remove_copy(dst, root, src); os._exit(not ok)  # Chrome sometimes never closes
    finally: instrument.remove_copy(dst, root, src)
main()

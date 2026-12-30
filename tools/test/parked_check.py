#!/usr/bin/env python3
"""Cars and scooters parked along the streets of the leisure mode (data/parking.json): none on a lane that is driven, on a crossing street, near a zebra or in a building.

  python3 tools/test/parked_check.py [start 0-2] [shots_dir]      exit 1 on a failure

Brute force over the whole map, with none of the grids that placed them: the corners of every car against every street and footprint, and every
line a car can drive (each edge with each way on, both lanes) against every parked car. Then the player's car is driven into one.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument
CHECK = """()=>{const R=TGPRoam,N=R.net,M=TGP.W.M,all=[],ms=[];for(const k of N.sm.runs.keys()){const t=performance.now();R.bays(k);ms.push(performance.now()-t);}ms.sort((a,b)=>a-b);for(const k of N.sm.runs.keys())for(const b of R.bays(k))all.push(b);const cars=all.filter(b=>b.o).map(b=>b.o),T={};for(const o of cars)T[o.type]=(T[o.type]||0)+1;
 const bad={street:[],zebra:[],building:[],line:[],pair:[]},cs=12,G=new Map(),key=(x,z)=>Math.floor(x/cs)+','+Math.floor(z/cs);for(const o of cars){const k=key(o.x,o.z);G.has(k)?G.get(k).push(o):G.set(k,[o]);}
 const near=(x,z,f)=>{const i=Math.floor(x/cs),j=Math.floor(z/cs);for(let a=-1;a<=1;a++)for(let b=-1;b<=1;b++)for(const o of G.get((i+a)+','+(j+b))||[])f(o);},say=o=>[+o.x.toFixed(1),+o.z.toFixed(1)];
 const roads=N.roads.filter(r=>r.ok);
 for(const o of cars){let own=1e9;const C=[[2.3,.9],[2.3,-.9],[-2.3,.9],[-2.3,-.9]].map(([f,t])=>[o.x+o.tx*f-o.tz*t,o.z+o.tz*f+o.tx*t]);
  for(const r of roads)for(let i=0;i+3<r.p.length;i+=2){const x=r.p[i],z=r.p[i+1],dx=r.p[i+2]-x,dz=r.p[i+3]-z,l=Math.hypot(dx,dz);if(l<.05||Math.min(x,x+dx)-20>o.x||Math.max(x,x+dx)+20<o.x||Math.min(z,z+dz)-20>o.z||Math.max(z,z+dz)+20<o.z)continue;const tx=dx/l,tz=dz/l,al=Math.abs(tx*o.tx+tz*o.tz);
   for(const [a,b] of C){const f=(a-x)*tx+(b-z)*tz;if(f<0||f>l)continue;const d=Math.abs((a-x)*tz-(b-z)*tx);if(al<.94&&d<r.hw){bad.street.push([...say(o),r.n,+d.toFixed(1)]);i=1e9;break;}}}
  for(const z of N.zebra){const f=Math.abs((o.x-z.x)*z.tx+(o.z-z.z)*z.tz),t=Math.abs((o.x-z.x)*z.tz-(o.z-z.z)*z.tx);if(t<z.hw&&f<7)bad.zebra.push(say(o));}
  for(const b of M.blds){const p=b.p;if(Math.abs(p[0]-o.x)>150||Math.abs(p[1]-o.z)>150)continue;for(const [a,q] of C){let c=false;for(let i=0,j=p.length/2-1;i<p.length/2;j=i++){const xi=p[i*2],zi=p[i*2+1],xj=p[j*2],zj=p[j*2+1];if((zi>q)!==(zj>q)&&a<(xj-xi)*(q-zi)/(zj-zi)+xi)c=!c;}if(c){bad.building.push(say(o));break;}}}
  near(o.x,o.z,q=>{if(q!==o&&Math.hypot(q.x-o.x,q.z-o.z)<4.6&&Math.abs((q.x-o.x)*o.tz-(q.z-o.z)*o.tx)<1.9)bad.pair.push(say(o));});}
 let n=0,min=9,H=new Map();for(const e of N.live)for(const f of N.next[e.id])for(const k of [0,1]){const g=N.next[f.id][0],P=R.line([e,f,g].filter(Boolean),k);n++;for(let i=1;i<P.n-1;i++)near(P.x[i],P.z[i],o=>{const dx=o.x-P.x[i],dz=o.z-P.z[i],f=Math.abs(dx*o.tx+dz*o.tz),t=Math.abs(dx*o.tz-dz*o.tx);if(f<2.6&&t<min)min=t;if(f<3&&t<1.95){const h=say(o)+'';if(!H.has(h)||H.get(h)[2]>t)H.set(h,[...say(o),+t.toFixed(2),e.r.n,f.r&&f.r.n]);}});}
 bad.line=[...H.values()].sort((a,b)=>a[2]-b[2]);const out={bays:all.length,ms_per_block:[ms[ms.length>>1],ms[ms.length*.95|0],ms[ms.length-1]].map(v=>+v.toFixed(1)),loop:all.filter(b=>b.loop).length,cars:cars.length,T,lines:n,closest:+min.toFixed(2)};for(const k in bad){out['n_'+k]=bad[k].length;out[k]=bad[k].slice(0,k==='line'?40:6);}return out;}"""
SCOOT = """()=>{const P=TGPPark,R=TGPRoam,N=R.net,M=TGP.W.M,W=TGP.W;if(!M.park||!P.state)return null;const S=M.park.scooters.map(o=>P.put(o)).filter(Boolean),bad={street:[],building:[],line:[],own:[],zebra:[]},cs=12,G=new Map(),key=(x,z)=>Math.floor(x/cs)+','+Math.floor(z/cs),say=p=>[+p.x.toFixed(1),+p.z.toFixed(1),M.roads[p.o.r].n];for(const p of S){const k=key(p.x,p.z);G.has(k)?G.get(k).push(p):G.set(k,[p]);for(const z of N.zebra){const f=Math.abs((p.x-z.x)*z.tx+(p.z-z.z)*z.tz),t=Math.abs((p.x-z.x)*z.tz-(p.z-z.z)*z.tx);if(t<z.hw&&f<2.2){bad.zebra.push(say(p));break;}}}
 const near=(x,z,r,f)=>{for(let i=Math.floor((x-r)/cs);i<=Math.floor((x+r)/cs);i++)for(let j=Math.floor((z-r)/cs);j<=Math.floor((z+r)/cs);j++)for(const p of G.get(i+','+j)||[])f(p);};
 N.roads.forEach(r=>{if(!r.ok)return;const seen=new Set();for(let i=0;i+3<r.p.length;i+=2){const x=r.p[i],z=r.p[i+1],dx=r.p[i+2]-x,dz=r.p[i+3]-z,l=Math.hypot(dx,dz);if(l<.05)continue;for(let q=0;q<=l;q+=10)near(x+dx*q/l,z+dz*q/l,r.hw+8,p=>{const f=Math.max(0,Math.min(l,((p.x-x)*dx+(p.z-z)*dz)/l)),d=Math.hypot(p.x-x-dx*f/l,p.z-z-dz*f/l);if(d<r.hw&&!(p.o.road&&p.o.r===r.i)&&!seen.has(p)){seen.add(p);bad[p.o.r===r.i?'own':'street'].push([...say(p),r.n,+(r.hw-d).toFixed(1)]);}});}});
 for(const b of M.blds){const q=b.p;let x0=1e9,x1=-1e9,z0=1e9,z1=-1e9;for(let i=0;i<q.length;i+=2){x0=Math.min(x0,q[i]);x1=Math.max(x1,q[i]);z0=Math.min(z0,q[i+1]);z1=Math.max(z1,q[i+1]);}near((x0+x1)/2,(z0+z1)/2,Math.max(x1-x0,z1-z0)/2,p=>{let c=false;for(let i=0,j=q.length/2-1;i<q.length/2;j=i++){const xi=q[i*2],zi=q[i*2+1],xj=q[j*2],zj=q[j*2+1];if((zi>p.z)!==(zj>p.z)&&p.x<(xj-xi)*(p.z-zi)/(zj-zi)+xi)c=!c;}if(c)bad.building.push(say(p));});}
 const hit=new Set();for(const e of N.live)for(const f of N.next[e.id])for(const k of [0,1]){const L=R.line([e,f],k,true);for(let i=1;i<L.n-1;i+=2)near(L.x[i],L.z[i],2,p=>{const d=Math.hypot(p.x-L.x[i],p.z-L.z[i]);if(d<1.5)hit.add(p);});}bad.line=[...hit].map(say);
 const p=S.find(p=>p.o.road&&Math.hypot(p.x,p.z)<9e3),st=P.state,L0=st.list;st.list=[p];const n=P.hit(p.x-1,p.z,1,0,8,0);st.list=L0;const fell=p.fell&&n===1;P.reset();const back=!P.put(p.o).fell,o={scooters:S.length,road:S.filter(p=>p.o.road).length,fell,back};for(const k in bad){o['n_'+k]=bad[k].length;o[k]=bad[k].slice(0,5);}return o;}"""
RAM = """async()=>{const T=TGP,c=T.car,R=TGPRoam,L=[];for(const k of R.net.sm.runs.keys())for(const b of R.bays(k))if(b.o&&!b.out&&R.driven(b.o.x,b.o.z,8))L.push(b.o);const o=L.filter(o=>Math.hypot(o.x-c.x,o.z-c.z)<900).find(o=>!L.some(q=>{const f=(o.x-q.x)*o.tx+(o.z-q.z)*o.tz;return q!==o&&f>0&&f<18&&Math.abs((o.x-q.x)*o.tz-(o.z-q.z)*o.tx)<2}));if(!o)return null;c.x=o.x-o.tx*30;c.z=o.z-o.tz*30;await new Promise(r=>setTimeout(r,600));T.czAuto(false,true);window.TGPIncident={phase:'',hit(){},step(){},reset(){},caught(){}};/* thrown aside it may touch a rider or a walker: an accident, after which the cruise driver rightly stays off; not what is asked here */const put=(d,v)=>{c.x=o.x-o.tx*d;c.z=o.z-o.tz*d;c.psi=Math.atan2(-o.tz,o.tx);c.vx=v;c.vy=0;c.r=0;};put(9,12);let m=9,got=null;for(let i=0;i<90;i++){await new Promise(r=>requestAnimationFrame(r));if(c.hitBy==='car'&&i>3)got='car';m=Math.min(m,Math.hypot(c.x-o.x,c.z-o.z));}
 const hit=got||c.hitBy,v=c.vx;/* the car, even if a wall was next */put(6.2,0);T.czAuto(true,true);R.reset();const x=c.x,z=c.z,t0=performance.now();while(performance.now()-t0<45000&&Math.hypot(c.x-x,c.z-z)<25)await new Promise(r=>setTimeout(r,200));return {at:[+o.x.toFixed(1),+o.z.toFixed(1)],hit,closest:+m.toFixed(2),after:+v.toFixed(1),away_s:+((performance.now()-t0)/1000).toFixed(1),moved:+Math.hypot(c.x-x,c.z-z).toFixed(1),road:R.onRoad(c.x,c.z,.3)};}"""
frm = sys.argv[1] if len(sys.argv) > 1 else '0'; D = sys.argv[2] if len(sys.argv) > 2 else None
src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'parked-{os.getpid()}'); instrument.instrument(src, dst, root); ok = False
try:
    with H.serve(dst) as url, H.chrome(headless=True) as br:
        g = H.Game(br, url, ['CZ', 'W', 'czAuto'], viewport=(1280, 720), dpr=1); g.open('high'); pg = g.pg
        pg.click('.step[data-pane="map"]'); pg.click('#cityMode button[data-w="walk"]'); pg.click(f'#czFrom button[data-v="{frm}"]'); g.start(until=('race',), timeout=120000); g.settle()
        t0 = time.time(); r = pg.evaluate(CHECK); r['secs'] = round(time.time() - t0, 1); print(json.dumps({'start': frm, **r}, ensure_ascii=False), flush=True); ok = r['cars'] > 100 and not any(r[k] for k in r if k.startswith('n_'))
        s = pg.evaluate(SCOOT); print('scooters', json.dumps(s, ensure_ascii=False), flush=True); ok = ok and bool(s) and s['fell'] and s['back'] and s['scooters'] > 5000 and not any(s[k] for k in s if k.startswith('n_'))
        for i in range(4 if D else 0):
            os.makedirs(D, exist_ok=True); pg.screenshot(path=f'{D}/p{frm}_{i}.jpg', type='jpeg', quality=88)
            if i == 0: pg.keyboard.press('KeyC')
            time.sleep(4)
        print('pool', pg.evaluate("()=>[TGPRoam.parked.n,TGPRoam.parked.near.length,TGP.renderer.info.render.triangles,TGP.renderer.info.render.calls]"), flush=True)
        lost = pg.evaluate("()=>{const R=TGPRoam;let n=0,bad=0;for(const k of R.net.sm.runs.keys())for(const b of R.bays(k))for(const h of [1,-1]){const p=R.spot(b.x,b.z,b.tx*h,b.tz*h);n++;if(![p.x,p.z,p.psi].every(isFinite))bad++;}return [n,bad];}"); print('back on the road from every space', lost, flush=True); ok = ok and lost[1] == 0
        m = pg.evaluate(RAM); print('ram', m, flush=True); ok = ok and bool(m) and m['hit'] == 'car' and m['closest'] > 2.2 and 25 <= m['moved'] < 120 and m['road'] and not g.errors
        print(json.dumps({'start': frm, 'ok': ok, 'errors': g.errors[:4]}, ensure_ascii=False), flush=True)
        import threading; threading.Timer(8, lambda: (instrument.remove_copy(dst, root, src), os._exit(not ok))).start() # Chrome sometimes never closes
finally: instrument.remove_copy(dst, root, src)
os._exit(not ok)

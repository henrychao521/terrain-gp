#!/usr/bin/env python3
"""People and side-street cars (life.js) stay off the circuit and out of the buildings; people walk forwards.

  python3 tools/test/life_check.py [preset ...]      exit 1 on a failure
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument
JS = """async()=>{ const W=TGP.W; for(let i=0;i<60&&!(TGPLife.state&&TGPLife.state.people.length);i++) await new Promise(r=>setTimeout(r,250));
 const A=TGPLife.state, cam={position:new THREE.Vector3()}, R={people:A.people.length,walkers:0,cars:A.cars.length,lanes:A.lanes.length,onTrack:[],carOnTrack:[],inBuilding:0,backwards:0,overlap:0};
 const c=A.c, edge=(x,z)=>{let b=1e9;for(let k=0;k<W.n;k++){const dx=x-W.x[k],dz=z-W.z[k],a=dx*(-W.lz[k])+dz*W.lx[k];if(Math.abs(a)>W.ds)continue;const l=dx*W.lx[k]+dz*W.lz[k];b=Math.min(b,l>0?l-W.hwL[k]:-l-W.hwR[k]);}return b;};
 for(let step=0;step<3;step++){ const before=A.people.map(p=>[p.x,p.z]); TGPLife.update(step?0.5:0.0001,cam);
  A.people.forEach((p,i)=>{ if(p.L&&!step)R.walkers++; const e=edge(p.x,p.z); if(e<1)R.onTrack.push([+p.x.toFixed(1),+p.z.toFixed(1),+e.toFixed(2)]); if(!c.free(p.x,p.z,0))R.inBuilding++;
   if(step===2&&p.L&&p.s>2&&p.s<p.L-2){const dx=p.x-before[i][0],dz=p.z-before[i][1],m=Math.hypot(dx,dz); if(m>.2&&(dx*Math.sin(p.yaw)+dz*Math.cos(p.yaw))/m<0.3)R.backwards++;} }); }
 for(const l of A.lanes) for(const o of l.cars) for(const s of [o.stop+2.3,o.s0]){ let i=0; while(i+2<l.cum.length&&l.cum[i+1]<s)i++; const t=(s-l.cum[i])/(l.cum[i+1]-l.cum[i]||1), x=l.p[i][0]+(l.p[i+1][0]-l.p[i][0])*t, z=l.p[i][1]+(l.p[i+1][1]-l.p[i][1])*t, e=edge(x,z); if(e<0.5)R.carOnTrack.push([+x.toFixed(1),+z.toFixed(1),+e.toFixed(2)]); }
 const C=A.lanes.filter(l=>l.cars.length).map(l=>l.end); for(let i=0;i<C.length;i++)for(let j=0;j<i;j++)if(Math.hypot(C[i][0]-C[j][0],C[i][1]-C[j][1])<1.8)R.overlap++;
 R.nTrack=R.onTrack.length;R.nCar=R.carOnTrack.length;R.onTrack=R.onTrack.slice(0,4);R.carOnTrack=R.carOnTrack.slice(0,4);return R;}"""
src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'life-{os.getpid()}')
instrument.instrument(src, dst, root); bad = 0
try:
    with H.serve(dst) as url, H.chrome(headless=True) as br:
        for p in [int(a) for a in sys.argv[1:]] or [0]:
            g = H.Game(br, url, [], viewport=(640, 360), dpr=1); g.open('mid'); g.taipei(p); g.start(); r = g.pg.evaluate(JS)
            ok = not (r['nTrack'] or r['nCar'] or r['inBuilding'] or r['backwards'] or r['overlap'] or g.errors) and r['walkers'] > 0; bad += not ok
            print(json.dumps({'preset': p, 'ok': ok, **r, 'errors': g.errors[:3]}, ensure_ascii=False), flush=True); g.pg.close()
finally: instrument.remove_copy(dst, root, src)
print('exit', int(bad > 0), flush=True); os._exit(bad > 0)

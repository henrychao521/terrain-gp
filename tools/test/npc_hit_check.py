#!/usr/bin/env python3
"""Cars that are hit answer the blow. Leisure mode: the player's car is driven into parked cars and into moving traffic, off centre from behind
at 30 and 60 km/h and glancing along the side; the car that is hit must move, turn when hit off centre, stay out of buildings and other cars,
and traffic must drive on some seconds later. The player must lose speed without bouncing back as from a wall. Then one hit on a rival in a race.

  python3 tools/test/npc_hit_check.py [start 0-2] [shots_dir|-] [roam|race|all]      exit 1 on a failure
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument
LIB = """()=>{const T=TGP,c=T.car,R=TGPRoam,raf=()=>new Promise(r=>requestAnimationFrame(r)),X={};window.NH=X;
 X.circ=(o)=>{const cp=Math.cos(c.psi),sn=Math.sin(c.psi);let m=9;for(const a of [1.3,0,-1.3])for(const b of [1.35,0,-1.35])m=Math.min(m,Math.hypot(c.x+cp*a-o.x-o.tx*b,c.z-sn*a-o.z-o.tz*b));return m;};
 X.inB=o=>[[0,0],[2.1,.8],[2.1,-.8],[-2.1,.8],[-2.1,-.8]].some(([f,t])=>{const a=o.x+o.tx*f-o.tz*t,q=o.z+o.tz*f+o.tx*t;for(const b of T.W.M.blds){const p=b.p;if(Math.abs(p[0]-a)>150||Math.abs(p[1]-q)>150)continue;let c=false;for(let i=0,j=p.length/2-1;i<p.length/2;j=i++){const xi=p[i*2],zi=p[i*2+1],xj=p[j*2],zj=p[j*2+1];if((zi>q)!==(zj>q)&&a<(xj-xi)*(q-zi)/(zj-zi)+xi)c=!c;}if(c)return true;}return false;});
 X.fin=o=>[o.x,o.z,o.tx,o.tz,o.v,o.wp||0,o.wr||0,o.kx||0,o.kz||0,o.kw||0,c.x,c.z,c.vx,c.vy,c.r,c.psi].every(Number.isFinite);
 X.parked=()=>{const L=[];for(const k of R.net.sm.runs.keys())for(const b of R.bays(k))if(b.o&&!b.out&&!b.o.home&&!b.o.used)L.push(b.o);const S=[];if(window.TGPPark&&TGPPark.state)for(const q of R.net.M.park.scooters){const p=TGPPark.put(q);if(p)S.push(p);}/* scooters on the way there take speed off too */const o=L.filter(o=>Math.hypot(o.x-c.x,o.z-c.z)<900&&R.driven(o.x,o.z,8)).find(o=>!S.some(p=>{const f=(p.x-o.x)*o.tx+(p.z-o.z)*o.tz;return f>-30&&f<20&&Math.abs((p.x-o.x)*o.tz-(p.z-o.z)*o.tx)<3.5})&&!L.some(q=>{const f=(q.x-o.x)*o.tx+(q.z-o.z)*o.tz;return q!==o&&Math.abs(f)<22&&Math.abs((o.x-q.x)*o.tz-(o.z-q.z)*o.tx)<4})&&[6,12,18].every(d=>!X.inB({x:o.x+o.tx*d,z:o.z+o.tz*d,tx:o.tx,tz:o.tz})));if(o)o.used=1;return o;};
 X.clear=o=>{for(const L of [R.traffic.cars,R.traffic.rid||[]])for(const q of L)if(q!==o&&q.on&&Math.hypot(q.x-o.x,q.z-o.z)<60){q.on=false;q.wait=30;}};/* scooters too: one rides between the two cars about every third time, takes the blow, and the accident panel then stops the game */
 // the player d metres behind o, t metres to its side, turned by yaw, closing at dv m/s
 X.put=(o,d,t,dv,yaw)=>{c.x=o.x-o.tx*d-o.tz*t;c.z=o.z-o.tz*d+o.tx*t;c.psi=Math.atan2(-o.tz,o.tx)+(yaw||0);c.vx=(o.v||0)+dv;c.vy=0;c.r=0;c.hitBy=null;c.hitO=null;};
 X.near=async o=>{X.clear(o);X.put(o,26,0,0);for(let i=0;i<50;i++){c.vx=o.v||0;await raf();if(o.idx>=0)X.put(o,26,0,0);}return R.parked.near.includes(o)||o.idx>=0;};
 // run until the first blow (or 3 s); then on for secs; what happened
 X.go=async(o,d,t,dv,yaw)=>{const o0={x:o.x,z:o.z,a:Math.atan2(o.tx,o.tz),v:o.v||0,tx:o.tx,tz:o.tz};X.clear(o);X.put(o,d,t,dv,yaw);const v0=c.vx,t0=performance.now(),B=R.body;let hitT=0,fin=true,pm=null;
  while(performance.now()-t0<3000&&!hitT){await raf();fin=fin&&X.fin(o);if(c.hitO===o){hitT=performance.now();const pvx=c.vx*Math.cos(c.psi)-c.vy*Math.sin(c.psi),pvz=-c.vx*Math.sin(c.psi)-c.vy*Math.cos(c.psi);pm={mp:B.m,mo:o.m,p_before:+(B.m*v0+o.m*o0.v).toFixed(0),p_after:+(B.m*(pvx*o0.tx+pvz*o0.tz)+o.m*((o.kx||0)*o0.tx+(o.kz||0)*o0.tz)).toFixed(0)};}}
  return {hitT,v0,o0,pm,fin};};
 X.after=async(o,g,secs,park)=>{const t0=performance.now();let oMax=0,kwMax=0,rock=0,fin=g.fin,vAft=null,yawMax=0,trail=[];while(performance.now()-t0<secs*1000){await raf();const el=performance.now()-t0;fin=fin&&X.fin(o);oMax=Math.max(oMax,Math.hypot(o.kx||0,o.kz||0));kwMax=Math.max(kwMax,Math.abs(o.kw||0));rock=Math.max(rock,Math.abs(o.wp||0)+Math.abs(o.wr||0));let d=Math.atan2(o.tx,o.tz)-g.o0.a;d-=Math.round(d/6.2832)*6.2832;yawMax=Math.max(yawMax,Math.abs(d));if(vAft===null&&el>120)vAft=c.vx;if(trail.length<12&&el>trail.length*150)trail.push(c.hitBy);if(park&&el>1200){c.vx*=.8;c.vy=0;}}
  let da=Math.atan2(o.tx,o.tz)-g.o0.a;da-=Math.round(da/6.2832)*6.2832;const others=[...R.traffic.cars,...R.parked.near].filter(q=>q!==o&&q.on);let gap=9;for(const q of others)for(const a of [1.35,0,-1.35])for(const b of [1.35,0,-1.35])gap=Math.min(gap,Math.hypot(o.x+o.tx*a-q.x-q.tx*b,o.z+o.tz*a-q.z-q.tz*b));
  return {hit:!!g.hitT,by:trail[0],trail:trail.join(','),type:o.type,m:o.m,v0_kmh:+(g.v0*3.6).toFixed(0),o_v0:+g.o0.v.toFixed(1),moved:+Math.hypot(o.x-g.o0.x,o.z-g.o0.z).toFixed(2),oMax:+oMax.toFixed(2),kwMax:+kwMax.toFixed(2),yaw_deg:+(da*57.3).toFixed(1),yawMax_deg:+(yawMax*57.3).toFixed(1),scooters:window.TGPPark&&TGPPark.state?[...TGPPark.state.at.values()].filter(p=>p&&p.fell).length:0,at:[+o.x.toFixed(0),+o.z.toFixed(0)],rock:+rock.toFixed(3),player_v_after:+(vAft||0).toFixed(2),mom:g.pm,circ:+X.circ(o).toFixed(2),gap_other:+gap.toFixed(2),inBld:X.inB(o),onMap:Math.abs(o.x)<T.W.M.sx/2&&o.z>-T.W.M.z0&&o.z<T.W.M.z1,fin,kin:o.kin,kinN:R.kin.length,home:o.home?+Math.hypot(o.x-o.home[0],o.z-o.home[1]).toFixed(2):null};};
 X.run=(o,d,t,dv,yaw,secs)=>{X.hit=0;X.res=X.go(o,d,t,dv,yaw).then(g=>{X.hit=1;return X.after(o,g,secs,true);});};
 X.resume=async(o,secs)=>{const t0=performance.now();c.vx=0;c.vy=0;c.x=o.x-o.tx*14;c.z=o.z-o.tz*14;let ok=false;while(performance.now()-t0<secs*1000){await raf();c.vx=0;c.vy=0;if(!o.on)return {gone:true,s:+((performance.now()-t0)/1000).toFixed(1)};if(!o.kin&&o.v>1.5){ok=true;break;}}return {resumed:ok,s:+((performance.now()-t0)/1000).toFixed(1),kin:o.kin,v:+(o.v||0).toFixed(1),tries:o.tries,onRoad:R.onRoad(o.x,o.z,0)};};
 X.moving=async()=>{const t0=performance.now();while(performance.now()-t0<40000){const o=R.traffic.cars.filter(o=>o.on&&!o.kin&&!o.used&&o.v>5&&Math.hypot(o.x-c.x,o.z-c.z)<260).find(o=>{for(let d=-30;d<=45;d+=5)if(!R.onRoad(o.x+o.tx*d,o.z+o.tz*d,0))return false;/* nor parked scooters beside its way: the glancing blow sends the player among them, and the first thing touched is no longer the car */if(window.TGPPark&&TGPPark.state)for(const q of R.net.M.park.scooters){if(Math.abs(q.x-o.x)>40||Math.abs(q.z-o.z)>40)continue;const p=TGPPark.put(q);if(!p)continue;const f=(p.x-o.x)*o.tx+(p.z-o.z)*o.tz;if(f>-12&&f<34&&Math.abs((p.x-o.x)*o.tz-(p.z-o.z)*o.tx)<4.2)return false;}return true;});if(o){o.used=1;return o;}await raf();}return null;};
 return true;}"""
RACE = """async()=>{const T=TGP,c=T.car,W=T.W,live=T.RACE.cars.filter(o=>o.x!==undefined&&T.state.t>=o.delay&&o.v>8);if(!live.length)return {err:'no computer car moving'};const o=live[0],cp=Math.cos(o.psi),sp=Math.sin(o.psi),x=o.x-cp*9+sp*.5,z=o.z+sp*9+cp*.5;let b=0,d=1e18;for(let k=0;k<W.n;k++){const e=(W.x[k]-x)**2+(W.z[k]-z)**2;if(e<d){d=e;b=k;}}
 T.placeCar(b,0);Object.assign(c,{x,z,psi:o.psi,vx:o.v+15,vy:0,r:0});T.PHYS.stat.hits=0;const v0=o.v;let pv0=c.vx,jump=0,kl=0,ky=0,pAfter=null,fin=true,last=o.v,hitF=-1,gap0=9,gapMin=9;
 for(let i=0;i<150&&(hitF<0||i<hitF+30);i++){if(hitF<0){c.vx=o.v+15;c.vy=0;pv0=c.vx;}await new Promise(r=>requestAnimationFrame(r));const g=Math.hypot(c.x-o.x,c.z-o.z);gapMin=Math.min(gapMin,g);if(hitF<0&&T.PHYS.stat.hits>0)hitF=i;jump=Math.max(jump,o.v-last);last=o.v;kl=Math.max(kl,Math.abs(o.kLat||0));ky=Math.max(ky,Math.abs(o.kYaw||0));if(hitF>=0&&i===hitF+3)pAfter=c.vx;fin=fin&&[o.x,o.z,o.v,o.lat,c.x,c.z,c.vx,c.vy,c.r].every(Number.isFinite);}
 return {phys:T.PHYS.on,hits:T.PHYS.stat.hits,hitFrame:hitF,gapMin:+gapMin.toFixed(2),oppV0:+v0.toFixed(1),oppJump:+jump.toFixed(2),oppShove:+kl.toFixed(2),oppYaw:+ky.toFixed(3),pv0:+pv0.toFixed(1),pv_after:pAfter===null?null:+pAfter.toFixed(1),fin};}"""
arg = sys.argv[1:] + [None] * 3; frm = arg[0] or '0'; D = None if arg[1] in (None, '-') else arg[1]; part = arg[2] or 'all'
src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'npchit-{os.getpid()}'); instrument.instrument(src, dst, root); bad = []
def need(ok, what):
    if not ok: bad.append(what)
def judge(tag, r, moved, yaw):
    print(tag, json.dumps(r, ensure_ascii=False), flush=True); v0 = r['v0_kmh'] / 3.6
    need(r['hit'] and r['by'] == 'car', f'{tag}: hit'); need(r['moved'] > moved and r['oMax'] - r['o_v0'] > moved, f'{tag}: the car that was hit moves and gains speed'); need(r['fin'], f'{tag}: no NaN'); need(not r['inBld'] and r['onMap'], f'{tag}: not in a building')
    need(r['circ'] > 1.7 and r['gap_other'] > 1.7, f'{tag}: no cars in each other'); need(r['rock'] > 0.005, f'{tag}: body rocks')
    if yaw: need(r['yawMax_deg'] > yaw and r['kwMax'] > 0.1, f'{tag}: turns when hit off centre')
    if moved > 0.2: need(r['player_v_after'] < v0 - 0.15 * (v0 - r['o_v0']), f'{tag}: player slows'); need(r['player_v_after'] > r['o_v0'] - 0.25 * (v0 - r['o_v0']), f'{tag}: player does not bounce back as from a wall')
    if r.get('mom') and moved > 0.2: need(0.6 < r['mom']['p_after'] / max(1, r['mom']['p_before']) < 1.1, f'{tag}: momentum kept')
try:
    with H.serve(dst) as url, H.chrome(headless=True) as br:
        if part in ('all', 'roam'):
            g = H.Game(br, url, ['CZ', 'W', 'czAuto'], viewport=(1280, 720), dpr=1); g.open('high'); pg = g.pg; shot = lambda n: D and (os.makedirs(D, exist_ok=True), pg.screenshot(path=f'{D}/npc{frm}_{n}.jpg', type='jpeg', quality=88))
            pg.click('.step[data-pane="map"]'); pg.click('#cityMode button[data-w="walk"]'); pg.click(f'#czFrom button[data-v="{frm}"]'); g.start(until=('race',), timeout=120000); time.sleep(4); pg.evaluate(LIB); pg.keyboard.press('KeyC')
            pg.evaluate("()=>TGP.czAuto(false,true)")
            for tag, kmh, off, yaw, moved, dyaw in [('parked 30 offset', 30, 0.7, 0, 0.3, 1.5), ('parked 60 offset', 60, 0.7, 0, 1.0, 3), ('parked 30 glance', 30, None, 0.12, 0.03, 0)]:
                ok = pg.evaluate("async()=>{const o=NH.parked();if(!o)return false;NH.o=o;return await NH.near(o);}"); need(ok, f'{tag}: a parked car to hit')
                if not ok: continue
                if off is None: pg.evaluate("()=>{const o=NH.o;NH.side=TGPRoam.onRoad(o.x-o.tz*2.6,o.z+o.tx*2.6,0)?1:-1;}")
                if kmh == 60: pg.evaluate("()=>NH.put(NH.o,9,.7,0)"); time.sleep(.05); shot('1_before')
                pg.evaluate("([v,off,yaw])=>{NH.run(NH.o,off===null?7:9,off===null?NH.side*1.95:off,v,off===null?NH.side*yaw:0,2.6)}", [kmh / 3.6, off, yaw])
                if kmh == 60: pg.wait_for_function('NH.hit', timeout=5000); shot('2_impact'); time.sleep(1); shot('3_one_second_later')
                r = pg.evaluate("()=>NH.res"); judge(tag, r, moved, dyaw); need((r['home'] or 0) > moved, f'{tag}: stays where it was pushed')
            ok = pg.evaluate("async()=>{const o=NH.parked();if(!o)return false;NH.o=o;const k=await NH.near(o);NH.side=TGPRoam.onRoad(o.x-o.tz*2.6,o.z+o.tx*2.6,0)?1:-1;return k;}"); need(ok, 'parked 60 side on: a parked car to hit') # from the lane, square into its side: it must stop at the kerb, not on the pavement
            if ok:
                pg.evaluate("()=>{NH.run(NH.o,0,NH.side*8,60/3.6,NH.side*Math.PI/2,2.6)}"); r = pg.evaluate("()=>NH.res"); e = pg.evaluate("()=>{const o=NH.o,R=TGPRoam;let m=-9;for(const q of [0,-.5,-1,-1.5,-2,-3,-4,-6])if(!R.onRoad(o.x,o.z,q))m=q;return {beyond_edge_over:-m===9?0:-m,kin:o.kin}}"); print('parked 60 side on', json.dumps(r, ensure_ascii=False), e, flush=True); shot('4_side_on')
                need(r['hit'] and r['by'] == 'car' and r['moved'] > 0.5 and r['fin'] and not r['inBld'], 'parked 60 side on: hit, moves, no NaN, not in a building'); need(r['moved'] < 3.6 and e['beyond_edge_over'] <= 1.5, 'parked 60 side on: stops at the kerb')
            home = pg.evaluate("()=>{const M=TGPRoam.parked.moved,n=M.length,L=M.slice();TGPRoam.reset();TGPIncident.reset()/* somebody on foot beside a parked car may have been hit: that accident brakes the player's car, and the blows on the traffic below would never land */;return [n,TGPRoam.parked.moved.length,TGPRoam.kin.filter(o=>o.pk).length,L.filter(o=>o.home||o.kin).length]}"); print('reset', home, flush=True); need(home[0] >= 2 and home[1] == 0 and home[2] == 0 and home[3] == 0, 'parked cars back in their bays on reset')
            res = []
            for tag, kmh, off, moved, dyaw in [('traffic +30 offset', 30, 0.7, 0.3, 0.5), ('traffic +60 offset', 60, 0.7, 1.0, 1.5), ('traffic +30 glance', 30, None, 0.03, 0)]:
                ok = pg.evaluate("async()=>{const o=await NH.moving();if(!o)return false;NH.o=o;return true;}"); need(ok, f'{tag}: a moving car to hit')
                if not ok: continue
                pg.evaluate("([v,off])=>{NH.run(NH.o,off===null?4:8,off===null?1.95:off,off===null?5:v,off===null?0.14:0,2.2)}", [kmh / 3.6, off]); r = pg.evaluate("()=>NH.res"); judge(tag, r, moved, dyaw)
                need(r['kin'] in (1, 2), f'{tag}: the car stops after the blow'); s = pg.evaluate("()=>NH.resume(NH.o,16)"); print(tag, 'resume', s, flush=True); res.append(bool(s.get('resumed'))); need(s.get('resumed') or (s.get('kin') == 2 and s.get('v') == 0 and abs(r['yaw_deg']) > 75), f'{tag}: drives on, or stands where it stopped when it was turned round')
            need(sum(res) >= 2, 'at least two of the cars that were hit drive on')
            idle = pg.evaluate("()=>TGPRoam.kin.length"); print('bodies left', idle, 'errors', g.errors[:4], flush=True); need(not g.errors, 'no page errors (roam)'); pg.close()
        if part in ('all', 'race'): # a race (Rapier): the rival that is hit from behind gains speed or is shoved aside, and the player loses speed
            g = H.Game(br, url, ['PHYS', 'car', 'RACE', 'placeCar', 'state'], viewport=(1280, 720)).open('high'); g.taipei(int(frm)); g.race_mode('ai'); g.controls(aiCount=3, previewOn=False); g.start(until=('race',)); pg = g.pg
            try: pg.wait_for_function('TGP.PHYS.on', timeout=60000)
            except Exception: pass
            time.sleep(6); r = pg.evaluate(RACE); print('race rear', json.dumps(r, ensure_ascii=False), flush=True)
            need(not r.get('err'), 'race: a rival to hit'); need(r.get('phys'), 'race: Rapier on')
            if not r.get('err'): need(r['hits'] > 0, 'race: contact'); need(r['oppJump'] > 1 or r['oppShove'] > 0.3, 'race: the rival reacts (speed jumps in one frame, or it is shoved aside)'); need(r['pv_after'] is not None and r['pv_after'] < r['pv0'] - 1, 'race: player slows'); need(r['fin'], 'race: no NaN'); need(not g.errors, 'no page errors (race)')
            pg.evaluate("()=>{TGP.PHYS.on=false}"); time.sleep(3); r = pg.evaluate(RACE); print('race rear, no Rapier', json.dumps(r, ensure_ascii=False), flush=True) # as when its CDN does not answer: colCars
            need(not r.get('err') and not r.get('phys'), 'race without Rapier: a rival to hit')
            if not r.get('err'): need(r['hits'] > 0, 'race without Rapier: contact'); need(r['oppJump'] > 1 or r['oppShove'] > 0.3, 'race without Rapier: the rival reacts'); need(r['pv_after'] is not None and r['pv_after'] < r['pv0'] - 1, 'race without Rapier: player slows'); need(r['gapMin'] > 1.5, 'race without Rapier: not through the rival'); need(r['fin'], 'race without Rapier: no NaN'); need(not g.errors, 'no page errors (race, no Rapier)')
        print(json.dumps({'start': frm, 'ok': not bad, 'bad': bad}, ensure_ascii=False), flush=True)
        import threading; threading.Timer(8, lambda: (instrument.remove_copy(dst, root, src), os._exit(bool(bad)))).start() # Chrome sometimes never closes
finally: instrument.remove_copy(dst, root, src)
os._exit(bool(bad))

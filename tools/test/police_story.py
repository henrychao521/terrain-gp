#!/usr/bin/env python3
"""The whole course of an accident in the leisure mode with everything real: roam.js (the blow), incident.js (telephone, panel), police.js, cops.js, life.js. Stepped by hand, 60 frames to the second.
usage: police_story.py [case,case|all] [starting place 0..6] [shots dir|-] [phone]
stay:     a scooter is hit at 40 km/h, the player stays: braked, a call, one car comes, officer beside the car, the panel once, closed: all back on patrol
person:   the same with somebody on foot
left:     the player drives on 35 km/h for 20 s and then stands       cruise: drives on with the cruise, 40 km/h       creep: 20 s at 35 km/h, then 4 km/h
second:   a second crash before the police come belongs to the same case; still one panel
back:     the button for the time before the crash, from the panel: nobody lies there, the police cars are where they were, nothing opens by itself afterwards
district: the pause while the police are on their way, another place to start from     mode: the same, a circuit instead, then the leisure mode again
places:   where a player who stays once waited for ever, each with several times before the blow: the police car jammed behind the accident (A), passing its stopping place (B); and where
          no police car gets to (C): the line says so, driving to the police is no leaving, driving away from both is; nobody comes to a player who has left and stands far from any street: the line names R
exit 1 on a failure"""
import json, os, sys, time, traceback
import harness as H, instrument
CASES = ['stay', 'person', 'left', 'cruise', 'creep', 'second', 'back', 'district', 'mode', 'places']
JAM = [(5267, 3691, 'person'), (2757, 3756, 'scooter')]; LOOP = [(3001, 3858, 'person')]; FAR = [(4105, 1107), (3031, 964), (3550, 1185), (1930, 918), (4132, 1067)]; SHUT = [(8973, 3293), (9068, 3030), (79, 1602)]  # data coordinates, m east / north of TWD97 E 299000 / N 2766400
LIB = r"""()=>{const T=TGP,c=T.car,R=TGPRoam,P=TGPPolice,X=window.ST={LOG:[],EV:[],t:0,n:0,ls:'',ly:'',nan:0,deep:9,deepAt:null};T.setup.autogas=false;document.body.classList.remove('autogas');
 const c0=TGPIncident.caught;TGPIncident.caught=e=>{X.EV.push([+X.t.toFixed(1),e]);return c0(e);};
 X.gap=o=>{const M={x:c.x,z:c.z,tx:Math.cos(c.psi),tz:-Math.sin(c.psi)};let g=9;for(const [A,B,h,w,H,W] of [[o,M,o.h,o.w,2.3,.9],[M,o,2.3,.9,o.h,o.w]])for(const e of[1,.5,0,-.5,-1])for(const i of[1,0,-1]){const x=A.x+A.tx*h*e-A.tz*w*i-B.x,z=A.z+A.tz*h*e+A.tx*w*i-B.z;g=Math.min(g,Math.max(Math.abs(x*B.tx+z*B.tz)-H,Math.abs(x*B.tz-z*B.tx)-W));}return g;};
 // drive: null the car stands or rolls by itself, 'auto' the cruise, or a function that sets it
 X.run=async(sec,until,drive)=>{for(let i=0;i<sec*60;i++){if(TGPIncident.phase==='panel')break;T.state.mode='race';if(drive==='auto')T.readInput(1/60);else{T.inp.steer=T.inp.thr=T.inp.brk=0;}TGPIncident.step(1/60);T.gearLogic(1/60,T.inp);for(let k=0;k<4;k++)T.physicsStep(1/240,T.inp);T.state.t+=1/60;X.t+=1/60;if(typeof drive==='function')drive();R.tick(1/60,c);TGPLife.update(1/60,T.camera);if(TGPIncident.phase!=='panel')T.state.mode='menu';
  const s=TGPIncident.phase+'|'+P.state;if(s!==X.ls){X.ls=s;X.LOG.push([+X.t.toFixed(1),s,Math.round(P.dist)]);}const e=document.querySelector('#incSay'),y=e&&!e.hidden?e.textContent:'';if(y!==X.ly){X.ly=y;if(y)X.LOG.push([+X.t.toFixed(1),y]);}
  for(const w of P.officers)if(!w.in&&![w.x,w.y,w.z,w.yaw,w.ph].every(Number.isFinite))X.nan++;for(const o of P.cars){if(![o.x,o.z,o.tx,o.tz,o.v].every(Number.isFinite))X.nan++;if(o.kin)continue;const g=Math.abs(o.x-c.x)+Math.abs(o.z-c.z)<12?X.gap(o):9;if(g<X.deep){X.deep=g;const hx=Math.cos(c.psi),hz=-Math.sin(c.psi);X.deepAt=[+X.t.toFixed(1),o.i,o.mode,+o.v.toFixed(1),+c.vx.toFixed(1),'ahead',+((o.x-c.x)*hx+(o.z-c.z)*hz).toFixed(1),'left',+((o.x-c.x)*hz-(o.z-c.z)*hx).toFixed(1),'turned',+(o.tx*hx+o.tz*hz).toFixed(2),'beside its line',+(o.of||0).toFixed(1),o.to||0,Math.round(c.x),Math.round(c.z)];}}
  if(X.n%12===0&&X.deep>-.12){let q=null,b=30;for(const o of P.cars){const d=Math.hypot(o.x-c.x,o.z-c.z);if(d<b){b=d;q=o;}}(X.tr=X.tr||[]).push(q?[+X.t.toFixed(1),q.i,q.mode,'v',+q.v.toFixed(1),+c.vx.toFixed(1),'at',+((q.x-c.x)*Math.cos(c.psi)-(q.z-c.z)*Math.sin(c.psi)).toFixed(1),+(-(q.x-c.x)*Math.sin(c.psi)-(q.z-c.z)*Math.cos(c.psi)).toFixed(1),+(q.tx*Math.cos(c.psi)-q.tz*Math.sin(c.psi)).toFixed(2),'g',+(q.g||0).toFixed(1),q.b?q.b.cop?'cop':q.b.type:'-','to',q.to||0,+(q.of||0).toFixed(1),'ek',+(q.ek||0).toFixed(2),'lead',!!q.lead,!!q.bar,T.CZ.auto,+T.inp.thr.toFixed(1),+T.inp.brk.toFixed(1),Math.round(q.x),Math.round(q.z)].join(' '):0);if(X.tr.length>30)X.tr.shift();}/* the way to the first contact */
  if(until&&until())break;if(++X.n%120===0)await new Promise(r=>setTimeout(r,0));}return [TGPIncident.phase,P.state];};
 X.all=()=>[...(TGPLife.state.extra||[]),...TGPLife.state.people].filter(p=>p.x!==undefined);
 // at: [x, z, seconds before the blow], a place of its own instead of one near the car
 X.hit=async(kind,kmh=40,at)=>{const TR=R.traffic,v=kmh/3.6;let q=null,tx,tz,x,z;const ph0=TGPIncident.phase,n0=TGPIncident.case&&!TGPIncident.case.done?TGPIncident.case.hits.length:0;
  if(kind==='scooter'){if(at){c.x=at[0]-60;c.z=at[1]-10;c.psi=0;await X.run(at[2],null,()=>{c.vx=c.vy=c.r=0;});}await X.run(at?300:60,()=>q=TR.rid.find(o=>o.on&&!o.kin&&o.v>(at?1:4)&&(at?Math.hypot(o.x-at[0],o.z-at[1])<12:Math.hypot(o.x-c.x,o.z-c.z)<220)&&!P.cars.some(p=>Math.hypot(p.x-o.x,p.z-o.z)<40)&&(at?[-12,-7]:[-25,-15,-8,8,16,25,35]).every(d=>R.onRoad(o.x+o.tx*d,o.z+o.tz*d,1))),()=>{if(ph0!=='scene')c.vx=c.vy=0;});if(!q)return 'no scooter';tx=q.tx;tz=q.tz;}
  else{const Z=R.net.zebra.filter(z=>z.hw>4&&!R.wall(z.x,z.z,3)&&Math.hypot(z.x-c.x,z.z-c.z)<600&&[-12,-6,6,15].every(d=>R.onRoad(z.x+z.tx*d,z.z+z.tz*d,1))),o=at?R.net.zebra.slice().sort((a,b)=>Math.hypot(a.x-at[0],a.z-at[1])-Math.hypot(b.x-at[0],b.z-at[1]))[0]:Z[7%Z.length];tx=o.tx;tz=o.tz;x=at?at[0]:o.x+o.tz*o.hw*.4;z=at?at[1]:o.z-o.tx*o.hw*.4;c.x=x-tx*14;c.z=z-tz*14;c.psi=Math.atan2(-tz,tx);await X.run(at?at[2]:3,null,()=>{c.vx=c.vy=c.r=0;});q=X.all().filter(p=>!p.act&&!p.down).sort((a,b)=>Math.hypot(a.x-x,a.z-z)-Math.hypot(b.x-x,b.z-z))[0];if(!q)return 'nobody on foot';Object.assign(q,{x,z,yaw:Math.atan2(tx,tz),act:'watch',t:1e9,at:null,go:0,fear:0,down:0,gone:false,gt:Infinity,g:R.floor(x,z)-TGPLife.state.c.H(x,z)});}
  for(const o of [...TR.cars,...TR.rid])if(o!==q&&o.on&&!o.cop&&Math.hypot(o.x-q.x,o.z-q.z)<25){o.on=false;o.wait=6;}let d=8;const hit=()=>TGPIncident.phase==='scene'&&TGPIncident.case.hits.length>(ph0==='scene'?n0:0);
  await X.run(4,hit,()=>{if(q.v!==undefined&&kind==='scooter')q.v=0;if(d>2.9){d-=v/60;c.x=q.x-tx*d+(kind==='scooter'?-tz*.2:0);c.z=q.z-tz*d+(kind==='scooter'?tx*.2:0);c.psi=Math.atan2(-tz,tx);}c.vx=v;c.vy=c.r=0;});return hit()?'':'no blow';};
 // a way through the streets at a set speed
 X.way=()=>{const e=R.net.live,hx=Math.cos(c.psi),hz=-Math.sin(c.psi),N=R.net;let b=null,bd=1e9;for(const q of e){const f=(c.x-N.X[q.a])*q.tx+(c.z-N.Z[q.a])*q.tz,u=Math.max(0,Math.min(q.l,f)),D=Math.hypot(c.x-N.X[q.a]-q.tx*u,c.z-N.Z[q.a]-q.tz*u)+(q.tx*hx+q.tz*hz<.5?50:0);if(D<bd){bd=D;b=[q,u];}}const Q=R.route(b[0],0,Math.random,null);Q.s=b[1]+6;let t=0;return (fast,secs,slow)=>()=>{t+=1/60;const v=(t<secs?fast:slow)/3.6;if(!v){c.vx=c.vy=c.r=0;return;}if(Q.P.L-Q.s<150)P.grow(Q);Q.s+=v/60;const p=P.at(Q.P,Q.s);c.x=p.x;c.z=p.z;c.psi=Math.atan2(-p.tz,p.tx);c.vx=v;c.vy=c.r=0;};};
 // straight at v m/s to where the line sends him (or away from there), near metres from it; then he stands
 X.go=async(v,near,away)=>{let x=c.x,z=c.z,n=0;const o=P.case.off,x0=x,z0=z;await X.run(400,()=>{const A=P.case&&P.case.sent,g=A&&A.stand?A:o;return away?TGPIncident.case.left||Math.hypot(x-x0,z-z0)>900:Math.hypot(g.x-x,g.z-z)<near;},()=>{const A=P.case.sent,g=A&&A.stand?A:o,l=Math.hypot(g.x-x,g.z-z)*(away?-1:1);x+=(g.x-x)/l*v/60;z+=(g.z-z)/l*v/60;c.x=x;c.z=z;c.psi=Math.atan2(-(g.z-z)/l,(g.x-x)/l);c.vx=v;c.vy=c.r=0;});return Math.round(Math.hypot(x-x0,z-z0));};
 X.still=()=>{c.vx=c.vy=c.r=0;};X.line=()=>(document.querySelector('#polLine:not([hidden])')||{}).textContent||'';
 X.fresh=()=>{T.state.mode='race';if(TGPIncident.phase==='panel')TGPIncident.close();T.setupGrid();T.state.mode='menu';X.EV.length=X.LOG.length=0;};
 X.sum=()=>({cars:P.cars.length,modes:P.cars.map(o=>o.mode+(o.stand?'*':'')).join(' '),out:P.officers.filter(w=>!w.in).length,down:R.down.length,line:(document.querySelector('#polLine:not([hidden])')||{}).textContent||''});}"""


def main():
    a = sys.argv[1:] + [None] * 4; names = CASES if a[0] in (None, 'all') else a[0].split(','); p = int(a[1] or 0); shots = a[2] if a[2] not in (None, '-') else None; phone = 'phone' in sys.argv
    if shots: os.makedirs(shots, exist_ok=True)
    src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'story-{os.getpid()}'); instrument.instrument(src, dst, root); bad = []
    try:
        with H.serve(dst) as url, H.chrome(headless=True) as br:
            b2 = type('Phone', (), {'new_page': lambda _, **k: br.new_page(**k, has_touch=True, is_mobile=True)})() if phone else br
            for name in names:
              try:
                  g = H.Game(b2, url, ['CZ', 'W', 'czAuto', 'car', 'camera', 'roamPlace'], viewport=(390, 844) if phone else (1100, 620), dpr=1); g.open('low'); pg = g.pg; T0 = time.time(); r = {}
                  if not phone: pg.evaluate("()=>{TGP.setup.quality='mid';TGP.applyQuality('mid')}")
                  def begin(q): pg.click('.step[data-pane="map"]'); pg.click('#cityMode button[data-w="walk"]'); pg.click(f'#czFrom button[data-v="{q}"]'); g.start(until=('race',), timeout=120000); time.sleep(7)
                  def ok(what, good, info=''): (print('ok  ' if good else 'FAIL', name, what, json.dumps(info, ensure_ascii=False) if info != '' else '', flush=True), good or bad.append(f'{name}: {what}'))
                  def shot(k): shots and (pg.evaluate("()=>{TGP.state.mode==='menu'&&TGPIncident.phase!=='panel'&&(TGP.state.mode='race')}"), time.sleep(.5), pg.screenshot(path=f'{shots}/{name}_{k}.jpg', type='jpeg', quality=85), pg.evaluate("()=>{TGPIncident.phase!=='panel'&&(TGP.state.mode='menu')}"))
                  begin(p); pg.evaluate(LIB); pg.evaluate("()=>{TGP.czAuto(false,true);TGP.state.mode='menu'}")
                  if name == 'places':
                      reps = next((int(q[1:]) for q in sys.argv if q[:1] == 'x' and q[1:].isdigit()), 2); info = "()=>{const k=TGPPolice.case,i=TGPIncident.case,A=k&&k.sent;return [Math.round(i.t),i.left,A&&[Math.round(Math.hypot(A.x-TGPIncident.info.x,A.z-TGPIncident.info.z)),A.v,A.stand],TGPPolice.state,ST.line()];}"
                      far = FAR
                      if pg.evaluate("()=>{const M=TGP.W.M;return !!M.z1&&M.z1!==M.z0;}"): far = [FAR[0], FAR[4]] + SHUT  # the map with 永和: three of the five lie there, and the police come to them now; streets that stay closed instead
                      for X, Y, kind in [q + ('person',) * (3 - len(q)) for q in JAM + LOOP + [q for q in FAR if q not in far] + far]:
                          (x, z), = g.world((X, Y))
                          for i in range(reps):
                              w = next((q for q in (pg.evaluate("a=>{ST.fresh();return ST.hit(a[0],40,a[1]);}", [kind, [x, z, 40 + 13 * i + 5 * j]]) for j in range(3)) if not q), 'no blow in 3 tries'); at = f'({X}, {Y}) {i}'
                              if w: ok(at + ' the blow', False, w); continue
                              if (X, Y) not in far: r = pg.evaluate("()=>ST.run(600,null,ST.still)"); ok(at + ' he stays: the police come', r[0] == 'panel', pg.evaluate(info)); continue
                              r = pg.evaluate("()=>ST.run(90,()=>TGPPolice.state==='coming',ST.still)"); pg.evaluate("()=>ST.run(2,null,ST.still)"); s = pg.evaluate("()=>ST.line()"); ok(at + ' the line says that they cannot get there', '警車開不到這裡' in s and '公' in s, s); i == 0 and shot(f'far{X}'); away = i == reps - 1 and reps > 1
                              m = pg.evaluate("a=>ST.go(14,12,a)", away); l = pg.evaluate("()=>[TGPIncident.case.left,ST.line()]"); ok(at + (' away from there as well: he has left' if away else ' on his way to them he has not left'), l[0] == away and ('正在尋找' in l[1]) == away, [m, l])
                              if away: continue
                              r = pg.evaluate("()=>ST.run(600,null,ST.still)"); E = pg.evaluate("()=>ST.EV"); ok(at + ' the panel, beside the police car', r[0] == 'panel' and len(E) == 1 and E[0][1]['how'] == 'stayed' and E[0][1]['met'] and '去找警察' in pg.inner_text('#incBody'), [E, pg.evaluate(info)])
                      next((1 for _ in range(6) if (pg.evaluate("()=>ST.fresh()"), pg.evaluate("()=>ST.hit('scooter')"))[1] == ''), 0); pg.evaluate("()=>ST.run(3,null,ST.still)"); pg.evaluate("([x,z])=>{const c=TGP.car;c.x=x;c.z=z;}", g.world(FAR[0])[0]); pg.evaluate("()=>ST.run(200,()=>TGPPolice.state==='searching',ST.still)"); pg.evaluate("()=>ST.run(50,null,ST.still)"); s = [pg.evaluate("()=>ST.line()")]; pg.evaluate("()=>ST.run(25,null,ST.still)"); s.append(pg.evaluate("()=>ST.line()")); ok('left, and no street near him: the line names the way back after a minute', '回到街道上' not in s[0] and '回到街道上' in s[1] and '公尺' not in s[1], s); shot('lost'); ok('no errors in the page', not g.errors, g.errors[:3]); pg.close(); continue
                  w = pg.evaluate("k=>ST.hit(k)", 'person' if name == 'person' else 'scooter'); ok('the blow counts', not w, w)
                  if w: pg.close(); continue
                  pg.evaluate("()=>ST.run(5)"); ok('no panel, the car stands', pg.evaluate("()=>TGPIncident.phase==='scene'&&Math.hypot(TGP.car.vx,TGP.car.vy)<.3")); n = pg.evaluate("()=>TGPRoam.down.length")
                  before = pg.evaluate("()=>TGPPolice.cars.map(o=>[o.x,o.z])")
                  if name in ('left', 'creep', 'cruise'): pg.evaluate("n=>{ST.w=ST.way()(35,20,n==='left'?0:4);if(n==='cruise'){TGP.CZ.lim=40;TGP.setup.autogas=true;document.body.classList.add('autogas');TGP.czAuto(true,true);}}", name)
                  drive = {'left': 'ST.w', 'creep': 'ST.w', 'cruise': "'auto'"}.get(name, 'null')
                  if name == 'second': w = pg.evaluate("()=>ST.hit('scooter')"); ok('a second blow, the same case', not w and pg.evaluate("()=>TGPIncident.case.hits.length") >= 2, w)
                  r = pg.evaluate(f"()=>ST.run(60,()=>TGPPolice.state==='coming'||TGPPolice.state==='searching',{drive})"); ok('the police know', r[1] in ('coming', 'searching'), r); pg.evaluate(f"()=>ST.run(6,null,{drive})"); shot('coming')
                  if name in ('district', 'mode'):
                      pg.evaluate("()=>{TGP.state.mode='race'}"); pg.click('#menuBtn'); pg.click('#pSetup'); time.sleep(.5)
                      if name == 'mode':
                          g.race_mode('solo'); time.sleep(.5); g.taipei(0); time.sleep(.5); g.start(timeout=120000); time.sleep(4); ok('nothing of it on the circuit', pg.evaluate("()=>TGPPolice.state===''&&TGPIncident.phase===''&&!document.querySelector('#polLine:not([hidden])')&&!document.querySelector('#incSay:not([hidden])')"), pg.evaluate("()=>[TGPPolice.state,TGPIncident.phase,TGP.W.roam?1:0]")); pg.click('#menuBtn'); pg.click('#pSetup'); time.sleep(.5)
                      begin(1); pg.evaluate("()=>{TGP.czAuto(false,true);TGP.state.mode='menu'}"); s = pg.evaluate("()=>[ST.sum(),TGPPolice.state,TGPIncident.phase,TGPPolice.officers.length,Math.min(...TGPPolice.cars.map(o=>Math.hypot(o.x-TGP.car.x,o.z-TGP.car.z))),TGPPolice.cars.filter(o=>TGPRoam.traffic.cars.includes(o)!==!!o.in).length]"); ok('a new start: five cars on patrol, nothing left over', s[0]['cars'] == 5 and s[0]['out'] == 0 and s[1] == '' and s[2] == '' and s[3] == 10 and s[5] == 0 and not s[0]['line'] and s[0]['down'] == 0, s)
                      def again(q): pg.evaluate("()=>{TGP.state.mode='race'}"); pg.click('#menuBtn'); pg.click('#pSetup'); time.sleep(.5); begin(q)
                      SIDE = "()=>{const P=TGPPolice,c=TGP.car,at=(x,z,a,b)=>P.near(x,z,a,b).pt,me=at(c.x,c.z,Math.cos(c.psi),-Math.sin(c.psi));return {part:me,cars:P.cars.map(o=>o.R.list[0].pt),officers:P.officers.length};}"  # across the river the streets are a part of their own, the bridges are closed
                      if pg.evaluate("()=>TGPRoam.net.parts") > 1:
                          seen = []
                          for q in (6, 1, 6): again(q); s = pg.evaluate(SIDE); seen.append(s['part']); ok(f'start {q}, one after the other: the five cars are on the side of the river where the player is', s['cars'] == [s['part']] * 5 and s['officers'] == 10, s)
                          ok('the starts were on both sides', len(set(seen)) == 2, seen); again(1); pg.evaluate("()=>{TGP.czAuto(false,true);TGP.state.mode='menu'}")
                      w = pg.evaluate("()=>{ST.LOG.length=0;return ST.hit('scooter')}"); ok('and another accident there', not w, w)
                  part = 0
                  while part < 60 and pg.evaluate(f"()=>ST.run(30,null,{drive})")[0] != 'panel': part += 1; part == 1 and shot('later')
                  E = pg.evaluate("()=>ST.EV"); ok('the panel, once', pg.evaluate("()=>TGPIncident.phase") == 'panel' and len(E) == 1 and pg.is_visible('#incident'), E or pg.evaluate("()=>[ST.sum(),TGPPolice.state]")); ok('stayed or left', bool(E) and E[0][1]['how'] == ('left' if name in ('left', 'cruise', 'creep') or name == 'second' and pg.evaluate("()=>TGPIncident.case.left") else 'stayed'), pg.evaluate("()=>TGPIncident.case&&[TGPIncident.case.left,TGPIncident.case.metres,TGPIncident.case.secs]"))
                  ok('officer beside the car', pg.evaluate("()=>TGPPolice.officers.some(w=>!w.in&&w.task==='driver'&&Math.hypot(w.x-TGP.car.x,w.z-TGP.car.z)<3.7)")); time.sleep(.7); shot('panel'); print('    ', json.dumps(pg.evaluate("()=>ST.LOG"), ensure_ascii=False), flush=True)
                  last = '回到' if name == 'back' else '繼續'
                  for _ in range(12):
                      b = [e for e in pg.query_selector_all('#incident button') if e.is_visible() and last in e.inner_text()]
                      if b: time.sleep(.6); b[0].click(); break
                      nx = pg.query_selector('#incident [data-a="next"]'); nx and nx.is_visible() and nx.click(); time.sleep(.1)
                  time.sleep(.3); pg.evaluate("()=>{TGP.state.mode='menu'}"); s = pg.evaluate("()=>[ST.sum(),TGPPolice.state,TGPIncident.phase]"); ok('panel closed, nobody lies there', s[0]['down'] == 0 and s[1] == '' and s[2] != 'panel', s)
                  if name == 'back': d = pg.evaluate("b=>TGPPolice.cars.map((o,i)=>+Math.hypot(o.x-b[i][0],o.z-b[i][1]).toFixed(1))", before); ok('police cars back where they were 5 s after the blow, give or take', s[0]['out'] == 0 and max(d) < 130, d)
                  r = pg.evaluate("()=>{const t=ST.t;TGP.CZ.lim=40;TGP.setup.autogas=true;document.body.classList.add('autogas');TGP.czAuto(true,true);return ST.run(900,()=>TGPPolice.officers.every(w=>w.in)&&TGPPolice.cars.every(o=>o.mode==='patrol'&&!o.stand),'auto').then(()=>+(ST.t-t).toFixed(0))}"); s = pg.evaluate("()=>ST.sum()"); ok('all on patrol again', s['out'] == 0 and s['modes'] == 'patrol patrol patrol patrol patrol' and not s['line'], [r, s] if s['modes'] == 'patrol patrol patrol patrol patrol' else [r, s, pg.evaluate("()=>[ST.LOG.slice(-6),TGPIncident.phase,TGPIncident.case&&Object.fromEntries(Object.entries(TGPIncident.case).filter(e=>typeof e[1]!=='object'&&typeof e[1]!=='function')),ST.t]"), pg.evaluate("()=>{const P=TGPPolice,c=TGP.car;return P.cars.filter(o=>o.mode!=='patrol').map(o=>({i:o.i,mode:o.mode,stand:o.stand,at:[o.x|0,o.z|0],me:[c.x|0,c.z|0],stray:o.stray&&[o.stray.x|0,o.stray.z|0],way:o.F&&o.F.done?P.way(o,o.F).d|0:null,v:o.v,g:o.g,halt:o.hs&&o.hs-o.R.s,goal:!!o.goal,still:o.still,slow:o.slow,why:o.why,to:o.to,of:o.of,pin:o.pin,give:o.give,in:o.in,b:o.b&&(o.b.type||'me')}))}")])
                  pg.evaluate("()=>ST.run(20,null,'auto')"); ok('nothing opens by itself', pg.evaluate("()=>ST.EV.length") == 1); shot('after'); ok('no NaN, nobody inside the player\'s car', *(lambda q: (q[0] == 0 and q[1] > -.12, q))(pg.evaluate("()=>[ST.nan,+ST.deep.toFixed(2),ST.deepAt,ST.deep<-.12?ST.tr:'']")))
                  ok('no errors in the page', not g.errors, g.errors[:3]); print('    ', round(time.time() - T0), 's', flush=True); pg.close()
              except Exception as e: print('FAIL', name, 'broke off', str(e)[:300], flush=True); bad.append(name + ': broke off')
            print('ALL PASS' if not bad else f'{len(bad)} FAILED: {bad}', flush=True)
    except BaseException as e: traceback.print_exc(); bad.append(str(e)[:200])
    finally: instrument.remove_copy(dst, root, src); os._exit(bool(bad))


if __name__ == '__main__': main()

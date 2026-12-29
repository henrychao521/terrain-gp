#!/usr/bin/env python3
"""Leisure mode in the streets of Taipei: starts from the first page of the menu, the screen in the car works by mouse, cruise and manual
driving, models and engine sound, and the racing car afterwards. Long drives with traffic: tools/test/roam/sim.py.

  python3 tools/test/cruise_check.py [ui|cars|race] [shots_dir|-] [start 0-2] [WxH] [day|dusk|night] [car]      exit 1 on a failure
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument
# engine loop: loudness by band at idle, cruising and hard driving, rendered offline through the same filters
ENG = """async car=>{ const out=[]; const real=TGPCruise.engine; TGPCruise.engine=()=>{}; TGP.CZ.on=false; await new Promise(r=>setTimeout(r,100)); for(const [n,rpm,thr] of [['idle',800,0],['cruise',1700,.2],['hard',5500,1]]){ const AC=new OfflineAudioContext(1,44100*2,44100),s=TGPCruise.spec(car); TGPCruise.engineStart(AC,AC.destination,car); real(rpm,thr,true); const d=(await AC.startRendering()).getChannelData(0).slice(44100,44100+32768);
  let p=0,pk=0;for(const v of d){p+=v*v;pk=Math.max(pk,Math.abs(v));} const E={}; for(const [a,b] of [[20,250],[250,1000],[1000,6000]]){let e=0;for(let f=a;f<b;f+=Math.max(4,a/12)){let re=0,im=0;for(let i=0;i<d.length;i+=2){const w=2*Math.PI*f*i/44100,h=.5-.5*Math.cos(2*Math.PI*i/d.length);re+=d[i]*h*Math.cos(w);im+=d[i]*h*Math.sin(w);}e+=(re*re+im*im)*Math.max(4,a/12);}E[a+'-'+b]=e;} const S=Object.values(E).reduce((a,b)=>a+b); out.push([n,'rms',+Math.sqrt(p/d.length).toFixed(3),'peak',+pk.toFixed(2),'low/mid/high %',...Object.values(E).map(e=>Math.round(100*e/S))]); } TGPCruise.engine=real; TGP.CZ.on=true; return out; }"""
# where a button of the car's screen is on the page
AT = """id=>{const P=TGP.CZ.pit,b=TGPCockpit.BTN.find(b=>b[0]===id),v=P.screen.position.clone().set(((b[1]+b[3]/2)/TGPCockpit.SW-.5)*.336,(.5-(b[2]+b[4]/2)/TGPCockpit.SH)*.21,0);P.screen.updateWorldMatrix(true,false);TGP.camera.updateMatrixWorld();v.applyMatrix4(P.screen.matrixWorld).project(TGP.camera);const r=TGP.renderer.domElement.getBoundingClientRect();return [r.left+(v.x+1)/2*r.width,r.top+(1-v.y)/2*r.height]}"""
ST = "()=>{const R=TGPCruise.RD;return {st:R.st,tr:R.tr,on:R.on,paused:R.el.paused,vol:R.vol,auto:TGP.CZ.auto,lim:TGP.CZ.lim,v:TGP.car.vx*3.6}}"
arg = sys.argv[1:] + [None] * 6; part = arg[0] or 'ui'; D = None if arg[1] in (None, '-') else arg[1]; frm = arg[2] or '0'; vp = tuple(map(int, (arg[3] or '1440x810').split('x'))); tod = arg[4] or 'day'; only = arg[5]
src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'cruise-{os.getpid()}')
instrument.instrument(src, dst, root); bad = []; big = vp[0] > 900 and vp[1] > 480; tag = f'{part}_{frm}_{vp[0]}_{tod}_{only or ""}'
def need(ok, what):
    if not ok: bad.append(what)
try:
    with H.serve(dst) as url, H.chrome(headless=True) as br:
        g = H.Game(br, url, [], viewport=vp, dpr=1); g.open('high' if big else 'mid'); pg = g.pg; shot = lambda n: D and (os.makedirs(D, exist_ok=True), pg.screenshot(path=f'{D}/{tag}_{n}.jpg', type='jpeg', quality=85))
        pg.evaluate("t=>{const s=document.querySelector('#tod');s.value=t;s.dispatchEvent(new Event('change',{bubbles:true}))}", tod); pg.click('.step[data-pane="map"]'); pg.click('#cityMode button[data-w="walk"]'); pg.click(f'#czFrom button[data-v="{frm}"]'); need(pg.locator('#cruiseGroup').get_attribute('hidden') is None, 'leisure settings on the mode page')
        need(pg.locator('#czCars button').count() == 5, 'five cars'); need(pg.inner_text('#btnStart') == '開始漫步', 'start label')
        if only: pg.evaluate("c=>{TGP.CZ.car=c;TGP.CZ.col=null}", only)
        shot('menu'); g.start(until=('race',), timeout=120000); time.sleep(6)
        r = pg.evaluate("()=>({map:TGP.setup.map,roam:TGP.W.roam,on:TGP.CZ.on,auto:TGP.CZ.auto,v:TGP.car.vx,x:TGP.car.x,road:TGPRoam.onRoad(TGP.car.x,TGP.car.z),t:TGPCruise.RD.el.currentTime,err:TGPCruise.RD.err,cars:TGPRoam.traffic.cars.filter(o=>o.on).length,real:!!TGP.CZ.model.real})"); print(r, flush=True)
        need(r['map'] == 'taipei' and r['roam'] and r['road'], 'in the streets of Taipei'); need(r['on'] and r['auto'], 'cruising'); need(r['t'] > .5 and not r['err'], 'radio plays'); need(r['cars'] > 5, 'traffic'); need(r['real'], 'car model'); shot('in')
        F = pg.evaluate("()=>new Promise(r=>{const a=[];let l=performance.now();const f=()=>{const n=performance.now();a.push(n-l);l=n;a.length<180?requestAnimationFrame(f):r(a.slice(5).sort((x,y)=>x-y))};requestAnimationFrame(f)})"); print('frame ms: median', round(F[len(F)//2], 1), 'p95', round(F[int(len(F)*.95)], 1), 'max', round(F[-1], 1), pg.evaluate("()=>[TGP.q,TGP.renderer.domElement.width]"), flush=True)
        if part == 'ui' and big:
            def press(i): x, y = pg.evaluate(AT, i); need(0 < x < vp[0] and 0 < y < vp[1], f'{i} on screen'); pg.mouse.click(x, y); time.sleep(.35); return pg.evaluate(ST)
            need(not pg.locator('#czPanel').is_visible() and not pg.locator('#wheel').is_visible(), 'only the car\'s own instruments inside'); a = pg.evaluate(ST)
            for i in range(8): b = press(f's{i}'); need(b['st'] == i, f'station {i}')
            b = press('prev'); need(b['st'] == 6, 'previous station'); b = press('next'); need(b['st'] == 7, 'next station'); t = b['tr']; b = press('skip'); need(b['tr'] != t, 'next song')
            b = press('power'); need(b['paused'] and not b['on'], 'radio off'); b = press('power'); need(b['on'] and not b['paused'], 'radio on'); v = b['vol']; b = press('vdn'); need(b['vol'] < v, 'quieter'); b = press('vup'); need(abs(b['vol'] - v) < .01, 'louder')
            l = b['lim']; b = press('ldn'); need(b['lim'] == l - 10, 'slower'); b = press('lup'); need(b['lim'] == l, 'faster'); CLEAR = "()=>{const c=TGP.car,h=window.__h||(window.__h=[c.x,c.z]),m=Math.hypot(c.x-h[0],c.z-h[1]);if(m>.3){window.__d=[(c.x-h[0])/m,(c.z-h[1])/m];window.__h=[c.x,c.z];}const d=window.__d;if(!d)return false;for(let s=5;s<=75;s+=5)if(!TGPRoam.onRoad(c.x+d[0]*s,c.z+d[1]*s,0))return false;for(const o of TGPRoam.traffic.cars)if(o.on){const x=o.x-c.x,z=o.z-c.z,a=x*d[0]+z*d[1];if(a>-5&&a<100&&Math.abs(x*d[1]-z*d[0])<8)o.on=false;}return true}"
            for _ in range(160): # the throttle is held without looking: hand over where the street runs straight and take the cars ahead away, or a corner or a queue decides the result
                if pg.evaluate(CLEAR): break
                time.sleep(.25)
            else: need(False, 'no straight street within 40 s')
            b = press('auto'); need(not b['auto'], 'manual from the screen')
            pg.keyboard.down('ArrowUp'); time.sleep(3); pg.keyboard.up('ArrowUp'); s = pg.evaluate(ST); need(s['v'] > 15 and not s['auto'], f'manual throttle {s["v"]}'); p0 = pg.evaluate("TGP.car.psi"); pg.keyboard.down('ArrowLeft'); time.sleep(1); pg.keyboard.up('ArrowLeft'); p1 = pg.evaluate("TGP.car.psi"); need(p1 > p0 + .1, f'steers left {p1-p0:.2f}'); shot('manual')
            pg.keyboard.press('KeyG'); need(pg.evaluate("TGP.CZ.auto"), 'G returns to automatic'); time.sleep(5); need(pg.evaluate("TGPRoam.onRoad(TGP.car.x,TGP.car.z,1)"), 'finds the street again')
            q = pg.evaluate("()=>{const c=TGP.car,R=TGPRoam;for(let i=0;i<4000;i++){const x=c.x+(Math.random()-.5)*900,z=c.z+(Math.random()-.5)*900;let ok=true;for(let a=0;a<6.3&&ok;a+=.5)for(const r of [0,15,30])if(R.onRoad(x+Math.cos(a)*r,z+Math.sin(a)*r,0))ok=false;if(ok){c.x=x;c.z=z;c.vx=c.vy=0;TGP.czAuto(true);return true}}return false}"); on = []
            for _ in range(5): time.sleep(1); on.append(pg.evaluate("TGPRoam.onRoad(TGP.car.x,TGP.car.z,0)"))
            need(not q or sum(on) >= 3, f'cruise from the middle of a block {on}') # it may cut the corner of an alley for a moment
            pg.mouse.move(400, 300); pg.mouse.down(); pg.mouse.move(700, 300, steps=4); need(abs(pg.evaluate("TGP.ROAM.yaw")) > .5, 'looks around'); time.sleep(.4); shot('look'); pg.mouse.up()
            pg.keyboard.press('Escape'); time.sleep(.3); need(pg.evaluate("TGPCruise.RD.el.paused"), 'pause stops the radio'); pg.click('#pResume'); time.sleep(.5); need(not pg.evaluate("TGPCruise.RD.el.paused"), 'resume')
            m = pg.evaluate("async()=>{const o=[];for(const s of TGPCruise.STATIONS)for(const t of s.list){const r=await fetch('audio/radio/'+t[0]+'.m4a',{method:'HEAD'});if(!r.ok)o.push(t[0]);}return o;}"); need(not m, f'missing {m}')
        if part == 'ui': pg.keyboard.press('KeyC'); time.sleep(1.8); shot('out')
        if part == 'cars':
            for c in ['sport', 'hatch', 'sedan', 'suv', 'retro']:
                m = pg.evaluate("async c=>{TGP.CZ.car=c;TGP.CZ.col=null;TGP.czApply(true);TGP.setupGrid();const m=TGP.CZ.model;await m.ready;let t=0;m.root.traverse(o=>{if(o.isMesh)t+=(o.geometry.index?o.geometry.index.count:o.geometry.attributes.position.count)/3});return [!!m.real,t|0]}", c); need(m[0] and m[1] < 110000, f'model {c} {m}'); print('   ', c, *m, flush=True); time.sleep(1); shot(c)
                for e in pg.evaluate(ENG, c): print('   ', *e, flush=True); need(e[2] and .02 < e[2] < .2, 'engine level ' + c)
        if part == 'race':
            pg.keyboard.press('Escape'); time.sleep(.3); pg.evaluate("()=>{document.querySelector('#pSetup').click()}"); time.sleep(.5); pg.click('.step[data-pane="race"]'); pg.click('#raceMode button[data-r="solo"]'); g.start(until=('race', 'lights', 'count'), timeout=120000); time.sleep(3)
            r = pg.evaluate("()=>({lim:TGP.SPEC.limiter,m:TGP.SPEC.m,cruise:!!TGP.SPEC.cruise,roam:!!TGP.W.roam,cls:document.body.className,paused:TGPCruise.RD.el.paused,map:TGP.setup.map})"); print(r); need(r['lim'] == 15000 and r['m'] == 850 and not r['cruise'] and not r['roam'] and 'cruise' not in r['cls'] and r['paused'], 'racing car back'); shot('race')
        import threading; threading.Timer(8, lambda: (instrument.remove_copy(dst, root, src), os._exit(bool(bad)))).start() # Chrome sometimes never closes
        need(not g.errors, 'errors'); print(json.dumps({'part': tag, 'ok': not bad, 'failed': bad, 'errors': g.errors[:4]}, ensure_ascii=False), flush=True)
finally: instrument.remove_copy(dst, root, src)
os._exit(bool(bad))

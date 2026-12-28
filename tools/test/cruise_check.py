#!/usr/bin/env python3
"""Leisure mode: every road car drives itself round without touching anything, gives way to the player, radio and engine sound.

  python3 tools/test/cruise_check.py [preset] [shots_dir|-] [car,car]      exit 1 on a failure
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument
# physics stepped by hand, faster than real time: a whole lap (or 400 s) with the automatic cruise
LAP = """async car=>{ const T=TGP,W=T.W,c=T.car; T.CZ.car=car;T.CZ.col=null;T.czApply(true);T.setupGrid();T.czAuto(true,true);T.state.mode='race'; const DT=1/240; let t=0,go=0,lk=c.k,vmax=0,hits=0,minEdge=9,stop=0,rpm=0,A=[],gears={},resets=0,ay=0,ayAt=0,why=[];
 for(;t<400&&go<W.n;){ T.state.mode='race'; T.readInput(1/60); T.gearLogic(1/60,T.inp); const x0=c.x,z0=c.z; for(let i=0;i<4;i++){T.physicsStep(DT,T.inp);t+=DT;} T.state.t+=1/60;
  if(c.hit>0.3){hits++;if(why.length<4)why.push([+t.toFixed(1),c.k,+c.lat.toFixed(1),+c.hit.toFixed(1)]);} c.hit=0; const d=(c.k-lk+W.n)%W.n; if(d<W.n/2){go+=d;} lk=c.k; if(Math.hypot(c.x-x0,c.z-z0)>3)resets++; const v=Math.hypot(c.vx,c.vy)*3.6; vmax=Math.max(vmax,v); if(t>8&&v<3)stop++; rpm=Math.max(rpm,c.rpm); A.push(Math.abs(c.r*c.vx));if(Math.abs(c.r*c.vx)>ay&&t>1){ay=Math.abs(c.r*c.vx);ayAt=[+t.toFixed(1),c.k,+v.toFixed(0),+(1/W.kappa[c.k]).toFixed(0)];} gears[c.gear]=(gears[c.gear]||0)+1;
  minEdge=Math.min(minEdge,(c.lat>0?W.hwL[c.k]:W.hwR[c.k])-Math.abs(c.lat)); T.state.mode='menu'; if((t*60|0)%600===0)await new Promise(r=>setTimeout(r,0)); }
 T.setupGrid(); T.placeCar(60,-2.6); T.CZ.auto=false; T.keys.ArrowUp=true; let z50=0; while(z50<15&&c.vx<13.9){T.state.mode='race';T.readInput(1/60);T.gearLogic(1/60,T.inp);for(let i=0;i<4;i++)T.physicsStep(DT,T.inp);T.state.t+=1/60;z50+=1/60;} T.keys.ArrowUp=false; T.CZ.auto=true; T.state.mode='menu'; z50=+z50.toFixed(1);
 return {car,lap:+(go/W.n).toFixed(2),t:Math.round(t),vmax:+vmax.toFixed(1),hits,why,resets,stop,minEdge:+minEdge.toFixed(2),rpm:Math.round(rpm),ay:+ay.toFixed(1),ayAt,ay99:+A.sort((a,b)=>a-b)[Math.floor(A.length*.99)].toFixed(1),z50,gears}; }"""
# engine loop: loudness by band at idle, cruising and hard driving, rendered offline through the same filters
ENG = """async car=>{ const out=[]; const real=TGPCruise.engine; TGPCruise.engine=()=>{}; TGP.CZ.on=false; await new Promise(r=>setTimeout(r,100)); for(const [n,rpm,thr] of [['idle',800,0],['cruise',1700,.2],['hard',5500,1]]){ const AC=new OfflineAudioContext(1,44100*2,44100),s=TGPCruise.spec(car); TGPCruise.engineStart(AC,AC.destination,car); real(rpm,thr,true); const d=(await AC.startRendering()).getChannelData(0).slice(44100,44100+32768);
  let p=0,pk=0;for(const v of d){p+=v*v;pk=Math.max(pk,Math.abs(v));} const E={}; for(const [a,b] of [[20,250],[250,1000],[1000,6000]]){let e=0;for(let f=a;f<b;f+=Math.max(4,a/12)){let re=0,im=0;for(let i=0;i<d.length;i+=2){const w=2*Math.PI*f*i/44100,h=.5-.5*Math.cos(2*Math.PI*i/d.length);re+=d[i]*h*Math.cos(w);im+=d[i]*h*Math.sin(w);}e+=(re*re+im*im)*Math.max(4,a/12);}E[a+'-'+b]=e;} const S=Object.values(E).reduce((a,b)=>a+b); out.push([n,'rms',+Math.sqrt(p/d.length).toFixed(3),'peak',+pk.toFixed(2),'low/mid/high %',...Object.values(E).map(e=>Math.round(100*e/S))]); } TGPCruise.engine=real; TGP.CZ.on=true; return out; }"""
src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'cruise-{os.getpid()}')
instrument.instrument(src, dst, root); bad = []; P = int(sys.argv[1]) if len(sys.argv) > 1 else 2; D = sys.argv[2] if len(sys.argv) > 2 else None; D = None if D == '-' else D; CARS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['sport', 'hatch', 'sedan', 'suv', 'retro']
def need(ok, what):
    if not ok: bad.append(what)
try:
    with H.serve(dst) as url, H.chrome(headless=True) as br:
        g = H.Game(br, url, [], viewport=(844, 390), dpr=1); g.open('mid'); pg = g.pg; g.taipei(P); pg.click('.step[data-pane="race"]'); pg.click('#raceMode button[data-r="cruise"]')
        need(pg.locator('#czCars button').count() == 5, 'five cars'); need(pg.inner_text('#btnStart') == '開始逛街', 'start label')
        if D: os.makedirs(D, exist_ok=True); pg.screenshot(path=D + '/menu.png')
        g.start(until=('race',)); time.sleep(5)
        r = pg.evaluate("()=>({v:TGP.car.vx,on:TGP.CZ.on,auto:TGP.CZ.auto,t:TGPCruise.RD.el.currentTime,p:TGPCruise.RD.el.paused,err:TGPCruise.RD.err,src:TGPCruise.RD.el.src.split('/').pop()})"); print(r); need(r['on'] and r['auto'] and r['v'] > 2, 'drives itself'); need(r['t'] > .5 and not r['p'] and not r['err'], 'radio plays')
        if D: pg.screenshot(path=D + '/drive.png')
        pg.click('#czNext'); time.sleep(1.5); s = pg.evaluate("()=>[TGPCruise.RD.st,TGPCruise.RD.el.src.split('/').pop(),TGPCruise.RD.el.paused]"); print(s); need(s[1] != r['src'] and not s[2], 'next station')
        pg.click('#czPow'); need(pg.evaluate("TGPCruise.RD.el.paused"), 'radio off'); pg.click('#czPow')
        pg.keyboard.down('ArrowLeft'); time.sleep(.4); pg.keyboard.up('ArrowLeft'); need(not pg.evaluate("TGP.CZ.auto"), 'steering takes over')
        pg.keyboard.down('ArrowUp'); time.sleep(3.5); pg.keyboard.up('ArrowUp'); need(pg.evaluate("TGP.car.vx") > 3, 'manual throttle'); pg.keyboard.press('KeyG'); need(pg.evaluate("TGP.CZ.auto"), 'G returns to automatic')
        pg.keyboard.press('Escape'); time.sleep(.3); need(pg.evaluate("TGPCruise.RD.el.paused"), 'pause stops the radio'); pg.click('#pResume'); time.sleep(.5); need(not pg.evaluate("TGPCruise.RD.el.paused"), 'resume')
        tracks = pg.evaluate("async()=>{const o=[];for(const s of TGPCruise.STATIONS)for(const t of s.list){const r=await fetch('audio/radio/'+t[0]+'.m4a',{method:'HEAD'});if(!r.ok)o.push(t[0]);}return o;}"); need(not tracks, f'missing {tracks}')
        for c in CARS:
            m = pg.evaluate("async c=>{TGP.CZ.car=c;TGP.czApply(true);const m=TGP.CZ.model;await m.ready;let t=0;m.root.traverse(o=>{if(o.isMesh)t+=(o.geometry.index?o.geometry.index.count:o.geometry.attributes.position.count)/3});return [!!m.real,t|0]}", c); need(m[0] and m[1] < 100000, f'model {c} {m}'); print('   ', c, *m)
            r = pg.evaluate(LAP, c); ok = r['lap'] >= 1 and not r['hits'] and not r['resets'] and not r['stop'] and r['minEdge'] > .9; need(ok, 'lap ' + c); print(json.dumps(r, ensure_ascii=False), flush=True)
            for e in pg.evaluate(ENG, c): print('   ', *e); need(e[2] and .02 < e[2] < .2, 'engine level ' + c)
        pg.evaluate("()=>{TGP.setup.mode='solo';TGP.czApply(false);TGP.setupGrid();}"); need(pg.evaluate("TGP.SPEC.limiter===15000&&TGP.SPEC.m===850&&!TGP.SPEC.cruise&&!document.body.classList.contains('cruise')"), 'racing car back')
        need(not g.errors, 'errors'); print(json.dumps({'ok': not bad, 'failed': bad, 'errors': g.errors[:4]}, ensure_ascii=False), flush=True)
finally: instrument.remove_copy(dst, root, src)
os._exit(bool(bad))

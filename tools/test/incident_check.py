#!/usr/bin/env python3
"""What follows a crash with somebody on a scooter or on foot (incident.js), in the walking mode, headless. TGPIncident.hit is called the way roam.js does, the police
are a stub, the time is stepped by hand (60 frames to the second), only the panel is tried in real time.

  python3 tools/test/incident_check.py [all|course|panel|phone] [shots_dir|-]      exit 1 on a failure

course  no panel within 60 s; the car brakes to a stop and stands until the player wants to go; one call with the street; caught() opens the panel once; leaving; a second
        crash; left without police.js; nothing over a menu; back before the crash; reverse gear; automatic throttle; without police.js the panel after 20 s of standing; a new start
panel   the numbers, the pages for both kinds of victim, the rule for the pavement, the carriageway and a crossing, sources, keyboard, focus, the pause
phone   every page and the line of the call in portrait and landscape, on the road and in the cockpit: nothing cut, nothing under it that has to be touched or read
"""
import json, math, os, re, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument
part = sys.argv[1] if len(sys.argv) > 1 else 'all'; D = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != '-' else None
src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'incident-{os.getpid()}')
bad, errors, tag = [], [], ''
CASES = [dict(kind='scooter', kmh=30, rel=22, limit=50, light=None, brake=True, auto=True), dict(kind='person', kmh=50, rel=50, limit=50, light=0, brake=False, auto=False), dict(kind='scooter', kmh=70, rel=41, limit=60, light=2, brake=True, auto=False), dict(kind='person', kmh=9, rel=9, limit=None, light=1, brake=True, auto=False)]
LIB = r"""()=>{const T=TGP,c=T.car,R=TGPRoam,L=TGPLife,X=window.IX={calls:[],cleared:0,said:[]};
 X.police=on=>{window.TGPPolice=on?{state:'',call:q=>{X.calls.push({street:q.street,t:TGPIncident.case.t,person:!!q.person,kind:q.kind});TGPPolice.state='coming'},clear(){X.cleared++;TGPPolice.state=''},reset(){}}:undefined;X.calls.length=0};
 X.line=()=>{const e=document.querySelector('#incSay');return e&&!e.hidden?e.textContent:''}; X.open=()=>{const e=document.querySelector('#incident');return !!e&&!e.hidden};
 X.now=()=>({p:TGPIncident.phase,open:X.open(),left:TGPIncident.left,auto:T.CZ.auto,x:c.x,z:c.z,v:Math.hypot(c.vx,c.vy),mode:T.state.mode,gear:c.gear,thr:T.inp.thr,brk:T.inp.brk});
 X.step=(secs,want,f)=>{const n=Math.round(secs*60);let k=0;for(;k<n;k++){if(TGPIncident.hold)break;T.state.mode='race';const w=typeof want==='function'?want(k):want||{};T.keys.ArrowUp=!!w.up;T.inp.steer=w.steer||0;
   if(!T.CZ.auto){T.inp.thr=w.up?.6:0;T.inp.brk=0}else if(T.czDrive)T.czDrive(1/60,0);TGPIncident.step(1/60);for(let i=0;i<4;i++)T.physicsStep(1/240,T.inp);X.none();R.tick(1/60,c);X.none();L.update(1/60,T.camera);const s=X.line();if(s&&X.said[X.said.length-1]!==s)X.said.push(s);if(f&&f(k)===false)break}if(!TGPIncident.hold)T.state.mode='menu';T.keys.ArrowUp=false;return k/60};
 X.none=()=>{for(const l of[R.traffic.cars,R.traffic.rid])for(const o of l){o.on=false;o.wait=9}}; // an empty street: the crashes are made by hand here
 X.fresh=()=>{T.state.mode='race';TGPIncident.reset();X.said.length=0;X.calls.length=0;X.cleared=0;T.state.mode='menu';for(const l of[R.traffic.cars,R.traffic.rid])for(const o of l){o.on=false;o.wait=2}const p=X.road;c.x=p.x;c.z=p.z;c.psi=p.psi;c.vx=c.vy=c.r=0;c.gear=1;c.delta=0;T.czAuto(false,true);X.step(1)};
 X.go=v=>{c.vx=v/3.6;c.vy=0}; X.hit=o=>{TGPIncident.hit(Object.assign({kind:'scooter',x:c.x+3*Math.cos(c.psi),z:c.z-3*Math.sin(c.psi),riders:1},o))};
 X.trip=()=>{const q={m:0,t:0,last:0,x:c.x,z:c.z};X.tr=q;const s=TGPIncident.step;if(!X.st0){X.st0=s;TGPIncident.step=dt=>{const r=X.st0(dt),t=X.tr;if(t){t.t+=dt;t.m+=Math.hypot(c.x-t.x,c.z-t.z);t.x=c.x;t.z=c.z;if(Math.hypot(c.vx,c.vy)>1)t.last=t.t}return r}}}; // the way and the time since now, worked out beside incident.js
 X.road={x:c.x,z:c.z,psi:c.psi}; X.away=m=>{const x=c.x,z=c.z;return X.step(60,()=>({up:Math.hypot(c.vx,c.vy)<14}),()=>Math.hypot(c.x-x,c.z-z)<m)}}"""
SIDE = """()=>{const o=[],d=document.documentElement;if(d.scrollWidth>innerWidth)o.push('page');for(const s of ['#incident','#incident .card','#incident header','#incident .tabs','#incBody','#incident footer']){const e=document.querySelector(s);if(e.scrollWidth>e.clientWidth+1)o.push(s);}
  const c=document.querySelector('#incident .card').getBoundingClientRect();if(c.left<0||c.right>innerWidth||c.top<0||c.bottom>innerHeight)o.push('card outside');for(const e of document.querySelectorAll('#incident footer button,#incident header button')){const r=e.getBoundingClientRect();if(r.right>c.right||r.left<c.left||r.bottom>c.bottom+1||r.height<38||r.width<34)o.push('button '+e.textContent.trim()+' '+[r.width|0,r.height|0]);if(e.scrollWidth>e.clientWidth+1)o.push('text cut '+e.textContent.trim());}return o}"""
LINE = """()=>{const e=document.querySelector('#incSay'),a=e.getBoundingClientRect(),o=[];if(a.left<0||a.right>innerWidth||a.bottom>innerHeight)o.push('outside');if(a.top<innerHeight/2)o.push('upper half '+(a.top/innerHeight).toFixed(2));const n=Math.round((a.height-12)/parseFloat(getComputedStyle(e).lineHeight));if(n>3)o.push(n+' lines');
  for(const s of ['#czPanel','#mapBox','#hudBtns','#menuBtn','#steerRail','#steerBtns','#tGas','#tBrake','#shiftBtns','#wheel','#locPill','#banner','#tHorn','.zhint']){for(const q of document.querySelectorAll(s)){const b=q.getBoundingClientRect(),st=getComputedStyle(q);if(!b.width||st.visibility==='hidden'||st.opacity==='0'||st.display==='none')continue;if(a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1)o.push(s+' '+[b.left,b.top,b.right,b.bottom].map(Math.round))}}return {o,box:[a.left,a.top,a.right,a.bottom].map(Math.round),n,live:e.getAttribute('aria-live')}}"""


def need(ok, what):
    if not ok: bad.append(f'{tag}: {what}'); print('  FAILED', tag, what, flush=True)


def stop(v): return math.floor(v / 3.6 * 15 + .5) / 10, math.floor((v / 3.6) ** 2 / 1.4 + .5) / 10  # the same sum as the panel's, worked out here


class Phone:  # a browser whose pages have a touch screen
    def __init__(self, b): self.b = b
    def new_page(self, **k): return self.b.new_page(**k, has_touch=True, is_mobile=True)


def enter(br, vp, q='low'):
    g = H.Game(br, url, [], viewport=vp, dpr=1); g.open(q); pg = g.pg
    pg.click('.step[data-pane="map"]'); pg.click('#cityMode button[data-w="walk"]'); pg.click('#czFrom button[data-v="0"]'); g.start(until=('race',), timeout=120000); time.sleep(3)
    need(pg.evaluate('TGP.W.roam && !!window.TGPIncident'), 'walking mode'); pg.evaluate("()=>{TGP.czAuto(false,true);TGP.state.mode='menu'}"); pg.evaluate(LIB); pg.evaluate("IX.police(true)"); return g


def shot(pg, name):
    if D: os.makedirs(D, exist_ok=True); pg.screenshot(path=f'{D}/{name}.jpg', type='jpeg', quality=88)


def course(pg):
    global tag; E = pg.evaluate; now = lambda: E("IX.now()")
    tag = 'no panel'; E("IX.fresh()"); E("()=>{TGP.czAuto(true,true);IX.go(50)}"); E("IX.step(.1)"); E("c=>IX.hit(c)", CASES[0]); a = now(); need(a['p'] == 'scene' and not a['open'], f'phase {a}')
    t = E("IX.step(8,null,()=>Math.hypot(TGP.car.vx,TGP.car.vy)>.1)"); a = now(); print('   stopped after', round(t, 2), 's', flush=True); need(t < 4 and not a['auto'], f'brakes to a stop, cruise off {t} {a}')
    E("IX.step(60)"); b = now(); need(b['p'] == 'scene' and not b['open'] and b['mode'] != 'panel', f'no panel within 60 s {b}'); need(math.hypot(a['x'] - b['x'], a['z'] - b['z']) < .3, 'stands there'); c = E("IX.calls"); s = E("IX.said"); print('  ', c, s, flush=True)
    need(len(c) == 1 and 9.5 < c[0]['t'] < 16, f'one call {c}'); need(s and '110' in s[0] and '機車騎士' in s[0] and (not c[0]['street'] or c[0]['street'] in s[0]), f'the words {s}'); need(E("IX.line()") == '', 'the line goes')
    tag = 'caught'; r = E("()=>[TGPIncident.caught({how:'stayed',secs:50,metres:0,by:3,took:95}),TGPIncident.caught({how:'left'}),TGPIncident.phase,IX.open()]"); need(r == [True, False, 'panel', True], f'opens once {r}'); s = pg.inner_text('#incBody'); need('留在現場' in s and '1 分 35 秒' in s and '離開' not in s, f'first page {s}'); need(pg.inner_text('#incTitle') == '你的車和機車相撞', 'title')
    pg.wait_for_timeout(600); pg.click('#incTab4'); need(pg.inner_text('#incBody li:first-child b') == '沒有依規定處置', 'law page'); pg.click('#incTab5'); need('留在現場' in pg.inner_text('#incBody'), 'question on staying'); pg.click('#incident [data-a="go"]'); need(E("IX.cleared") == 1 and E("TGPRoam.down?TGPRoam.down.length:0") == 0, 'the scene is cleared'); need(E("[...TGPLife.state.people,...(TGPLife.state.extra||[])].filter(p=>p.stop).length") == 0, 'people released')
    a = now(); E("IX.step(5)"); b = now(); need(b['p'] == 'wait' and math.hypot(a['x'] - b['x'], a['z'] - b['z']) < .3, 'stands until the player drives on'); E("IX.step(3,{up:true})"); b = now(); need(b['p'] == '' and b['v'] > 1, f'drives on {b}'); E("IX.step(30)"); need(not E("IX.open()"), 'and no panel again')
    tag = 'leaving'; E("IX.fresh()"); E("IX.go(40)"); E("c=>IX.hit(c)", CASES[1]); E("IX.trip()"); E("IX.step(3,{up:true})"); need(now()['v'] < 6, 'a key still down from before does not carry the car on at once'); E("IX.step(1)"); E("IX.away(20)"); b = now(); need(not b['left'], 'not yet left at 20 m'); E("IX.away(60)"); b = now(); need(b['left'] and b['p'] == 'scene' and not b['open'], f'left {b}'); E("IX.step(14)"); s = E("IX.said"); print('  ', s, flush=True); need(any('開走了' in q for q in s) and len(E("IX.calls")) == 1, 'the witness sees it go')
    m = E("TGPIncident.case.metres"); need(50 < m < 400, f'metres {m}'); E("IX.step(12,()=>({}),()=>{const c=TGP.car;c.vx*=.95;c.vy*=.95;return true})"); E("TGPIncident.caught({how:'left',secs:9999,metres:9999,by:1,took:80})"); s = pg.inner_text('#incBody'); q = E("IX.tr"); k = E("(({metres,secs})=>({metres,secs}))(TGPIncident.case)"); print('   since the crash', round(q['m'], 1), 'm,', round(q['last'], 1), 's until it stood; shown', round(k['metres'], 1), round(k['secs'], 1), flush=True); w = round(k['secs']); w = f'{w} 秒' if w < 60 else f'{w // 60} 分 {w % 60} 秒'; need(abs(q['m'] - k['metres']) < 3 and abs(q['last'] - k['secs']) < .3 and q['t'] > q['last'] + 2, 'metres and seconds both from the crash to the last stop'); need('離開現場' in s and f"從撞擊算起：{w}後停車，開了 {int(k['metres'] / 10 + .5) * 10} 公尺" in s, f'first page {s}'); pg.wait_for_timeout(600); pg.click('#incTab4'); need(pg.inner_text('#incBody li:first-child b') == '肇事逃逸：駕照', 'leaving comes first'); shot(pg, 'left_law'); pg.click('#incTab5'); need('離開了現場' in pg.inner_text('#incBody'), 'question on leaving'); E("TGPIncident.close()")
    tag = 'second crash'; E("IX.fresh()"); E("IX.go(50)"); E("c=>IX.hit(c)", CASES[0]); E("IX.step(6)"); E("IX.step(4,{up:true},()=>Math.hypot(TGP.car.vx,TGP.car.vy)<3)"); need(now()['v'] > 1, 'drives again'); E("c=>IX.hit(Object.assign(c,{riders:2}))", CASES[1]); E("IX.step(5)"); a = now(); need(a['v'] < .3 and a['p'] == 'scene', f'brakes again {a}'); h = E("[TGPIncident.people,TGPIncident.info.kmh,TGPIncident.case.hits.map(o=>[o.kind,o.kmh,o.riders,Math.round(o.x),Math.round(o.z)])]"); need(h[0] == 3 and h[1] == 30, f'three people, the numbers of the first {h}'); E("TGPIncident.caught({how:'stayed'})"); s = pg.inner_text('#incBody'); need('3 人' in s and '共 2 次碰撞' in s, 'says so'); E("TGPIncident.close()"); need(len(E("IX.calls")) <= 1, 'one case for the police')
    tag = 'retry'; E("IX.fresh()"); E("TGP.czAuto(true,true)"); E("IX.go(45)"); E("IX.away(75)"); E("c=>IX.hit(c)", CASES[1]); E("IX.step(12)"); E("TGPIncident.caught({how:'stayed'})"); b = E("TGPIncident.case.before"); i = E("TGPIncident.info"); pg.wait_for_timeout(600); pg.click('#incident [data-a="retry"]'); a = now(); print('   back', round(math.hypot(a['x'] - i['x'], a['z'] - i['z']), 1), 'm away,', round(b['d'], 1), 'm of driving', flush=True); need(b and b['d'] > 58 and math.hypot(a['x'] - b['x'], a['z'] - b['z']) < 2 and a['p'] == '' and a['v'] < .5 and not a['auto'] and E("TGPRoam.onRoad(TGP.car.x,TGP.car.z)"), f'before the crash {a} {b}'); need(E("[...TGPLife.state.people,...(TGPLife.state.extra||[])].filter(p=>p.stop||p.down||p.gone).length") == 0, 'everybody as before')
    tag = 'reverse gear'; E("IX.fresh()"); E("()=>{const c=TGP.car;c.gear=-1;c.vx=-4}"); E("c=>IX.hit(c)", CASES[0]); t = E("IX.step(6,null,()=>Math.hypot(TGP.car.vx,TGP.car.vy)>.1)"); a = now(); E("IX.step(4)"); b = now(); need(t < 4 and math.hypot(a['x'] - b['x'], a['z'] - b['z']) < .3, f'stops and stays {t} {b}')
    tag = 'automatic throttle'; E("IX.fresh()"); E("TGP.setup.autogas=true"); E("IX.go(40)"); E("c=>IX.hit(c)", CASES[0]); E("IX.step(6)"); a = now(); E("IX.step(6,{up:false})"); b = now(); need(math.hypot(a['x'] - b['x'], a['z'] - b['z']) < .3, 'does not drive off alone'); E("IX.step(.3,{steer:.5})"); E("IX.step(2,{up:true})"); need(now()['v'] > 1, 'the wheel lets it go'); E("TGP.setup.autogas=false")
    tag = 'braking first'; E("IX.fresh()"); E("()=>{for(const v of [75,75,60,45,30,20]){IX.go(v);IX.step(.05)}IX.go(20)}"); E("c=>IX.hit(c)", dict(CASES[2], kmh=20, limit=50)); E("IX.step(3)"); E("TGPIncident.caught({how:'stayed'})"); top = E("TGPIncident.info.top"); s = pg.inner_text('#incBody'); need(73 <= top <= 76 and f'{top} km/h' in s and '20 km/h' in s and f'撞擊前超過 {top - 50} km/h' in s and '沒有超過' not in s, f'both speeds {top} {s}'); pg.wait_for_timeout(600); pg.click('#incTab1'); r, k = stop(top); s = pg.inner_text('#incBody'); need(f'{r + k:.1f} 公尺' in s and '因為撞擊前已經減速' in s, f'page 2 {s}'); shot(pg, 'braking_2'); pg.click('#incTab5'); need(f'不是 {top} km/h' in pg.inner_text('#incBody'), 'page 6'); E("TGPIncident.close()")
    tag = 'through a car'; E("IX.fresh()"); E("c=>IX.hit(c)", dict(CASES[0], via='car')); E("IX.step(3)"); E("TGPIncident.caught({how:'stayed'})"); need(pg.inner_text('#incTitle') == '你撞上別的車，那輛車再撞上機車' and '那輛車與機車的相對速度' in pg.inner_text('#incBody') and '撞上那輛車時的車速' in pg.inner_text('#incBody'), 'says so'); shot(pg, 'via'); E("TGPIncident.close()")
    tag = 'gamepad'; E("IX.fresh()"); E("c=>IX.hit(c)", CASES[0]); E("IX.step(2)"); E("()=>{const b=Array.from({length:17},()=>({pressed:false,value:0}));window.PAD={index:0,axes:[0,0,0,0],buttons:b};b[0].pressed=true;Object.defineProperty(navigator,'getGamepads',{configurable:true,value:()=>[PAD]});TGPIncident.caught({how:'stayed'})}"); pg.wait_for_timeout(700); E("PAD.buttons[0].pressed=false"); pg.wait_for_timeout(300); need(E("IX.open()"), 'a button held since before does nothing')
    press = "async i=>{PAD.buttons[i].pressed=true;await new Promise(r=>setTimeout(r,250));PAD.buttons[i].pressed=false;await new Promise(r=>setTimeout(r,250))}"; E(press, 5); need(pg.get_attribute('#incTab1', 'aria-selected') == 'true', 'the shoulder turns the page'); shot(pg, 'gamepad'); E(press, 4); need(pg.get_attribute('#incTab0', 'aria-selected') == 'true', 'and back'); E(press, 0); need(E("TGPIncident.phase") == 'wait', 'A goes on'); E("()=>{delete navigator.getGamepads}")
    tag = 'no police'; E("IX.fresh()"); E("IX.police(false)"); E("IX.go(50)"); E("c=>IX.hit(c)", CASES[0]); t = E("IX.step(60)"); need(E("IX.open()") and 20 < t < 26, f'panel after {t:.1f} s'); s = pg.inner_text('#incBody'); need('警察到場' not in s, 'no word of the police'); E("TGPIncident.close()"); E("IX.police(true)")
    tag = 'no police, left'; E("IX.fresh()"); E("IX.police(false)"); E("IX.go(50)"); E("c=>IX.hit(c)", CASES[0]); E("IX.step(4)"); E("IX.away(90)"); a = now(); need(a['left'] and not a['open'], f'left {a}'); t = E("IX.step(60,null,()=>{const c=TGP.car;c.vx*=.9;c.vy*=.9;return true})"); need(E("IX.open()") and 18 < t < 26 and '離開現場' in pg.inner_text('#incBody'), f'panel where the car stands {t:.1f} s'); E("TGPIncident.close()"); E("IX.step(2,{up:true})"); E("IX.step(1)"); E("c=>IX.hit(c)", CASES[1]); need(E("TGPIncident.case.hits.length") == 1 and now()['p'] == 'scene', 'the next crash is a new case'); E("IX.police(true)")
    tag = 'police there'; E("IX.fresh()"); E("IX.go(40)"); E("c=>IX.hit(c)", CASES[1]); E("IX.step(20)"); E("()=>{TGPPolice.state='there'}"); E("IX.step(2)"); E("()=>{IX.said.length=0}"); E("IX.away(70)"); E("IX.step(5)"); s = E("IX.said"); need(now()['left'] and not any('開走了' in q for q in s), f'nobody tells the police what they see {s}')
    tag = 'over a menu'; E("IX.fresh()"); E("IX.go(40)"); E("c=>IX.hit(c)", CASES[1]); E("IX.step(20)"); E("()=>{TGP.state.mode='race'}"); pg.click('#menuBtn'); r = E("TGPIncident.caught({how:'stayed',took:30})"); time.sleep(.5); need(pg.is_visible('#pause') and not E("IX.open()"), 'nothing opens over the pause'); pg.click('#pResume'); time.sleep(.6); need(E("IX.open()") and not pg.is_visible('#pause'), 'it opens afterwards'); pg.keyboard.press('Escape'); a = now(); need(a['mode'] == 'race' and not a['open'], f'and the game goes on {a}'); E("()=>{TGP.state.mode='menu'}")
    tag = 'new start'; E("IX.fresh()"); E("c=>IX.hit(c)", CASES[1]); E("IX.step(5)"); E("TGPIncident.reset()"); s = [now()['p'], E("IX.line()"), E("[...TGPLife.state.people,...(TGPLife.state.extra||[])].filter(p=>p.stop||p.down||p.gone).map(p=>[p.stop,p.down,p.gone,p.act||'',!!p.home,+Math.hypot(p.x-TGP.car.x,p.z-TGP.car.z).toFixed(1)])")]; need(s == ['', '', []], f'forgets the crash {s}')


def thumb(pg, name):  # a thumb on the gas and one on the brake while the panel opens, lifted 1 s later; then a short tap at once
    c = pg.context.new_cdp_session(pg); touch = lambda t, p: c.send('Input.dispatchTouchEvent', {'type': t, 'touchPoints': p})
    for sel in ('#tGas', '#tBrake'):
        pg.evaluate("IX.fresh()"); b = pg.locator(sel).bounding_box(); x, y = b['x'] + b['width'] / 2, b['y'] + b['height'] * .4; pg.evaluate("c=>IX.hit(c)", CASES[0]); pg.evaluate("IX.step(2)"); touch('touchStart', [{'x': x, 'y': y}]); pg.evaluate("TGPIncident.caught({how:'stayed'})"); time.sleep(1); touch('touchEnd', []); time.sleep(.3); need(pg.evaluate("IX.open()"), f'{name}: a thumb lifted from {sel}')
        pg.evaluate("()=>{TGPIncident.close();IX.fresh()}"); pg.evaluate("c=>IX.hit(c)", CASES[0]); pg.evaluate("IX.step(2)"); pg.evaluate("TGPIncident.caught({how:'stayed'})"); touch('touchStart', [{'x': x, 'y': y}]); time.sleep(.05); touch('touchEnd', []); time.sleep(.3); need(pg.evaluate("IX.open()"), f'{name}: a tap on {sel} as it opens')
        time.sleep(.5); b = pg.locator('#incident [data-a="go"]').bounding_box(); touch('touchStart', [{'x': b['x'] + 20, 'y': b['y'] + 20}]); time.sleep(.05); touch('touchEnd', []); time.sleep(.4); need(not pg.evaluate("IX.open()"), f'{name}: a real tap still works')


def show(pg, case, **o):  # a crash and the panel, at once; without a place it counts as one on a crossing
    pg.evaluate("IX.fresh()"); pg.evaluate("x=>{const R=TGPRoam;IX.at0=IX.at0||R.atCrossing;R.atCrossing=x?IX.at0:()=>true}", 'x' in case); pg.evaluate("c=>IX.hit(c)", case); pg.evaluate("IX.step(3)"); pg.evaluate("o=>{Object.assign(TGPIncident.case,{by:'路人',called:11});TGPIncident.caught(o)}", o or dict(how='stayed', took=95)); time.sleep(.55)


def panel(pg, case, name, shots=False):
    now = lambda: pg.evaluate("Object.assign(IX.now(),{t:TGPRoam.time,inside:document.querySelector('#incident').contains(document.activeElement)})"); a = now(); need(a['open'] and a['mode'] == 'menu' and a['inside'], f'pause and focus {a}'); time.sleep(.4); b = now(); need((a['x'], a['z'], a['t']) == (b['x'], b['z'], b['t']), 'the world holds')
    need(pg.evaluate("TGPIncident.hit({kmh:99});TGPIncident.info.kmh") == case['kmh'], 'a hit while it is open changes nothing'); seen = []; foot = case['kind'] == 'person'
    for i in range(7):
        if i: pg.click('#incident [data-a="next"]')
        need(pg.locator('#incident [role=tab][aria-selected=true]').count() == 1 and pg.get_attribute(f'#incTab{i}', 'aria-selected') == 'true', f'page {i + 1}'); s = pg.inner_text('#incBody'); seen.append(s); o = pg.evaluate(SIDE); need(not o, f'{name} page {i + 1} fits: {o}'); need('undefined' not in s and 'NaN' not in s and 'null' not in s, f'page {i + 1} text')
        if shots: shot(pg, f'{name}_{i + 1}')
    one = re.sub(r'\s+', ' ', seen[0]); need(f"{case['kmh']} km/h" in one and f"{case['rel']} km/h" in one, 'speeds'); need(('速限 ' + str(case['limit'])) in one if case['limit'] else '這條路的速限' not in one, 'limit'); need((['紅燈', '黃燈', '綠燈'][case['light']] in one) if case['light'] is not None else not re.search('[紅黃綠]燈', one), 'light')
    need(('有踩' in one.replace('沒有踩', '')) == case['brake'] and ('自動巡航' in one) == case['auto'], 'brake and driver'); need('簡化' in one and '第93條第2項' in one, 'the notes'); need('誰報案' in one and '路人' in one, 'who called')
    for v in {30, *([case['limit']] if case['limit'] else []), *([case['kmh']] if case['kmh'] >= 3 else [])}:
        r, k = stop(v); need(f'{r + k:.1f} 公尺' in seen[1] and f'反應 {r:.1f} ＋ 煞車 {k:.1f}' in seen[1], f'stopping distance at {v}')
    need(pg.inner_text('#incTitle') == ('你的車撞到行人' if foot else '你的車和機車相撞'), 'title'); need(('對行人可能的後果' in seen[2] and '安全帽' not in seen[2] and '114 人' in seen[2]) if foot else ('對騎士可能的後果' in seen[2] and '安全帽' in seen[2]), 'page 3'); need(not foot or not any('騎士' in seen[i] for i in (0, 1, 3, 4, 5)), 'no rider where nobody rode'); need('20 秒' not in seen[3] and '等候警察 ' not in seen[3], 'no waiting time')
    need(f"後方 {50 if (case['limit'] or 0) > 50 else 30} 公尺" in seen[3] and '119' in seen[3] and '110' in seen[3] and '「有受傷者，應迅予救護，並儘速通知消防機關。」' in seen[3] and '遊戲沒有畫出救護車' in seen[3], 'what to do'); need(all(w in seen[4] for w in ['第62條', '第185條之4', '第284條', '第276條', '第93條']) and (('第103條' in seen[4] and '第44條' in seen[4]) == foot), 'laws'); need('電話' in seen[5] and '離開' in seen[5], 'questions'); n = pg.evaluate("TGPIncident.SOURCES.length"); need(n == 19 and pg.locator('#incBody a[href^="https://"]').count() == n, f'sources {n}'); need(pg.locator('#incident [data-a="next"]').is_disabled(), 'last page')


def places(pg, name):  # somebody on foot on the pavement, on the carriageway away from any crossing, and on a crossing: which rule is shown
    P = pg.evaluate("""()=>{const R=TGPRoam,c=TGP.car,o={},at=IX.at0||R.atCrossing;for(const z of R.net.zebra){if(Math.hypot(z.x-c.x,z.z-c.z)>900||!R.onRoad(z.x,z.z,1)||z.hw<4)continue;if(!o.cross)o.cross=[z.x,z.z];for(let d=20;d<70&&!o.road;d+=5){const x=z.x+z.tx*d,y=z.z+z.tz*d;if(R.onRoad(x,y,1)&&!at(x,y))o.road=[x,y]}const t=z.hw+2.5,x=z.x+z.tx*30+z.tz*t,y=z.z+z.tz*30-z.tx*t;if(!o.pave&&!R.onRoad(x,y,0)&&!R.wall(x,y,.5))o.pave=[x,y];if(o.road&&o.pave)break}return o}""")
    WORDS = dict(pave=(['第45條第1項第6款', '600 到 1,800 元', '第86條第1項第5款'], ['第103條', '第44條', '第94條']), road=(['第94條第3項', '注意車前狀況'], ['第103條', '第44條', '第45條', '第86條']), cross=(['第103條第2項', '第44條第2項', '第86條第1項第5款'], ['第45條', '第94條']))
    for k, (yes, no) in WORDS.items():
        show(pg, dict(CASES[1], kmh=30, x=P[k][0], z=P[k][1])); s = pg.inner_text('#incBody'); need(('不在車道上' in s) == (k == 'pave') and ('你的車開上了人行道或廣場' in s) == (k == 'pave') and ('沒有超過' in s) == (k != 'pave'), f'{k}: first page {s}'); shot(pg, f'{name}_{k}_1'); need(not pg.evaluate(SIDE), f'{k} fits')
        pg.click('#incTab4'); s = pg.inner_text('#incBody'); need(all(w in s for w in yes) and not any(w in s for w in no), f'{k}: law page {s}'); shot(pg, f'{name}_{k}_5'); need(not pg.evaluate(SIDE), f'{k} law fits'); pg.evaluate("TGPIncident.close()")


def keyboard(pg):
    pg.click('#incTab0'); pg.keyboard.press('ArrowRight'); need(pg.get_attribute('#incTab1', 'aria-selected') == 'true' and pg.evaluate("document.activeElement.id") == 'incTab1', 'arrow keys turn the page')
    ids = set()
    for k in ['Tab'] * 12 + ['Shift+Tab'] * 14: pg.keyboard.press(k); need(pg.evaluate("document.querySelector('#incident').contains(document.activeElement)"), 'focus stays in the panel'); ids.add(pg.evaluate("document.activeElement.dataset.a||document.activeElement.id"))
    need({'close', 'prev', 'next', 'retry', 'go', 'incBody'} <= ids, f'every control by keyboard {ids}'); pg.keyboard.down('ArrowUp'); need(not pg.evaluate("TGP.keys.ArrowUp"), 'the game does not hear the keys'); pg.keyboard.up('ArrowUp'); c = pg.evaluate("TGP.CZ.auto"); pg.keyboard.press('KeyG'); need(pg.evaluate("TGP.CZ.auto") == c, 'nor G')
    pg.keyboard.press('Escape'); a = pg.evaluate("IX.now()"); need(a['p'] == 'wait' and a['mode'] == 'race' and not a['open'], f'Escape closes {a}'); need(not pg.locator('#pause').is_visible(), 'and opens no other menu'); pg.evaluate("TGP.state.mode='menu'")


def line(pg, name, words):  # the call, on the road and in the cockpit
    for cam in (1, 0):
        pg.evaluate("()=>{TGP.state.mode='race';TGPIncident.reset()}")
        for _ in range(4):
            if pg.evaluate("document.body.classList.contains('cz-in')") == (cam == 0): break
            pg.keyboard.press('KeyC'); time.sleep(.3)
        need(pg.evaluate("document.body.classList.contains('cz-in')") == (cam == 0), 'the view'); time.sleep(1.2); pg.evaluate("()=>{TGP.state.mode='menu'}"); pg.evaluate("s=>TGPIncident.say(s,30)", words); time.sleep(.4); r = pg.evaluate(LINE); print('  ', name, 'cockpit' if cam == 0 else 'outside', r, flush=True); need(not r['o'] and r['live'] == 'polite', f"line {'in the cockpit' if cam == 0 else 'outside'} {r}"); shot(pg, f'{name}_line_{cam}')


LONG = '路人：110 嗎？羅斯福路二段、和平西路口，有汽車撞到機車騎士，有人倒在路上。'
instrument.instrument(src, dst, root)
try:
    with H.serve(dst) as url, H.chrome(headless=True) as br:
        if part in ('all', 'course', 'panel'):
            tag = 'desktop'; g = enter(br, (1440, 900)); pg = g.pg
            if part != 'panel': course(pg)
            if part != 'course':
                for n, c in enumerate(CASES): tag = f'desktop case {n}'; show(pg, c); panel(pg, c, f'desktop{n}', n < 2); keyboard(pg)
                tag = 'desktop places'; places(pg, 'desktop'); tag = 'desktop'; pg.emulate_media(reduced_motion='reduce'); show(pg, CASES[1]); need(pg.evaluate("getComputedStyle(document.querySelector('#incident')).animationName") == 'none', 'reduced motion'); pg.evaluate("TGPIncident.close()"); line(pg, 'desktop', LONG)
            errors += g.errors; g.close()
        if part in ('all', 'phone'):
            tag = 'phone'; g = enter(Phone(br), (375, 812)); pg = g.pg
            for (w, h), name in (((375, 812), 'portrait'), ((812, 375), 'landscape')):
                pg.set_viewport_size({'width': w, 'height': h}); time.sleep(.5)
                for n, c in enumerate(CASES): tag = f'{name} case {n}'; show(pg, c); panel(pg, c, f'{name}{n}', n == 1); pg.evaluate("TGPIncident.close()")
                tag = f'{name} places'; places(pg, name); tag = name; thumb(pg, name); line(pg, name, LONG)
            errors += g.errors
        tag = 'page'; need(not errors, f'errors {errors[:4]}'); print(json.dumps({'ok': not bad, 'failed': bad, 'errors': errors[:4]}, ensure_ascii=False), flush=True)
        threading.Timer(8, lambda: (instrument.remove_copy(dst, root, src), os._exit(bool(bad)))).start()  # Chrome sometimes never closes
finally: instrument.remove_copy(dst, root, src)
os._exit(bool(bad))

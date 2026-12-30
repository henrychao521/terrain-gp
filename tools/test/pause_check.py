#!/usr/bin/env python3
"""The pause while the case of an accident is open (incident.js, police.js), in the leisure mode with everything real. The way to each stage is stepped by hand, the pause itself runs in real time.

  python3 tools/test/pause_check.py [all|menus|panel|change|hang] [stage,stage|all] [shots dir|-] [phone]      exit 1 on a failure

menus   at every stage (before the call, during it, police on their way, there, the officer talking, the player searched for, the panel just closed) each way to pause: the button, Escape, the map
        menu, the list of sources, a hidden tab. For 3 s nothing may move or count: police, traffic, people, the clock of the case, the line at the bottom; nothing may open; 「繼續」 goes on at once
panel   a hidden tab, Escape and the pause button while the panel is open: one panel, no pause menu under or over it, 「繼續」 goes on
change  another district and another mode from the pause of an open case: nothing of it is left
hang    data/furniture.json never answers: people walk and nothing is left to build after the time limit
"""
import json, os, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument, police_story
STAGES = ['before', 'call', 'coming', 'there', 'talk', 'searching', 'wait']
SNAP = r"""()=>{const P=TGPPolice,R=TGPRoam,n=v=>+(+v).toFixed(4),I=TGPIncident,k=I.case,e=document.querySelector('#incSay'),l=document.querySelector('#polLine');return {time:n(R.time),t:k?n(k.t):null,talk:k?n(k.talk||0):0,took:k&&k.took,phase:I.phase,police:P.state,dist:n(P.dist||0),cops:P.cars.map(o=>[n(o.x),n(o.z),o.mode]),officers:P.officers.map(w=>[n(w.x||0),n(w.z||0),n(w.ph||0),!!w.in]),
 cars:[...R.traffic.cars,...R.traffic.rid].filter(o=>o.on).map(o=>[n(o.x),n(o.z)]),people:Object.fromEntries(ST.all().map(p=>[(window.IDS=window.IDS||new Map()).get(p)||(IDS.set(p,IDS.size+1),IDS.size),[n(p.x),n(p.z),p.pose]])),down:R.down.map(q=>[n(q.x),n(q.z),n(q.down||0)]),me:[n(TGP.car.x),n(TGP.car.z)],say:e&&!e.hidden?e.textContent:'',line:l&&!l.hidden?l.textContent:''}}"""
OPEN = "()=>['incident','pause','setup','credits'].filter(i=>{const e=document.getElementById(i);return e&&!e.hidden})"
HIDE = "h=>{Object.defineProperty(document,'hidden',{configurable:true,value:h});Object.defineProperty(document,'visibilityState',{configurable:true,value:h?'hidden':'visible'});document.dispatchEvent(new Event('visibilitychange'))}"
bad = []


def ok(what, good, info=''): print('ok  ' if good else 'FAIL', what, '' if good and not isinstance(info, str) else json.dumps(info, ensure_ascii=False)[:900], flush=True); good or bad.append(what)


def differs(a, b):  # people: those who were there both times, for the streets further off are built on during the pause
    p, q = a['people'], b['people']; return [k for k in a if k != 'people' and a[k] != b[k]] + ([f'people {n}'] if (n := sum(p[i] != q[i] for i in p if i in q)) or len(p.keys() & q.keys()) < 20 else [])


def main():
    a = sys.argv[1:] + [None] * 4; part = a[0] or 'all'; stages = STAGES if a[1] in (None, 'all') else a[1].split(','); shots = a[2] if a[2] not in (None, '-') else None; phone = 'phone' in sys.argv
    if shots: os.makedirs(shots, exist_ok=True)
    src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'pause-{os.getpid()}'); instrument.instrument(src, dst, root)
    try:
        with H.serve(dst) as url, H.chrome(headless=True) as br:
            b2 = type('Phone', (), {'new_page': lambda _, **k: br.new_page(**k, has_touch=True, is_mobile=True)})() if phone else br
            def page(hang=False):
                g = H.Game(b2, url, ['CZ', 'W', 'czAuto', 'car', 'camera', 'roamPlace'], viewport=(390, 844) if phone else (1100, 620), dpr=1)
                if hang: g.pg.route('**/data/furniture.json*', lambda r: None)
                g.open('low'); pg = g.pg; pg.click('.step[data-pane="map"]'); pg.click('#cityMode button[data-w="walk"]'); pg.click('#czFrom button[data-v="0"]'); g.start(until=('race',), timeout=120000); return g, pg
            shot = lambda pg, n: shots and pg.screenshot(path=f'{shots}/{n}.jpg', type='jpeg', quality=85)

            def reach(pg, stage):  # hand-stepped to a stage; false if it does not come
                pg.evaluate("()=>{TGP.state.mode='race';for(const i of ['pause','setup','credits'])document.getElementById(i).hidden=true;if(TGPIncident.phase==='panel')TGPIncident.close();TGP.setupGrid();TGP.czAuto(false,true);TGP.state.mode='menu';ST.EV.length=0;ST.LOG.length=0}"); pg.evaluate("()=>ST.run(3)")
                w = pg.evaluate("()=>ST.hit('person')")
                if w: return w
                if stage == 'before': pg.evaluate("()=>ST.run(1.2)"); return ''
                if stage == 'searching':
                    pg.evaluate("()=>{ST.w=ST.way()(35,22,4)}"); r = pg.evaluate("()=>ST.run(80,()=>TGPPolice.state==='searching'&&TGPIncident.left,ST.w)"); pg.evaluate("()=>ST.run(8,null,ST.w)"); return '' if r[1] == 'searching' else str(r)
                until = {'call': 'TGPIncident.case.caller&&TGPIncident.case.talk>1', 'coming': "TGPPolice.state==='coming'", 'there': "TGPPolice.state==='there'&&TGPPolice.officers.some(w=>!w.in)", 'talk': 'TGPPolice.officers.some(w=>w.talk)', 'wait': "TGPIncident.phase==='panel'"}[stage]
                pg.evaluate(f"()=>ST.run(400,()=>{until})"); good = pg.evaluate(f"()=>!!({until})")
                if good and stage == 'wait': time.sleep(.8); pg.click('#incident [data-a="go"]'); time.sleep(.3); return '' if pg.evaluate("TGPIncident.phase") == 'wait' else 'not closed'
                return '' if good else str(pg.evaluate("()=>ST.LOG.slice(-4)"))

            def pause(pg, how):
                # in one go with the look whether the panel is already there: at the stage 'talk' it opens a moment later. False if it is
                do = {'button': "document.querySelector('#menuBtn').click()", 'Escape': "document.body.dispatchEvent(new KeyboardEvent('keydown',{code:'Escape',key:'Escape',bubbles:true}))", 'map menu': "(document.querySelector('#menuBtn').click(),document.querySelector('#pSetup').click())", 'sources': "document.querySelector('#hudCredit button').click()", 'hidden tab': f"({HIDE})(true)"}[how]
                return pg.evaluate("()=>{if(TGPIncident.phase==='panel')return false;" + do + ";return true}")

            if part in ('all', 'menus'):
                g, pg = page(); g.settle(3); pg.evaluate("()=>{TGP.state.mode='menu'}"); pg.evaluate(police_story.LIB)
                for stage in stages:
                    w = reach(pg, stage); ok(f'{stage}: reached', not w, w)
                    if w: continue
                    for how in ('button', 'Escape', 'map menu', 'sources', 'hidden tab'):
                        if phone and how == 'Escape': continue
                        for _ in range(3):
                            if pg.evaluate("TGPIncident.phase") != ('wait' if stage == 'wait' else 'scene'): reach(pg, stage)  # the panel came, or the car drove on, in the second between two pauses
                            pg.evaluate("()=>{TGP.state.mode='race'}"); time.sleep(.15)
                            if pause(pg, how): break
                        else: ok(f'{stage}, {how}: paused before the panel', False); continue
                        time.sleep(.2); A = pg.evaluate(SNAP); m = pg.evaluate(OPEN); time.sleep(3); B = pg.evaluate(SNAP); d = differs(A, B); n = f'{stage}, {how}'
                        ok(f'{n}: everything stands for 3 s', not d and A['me'] == B['me'], {k: [A[k], B[k]] if k in A and k not in ('cops', 'officers', 'cars') else 'moved' for k in d}); want = {'map menu': ['setup'], 'sources': ['pause', 'credits']}.get(how, ['pause']); m2 = pg.evaluate(OPEN); ok(f'{n}: only the menu is open', m == want == m2, [m, m2])
                        if how == 'button': shot(pg, f'{stage}_pause')
                        r = pg.evaluate("()=>TGPIncident.phase==='scene'?TGPIncident.caught({how:'stayed',took:1}):null") if how == 'button' and stage == 'coming' else None  # even an officer who came at this moment
                        if r is not None: ok(f'{n}: an officer who came now would wait', pg.evaluate(OPEN) == want); pg.evaluate("()=>{TGPIncident.case.late=null}")
                        if how == 'hidden tab': pg.evaluate(HIDE, False); time.sleep(.2); ok(f'{n}: still the pause on coming back', pg.evaluate(OPEN) == ['pause'])
                        if how == 'sources': pg.click('#credClose')
                        pg.click('#btnResume' if how == 'map menu' else '#pResume'); time.sleep(.7); C = pg.evaluate(SNAP); s = pg.evaluate("()=>TGP.state.mode"); o = pg.evaluate(OPEN); ok(f'{n}: 「繼續」 goes on', s == ('menu' if o == ['incident'] else 'race') and o in ([], ['incident']) and (C['time'] > B['time'] + .2 or o == ['incident']), [s, o, B['time'], C['time']])
                        pg.evaluate("()=>{if(TGPIncident.phase!=='panel')TGP.state.mode='menu'}")
                ok('menus: no errors', not g.errors, g.errors[:3]); g.close()
            if part in ('all', 'panel'):
                g, pg = page(); g.settle(3); pg.evaluate("()=>{TGP.state.mode='menu'}"); pg.evaluate(police_story.LIB); w = pg.evaluate("()=>ST.hit('person')") or pg.evaluate("()=>ST.run(400).then(r=>r[0]==='panel'?'':r.join())"); ok('panel: opens by itself', not w, w); time.sleep(.7)
                for what, f in (('hidden tab', lambda: (pg.evaluate(HIDE, True), time.sleep(1), pg.evaluate(HIDE, False))), ('pause button by script', lambda: pg.evaluate("()=>document.querySelector('#menuBtn').click()"))):
                    A = pg.evaluate(SNAP); f(); time.sleep(1); B = pg.evaluate(SNAP); ok(f'panel, {what}: the panel alone, everything stands', pg.evaluate(OPEN) == ['incident'] and not differs(A, B), [pg.evaluate(OPEN), differs(A, B)])
                pg.click('#incident [data-a="go"]'); time.sleep(.6); ok('panel: 「繼續」 goes on', pg.evaluate(OPEN) == [] and pg.evaluate("TGP.state.mode") == 'race', pg.evaluate(OPEN)); pg.click('#menuBtn'); time.sleep(.3); pg.click('#pResume'); time.sleep(.3); ok('panel: and the pause works afterwards', pg.evaluate("TGP.state.mode") == 'race'); ok('panel: no errors', not g.errors, g.errors[:3]); g.close()
            if part in ('all', 'change'):
                g, pg = page(); g.settle(3); LEFT = "()=>[TGPIncident.phase,TGPPolice.state,!!document.querySelector('#incSay:not([hidden])'),!!document.querySelector('#polLine:not([hidden])'),TGPRoam.down.length,TGPPolice.officers.filter(w=>!w.in).length]"
                for n, stage in enumerate(('call', 'talk', 'searching')):
                    pg.evaluate("()=>{TGP.state.mode='menu'}"); pg.evaluate(police_story.LIB); w = reach(pg, stage); ok(f'change, {stage}: reached', not w, w); pg.evaluate("()=>{TGP.state.mode='race'}"); time.sleep(.1); pg.click('#menuBtn'); pg.click('#pSetup'); time.sleep(.3); A = pg.evaluate(SNAP); pg.click('.step[data-pane="map"]'); pg.click(f'#czFrom button[data-v="{n % 2 + 1}"]'); time.sleep(1.5); B = pg.evaluate(SNAP); ok(f'change, {stage}: stands while the district is chosen', not differs(A, B), differs(A, B))
                    g.start(until=('race',), timeout=120000); time.sleep(4); r = pg.evaluate(LEFT); ok(f'change, {stage}: a new district, nothing left', r[:4] == ['', '', False, False] and r[4] == 0 and r[5] == 0 and pg.evaluate(OPEN) == [], r); g.settle(3)
                pg.evaluate("()=>{TGP.state.mode='menu'}"); pg.evaluate(police_story.LIB); w = reach(pg, 'coming'); pg.evaluate("()=>{TGP.state.mode='race'}"); time.sleep(.1); pg.click('#menuBtn'); pg.click('#pSetup'); g.race_mode('solo'); time.sleep(.5); g.taipei(0); time.sleep(.5); g.start(timeout=120000); time.sleep(5); r = pg.evaluate("()=>[TGPIncident.phase,TGPPolice.state,!!document.querySelector('#incSay:not([hidden])'),!!document.querySelector('#polLine:not([hidden])'),!!TGP.W.roam]"); ok('change: a circuit instead', not w and r == ['', '', False, False, False], [w, r]); ok('change: no errors', not g.errors, g.errors[:3]); g.close()
            if part in ('all', 'hang'):
                g, pg = page(True); t = time.time(); r = None
                while time.time() - t < 70:
                    r = pg.evaluate("()=>[(TGP.W.later||[]).length,TGPLife.state?TGPLife.state.people.length+(TGPLife.state.extra||[]).length:0,TGPFurniture.load.done]")
                    if not r[0] and r[1] > 20: break
                    time.sleep(1)
                print('   people and nothing left to build after', round(time.time() - t), 's', r, flush=True); ok('hang: people without furniture.json', not r[0] and r[1] > 20, r); e = [x for x in g.errors if 'furniture' not in x]; ok('hang: no errors', not e, e[:3]); g.close()
    except BaseException as e: traceback.print_exc(); bad.append(str(e)[:200])
    print('ALL PASS' if not bad else f'{len(bad)} FAILED: {bad}', flush=True); instrument.remove_copy(dst, root, src); os._exit(bool(bad))


if __name__ == '__main__': main()

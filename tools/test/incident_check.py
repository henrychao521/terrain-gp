#!/usr/bin/env python3
"""What the player sees after a crash with a rider (incident.js), in the walking mode: calls TGPIncident.hit the way roam.js does and checks
the panel, its numbers, the pause, the keyboard, both buttons, waiting at the scene and driving off. Needs no rider in the traffic.

  python3 tools/test/incident_check.py [all|desktop|phone] [shots_dir|-]      exit 1 on a failure
"""
import json, math, os, re, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument
part = sys.argv[1] if len(sys.argv) > 1 else 'all'; D = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != '-' else None
src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'incident-{os.getpid()}')
bad, errors, tag = [], [], ''
CASES = [dict(kmh=30, rel=22, limit=50, light=None, brake=True, auto=True), dict(kmh=50, rel=50, limit=50, light=0, brake=False, auto=False), dict(kmh=70, rel=41, limit=60, light=2, brake=True, auto=False), dict(kmh=0, rel=18, limit=None, light=1, brake=True, auto=False)]
SIDE = """()=>{const o=[],d=document.documentElement;if(d.scrollWidth>innerWidth)o.push('page');for(const s of ['#incident','#incident .card','#incident header','#incident .tabs','#incBody','#incident footer']){const e=document.querySelector(s);if(e.scrollWidth>e.clientWidth+1)o.push(s);}
  const c=document.querySelector('#incident .card').getBoundingClientRect();if(c.left<0||c.right>innerWidth||c.top<0||c.bottom>innerHeight)o.push('card outside');for(const e of document.querySelectorAll('#incident footer button,#incident header button')){const r=e.getBoundingClientRect();if(r.right>c.right||r.left<c.left||r.bottom>c.bottom+1||r.height<38||r.width<34)o.push('button '+e.textContent.trim()+' '+[r.width|0,r.height|0]);if(e.scrollWidth>e.clientWidth+1)o.push('text cut '+e.textContent.trim());}return o}"""
NOW = "()=>({p:TGPIncident.phase,active:TGPIncident.active,left:TGPIncident.left,mode:TGP.state.mode,auto:TGP.CZ.auto,x:TGP.car.x,z:TGP.car.z,v:Math.hypot(TGP.car.vx,TGP.car.vy),t:TGPRoam.time,inside:document.querySelector('#incident')?.contains(document.activeElement)})"


def need(ok, what):
    if not ok: bad.append(f'{tag}: {what}'); print('  FAILED', tag, what, flush=True)


def stop(v): return round(v / 3.6 * 1.5, 1), round((v / 3.6) ** 2 / 14, 1)  # the same sum as the panel's, worked out here


class Phone:  # a browser whose pages have a touch screen
    def __init__(self, b): self.b = b
    def new_page(self, **k): return self.b.new_page(**k, has_touch=True, is_mobile=True)


def enter(br, vp):
    g = H.Game(br, url, [], viewport=vp, dpr=1); g.open('mid'); pg = g.pg
    pg.click('.step[data-pane="map"]'); pg.click('#cityMode button[data-w="walk"]'); pg.click('#czFrom button[data-v="0"]'); g.start(until=('race',), timeout=120000); time.sleep(3)
    need(pg.evaluate('TGP.W.roam && !!window.TGPIncident'), 'walking mode'); return g


def shot(pg, name):
    if D: os.makedirs(D, exist_ok=True); pg.screenshot(path=f'{D}/{name}.jpg', type='jpeg', quality=88)


def way(pg, m=62):  # let the cruise driver make some way first
    pg.evaluate("()=>{if(!TGP.CZ.auto)TGP.czAuto(true,true)}")
    for _ in range(480):
        if pg.evaluate("()=>{const b=TGPIncident.before();return !!b&&b.d}") >= m and pg.evaluate("TGP.car.vx") > 5: return
        time.sleep(.25)
    need(False, f'no {m} m of driving within 120 s')


def crash(pg, case, wait=True):
    t = time.time(); pg.evaluate("o=>TGPIncident.hit(Object.assign({kind:'scooter',x:TGP.car.x,z:TGP.car.z},o))", case); a = pg.evaluate(NOW); need(a['active'] and a['p'] == 'hit' and a['mode'] == 'race', 'the world goes on after the hit'); time.sleep(.5); need(not pg.evaluate("TGP.CZ.auto"), 'cruise off')
    if wait: pg.wait_for_function("TGPIncident.phase==='panel'", timeout=15000); need(1.7 < time.time() - t < 5, f'panel after {time.time() - t:.1f} s')


def panel(pg, case, name, shots=False):
    a = pg.evaluate(NOW); need(a['active'] and a['mode'] == 'menu' and a['inside'], f'pause and focus {a}'); time.sleep(.5); b = pg.evaluate(NOW); need((a['x'], a['z'], a['t']) == (b['x'], b['z'], b['t']), 'the world holds')
    need(pg.evaluate("TGPIncident.hit({kmh:99});TGPIncident.info.kmh") == case['kmh'], 'a second hit does not replace the first'); seen = []
    for i in range(7):
        if i: pg.click('#incident [data-a="next"]')
        need(pg.locator('#incident [role=tab][aria-selected=true]').count() == 1 and pg.get_attribute(f'#incTab{i}', 'aria-selected') == 'true', f'page {i + 1}'); s = pg.inner_text('#incBody'); seen.append(s); o = pg.evaluate(SIDE); need(not o, f'{name} page {i + 1} fits: {o}')
        if shots: shot(pg, f'{name}_{i + 1}')
    one = re.sub(r'\s+', ' ', seen[0]); need(f"{case['kmh']} km/h" in one and f"{case['rel']} km/h" in one, 'speeds'); need(('速限 ' + str(case['limit'])) in one if case['limit'] else '這條路的速限' not in one, 'limit'); need(('號誌' in one) == (case['light'] is not None) and (case['light'] is None or ['紅燈', '黃燈', '綠燈'][case['light']] in one), 'light')
    need(('有踩' in one.replace('沒有踩', '')) == case['brake'] and ('自動巡航' in one) == case['auto'], 'brake and driver'); need('簡化' in one, 'says that the physics is simplified')
    for v in {30, *([case['limit']] if case['limit'] else []), *([case['kmh']] if case['kmh'] >= 3 else [])}:
        r, k = stop(v); need(f'{r + k:.1f} 公尺' in seen[1] and f'反應 {r:.1f} ＋ 煞車 {k:.1f}' in seen[1], f'stopping distance at {v}')
    need(f"後方 {50 if (case['limit'] or 0) > 50 else 30} 公尺" in seen[3] and '119' in seen[3] and '110' in seen[3], 'what to do'); need(all(w in seen[4] for w in ['第62條', '第185條之4', '第284條', '第276條', '第93條']), 'laws'); need(pg.locator('#incBody a[href^="https://"]').count() == 14, 'sources'); need(pg.locator('#incident [data-a="next"]').is_disabled(), 'last page')


def keyboard(pg):
    pg.click('#incTab0'); pg.keyboard.press('ArrowRight'); need(pg.get_attribute('#incTab1', 'aria-selected') == 'true' and pg.evaluate("document.activeElement.id") == 'incTab1', 'arrow keys turn the page')
    ids = set()
    for k in ['Tab'] * 12 + ['Shift+Tab'] * 14: pg.keyboard.press(k); need(pg.evaluate(NOW)['inside'], 'focus stays in the panel'); ids.add(pg.evaluate("document.activeElement.dataset.a||document.activeElement.id"))
    need({'close', 'prev', 'next', 'retry', 'go', 'incBody'} <= ids, f'every control by keyboard {ids}'); pg.keyboard.down('ArrowUp'); need(not pg.evaluate("TGP.keys.ArrowUp"), 'the game does not hear the keys'); pg.keyboard.up('ArrowUp'); c = pg.evaluate("TGP.CZ.auto"); pg.keyboard.press('KeyG'); need(pg.evaluate("TGP.CZ.auto") == c, 'nor G')
    pg.keyboard.press('Escape'); time.sleep(.3); a = pg.evaluate(NOW); need(a['p'] == 'wait' and a['mode'] == 'race' and not a['active'] and not pg.locator('#incident').is_visible(), 'Escape closes'); need(not pg.locator('#pause').is_visible(), 'and opens no other menu')


def again(pg):  # 回到撞擊前再試一次
    way(pg); crash(pg, CASES[1]); b = pg.evaluate("TGPIncident.before()"); i = pg.evaluate("TGPIncident.info"); pg.click('#incident [data-a="retry"]'); time.sleep(.4); a = pg.evaluate(NOW)
    print('   back', round(b['d'], 1), 'm of driving,', round(math.hypot(a['x'] - i['x'], a['z'] - i['z']), 1), 'm away', flush=True); need(58 <= b['d'] <= 84 and math.hypot(a['x'] - b['x'], a['z'] - b['z']) < 2, f'back on the way {b}'); need(a['mode'] == 'race' and a['p'] == '' and a['v'] < .5 and not a['auto'], f'standing and ready {a}'); need(pg.evaluate("TGPRoam.onRoad(TGP.car.x,TGP.car.z)"), 'on the road'); shot(pg, 'retry')
    pg.evaluate("window.__p=[TGP.car.x,TGP.car.z];TGP.czAuto(true,true)"); pg.wait_for_function("Math.hypot(TGP.car.x-__p[0],TGP.car.z-__p[1])>5", timeout=60000)


def leave(pg, name='left', turned=None):  # 繼續, and off
    way(pg, 20); crash(pg, CASES[2]); pg.click('#incident [data-a="go"]'); time.sleep(2); a = pg.evaluate(NOW); time.sleep(1.5); b = pg.evaluate(NOW); need(b['p'] == 'wait' and math.hypot(a['x'] - b['x'], a['z'] - b['z']) < .5, 'stands until the player drives on')
    pg.evaluate("TGP.czAuto(true,true)")
    try: pg.wait_for_function("TGPIncident.left", timeout=120000)
    except Exception: need(False, 'left the scene')
    need(pg.locator('#incNote').is_visible() and '肇事逃逸' in pg.inner_text('#incNote') and pg.evaluate(NOW)['mode'] == 'race', 'notice'); shot(pg, name)
    if turned: # the same notice with the phone held the other way
        r = pg.evaluate("()=>{const a=document.querySelector('#incNote').getBoundingClientRect();return ['#czPanel','#mapBox','#menuBtn'].filter(s=>{const b=document.querySelector(s).getBoundingClientRect();return b.width&&a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom})}"); need(not r, f'notice over {r}'); pg.set_viewport_size({'width': turned[0], 'height': turned[1]}); time.sleep(.5); need(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'notice fits'); shot(pg, name + '_turned')
    pg.click('#incNote button'); need(not pg.locator('#incNote').is_visible(), 'notice closes'); time.sleep(3); need(not pg.locator('#incNote').is_visible(), 'only once')


def stay(pg):  # 繼續, and wait for the police
    way(pg, 20); crash(pg, CASES[0]); pg.click('#incident [data-a="go"]'); pg.wait_for_function("TGPIncident.phase===''", timeout=60000); need(not pg.evaluate("TGPIncident.left") and '已等候警察處理' in pg.inner_text('#banner'), 'waited'); shot(pg, 'waited')
    pg.evaluate("TGP.czAuto(true,true)"); x = pg.evaluate(NOW)
    for _ in range(240):
        a = pg.evaluate(NOW)
        if math.hypot(a['x'] - x['x'], a['z'] - x['z']) > 60: break
        time.sleep(.25)
    need(not pg.evaluate("TGPIncident.left") and not pg.locator('#incNote').is_visible(), 'no notice after waiting')


instrument.instrument(src, dst, root)
try:
    with H.serve(dst) as url, H.chrome(headless=True) as br:
        if part in ('all', 'desktop'):
            tag = 'desktop'; g = enter(br, (1440, 900)); pg = g.pg; again(pg)
            for n, c in enumerate(CASES): tag = f'desktop case {n}'; crash(pg, c); panel(pg, c, f'desktop{n}', n == 1); keyboard(pg); pg.evaluate("TGPIncident.reset()")
            tag = 'desktop'; pg.emulate_media(reduced_motion='reduce'); crash(pg, CASES[1]); need(pg.evaluate("getComputedStyle(document.querySelector('#incident')).animationName") == 'none', 'reduced motion'); pg.evaluate("TGPIncident.close();TGPIncident.reset()"); leave(pg); stay(pg)
            crash(pg, CASES[1], False); pg.keyboard.press('Escape'); time.sleep(.3); need(pg.locator('#pause').is_visible(), 'the pause works in the first 2 s'); time.sleep(3); need(pg.evaluate("TGPIncident.phase") == 'hit', 'and stops the clock'); pg.click('#pRestart'); time.sleep(3); need(pg.evaluate("TGPIncident.phase") == '' and pg.evaluate("TGP.state.mode") == 'race', 'a new start forgets the crash'); errors += g.errors; g.close()
        if part in ('all', 'phone'):
            tag = 'phone'; g = enter(Phone(br), (375, 812)); pg = g.pg
            for (w, h), name in (((375, 812), 'portrait'), ((812, 375), 'landscape')):
                pg.set_viewport_size({'width': w, 'height': h}); time.sleep(.5)
                for n, c in enumerate(CASES): tag = f'{name} case {n}'; crash(pg, c); panel(pg, c, f'{name}{n}', n == 2); pg.evaluate("TGPIncident.close()"); pg.evaluate("TGPIncident.reset()")
            tag = 'automatic throttle'; pg.evaluate("()=>{const e=document.querySelector('#autogas');e.checked=true;e.dispatchEvent(new Event('input',{bubbles:true}))}"); leave(pg, 'phone_left', (375, 812)); crash(pg, CASES[1]); pg.click('#incident [data-a="close"]'); time.sleep(.4); a = pg.evaluate(NOW); need(a['p'] == 'wait' and a['mode'] == 'race', 'the cross closes'); shot(pg, 'closed_portrait'); errors += g.errors
        tag = 'page'; need(not errors, f'errors {errors[:4]}'); print(json.dumps({'ok': not bad, 'failed': bad, 'errors': errors[:4]}, ensure_ascii=False), flush=True)
        threading.Timer(8, lambda: (instrument.remove_copy(dst, root, src), os._exit(bool(bad)))).start()  # Chrome sometimes never closes
finally: instrument.remove_copy(dst, root, src)
os._exit(bool(bad))

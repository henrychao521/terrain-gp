#!/usr/bin/env python3
"""People beside the circuit in a race without the boundary: the car can get to them, and must never drive through them.

  python3 tools/test/race_people_check.py [preset 0|1|2] [people] [--phone] [--shots DIR]      exit 1 on a failure

through  the car comes along the pavement at 50 km/h (every third time 20) at one person after the other, in real time: they step aside or fall, nobody's middle is ever inside the outline of the car while they stand
stop     after a fall the car brakes to a stop whatever the player holds down, somebody telephones, the panel opens; no police, no row for a speed limit
again    重新起跑 starts the race anew with everybody back on their feet; 回到選單 opens the menu
walls    with the boundary switched on (the default) the car cannot get to them, and none of this is set up; where the boundary has a gap it is, and nobody is driven through
A version without the check of people (before 2026-12-30) is measured as well and fails "through".
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument
RUN = r"""async ([n, seed]) => { const T = TGP, c = T.car, W = T.W, L = TGPLife, frame = () => new Promise(r => requestAnimationFrame(r)), out = { tried: 0, down: 0, aside: 0, pushed: 0, missed: 0, through: [], bodies: [] };
 const all = L.state.people.filter(p => p.x !== undefined && Number.isFinite(p.x)); const near = (x, z) => { let b = 0, d = 1e9; for (let i = 0; i < W.n; i++) { const q = (W.x[i] - x) ** 2 + (W.z[i] - z) ** 2; if (q < d) { d = q; b = i; } } return b; };
 for (let k = 0; k < all.length && out.tried < n; k++) { const p = all[(k * 37 + seed) % all.length]; if (p.gone || p.down) continue; const i = near(p.x, p.z), sg = k % 2 ? 1 : -1, tx = -W.lz[i] * sg, tz = W.lx[i] * sg, kmh = out.tried % 3 === 2 ? 20 : 50, v = kmh / 3.6; const back = 5 + v * 0.7;
  if (window.TGPIncident) TGPIncident.reset(); T.state.mode = 'race'; const x0 = p.x, z0 = p.z; Object.assign(c, { x: p.x - tx * back, z: p.z - tz * back, psi: Math.atan2(-tz, tx), vx: v, vy: 0, r: 0, gear: 2, delta: 0 }); c.y = L.state.c.H(c.x, c.z) + 0.05; let deep = -9, met = false; const t0 = performance.now(); let was = -1, push = false;
  while (performance.now() - t0 < (back + 9) / v * 1000 + 300) { await frame(); if (T.state.mode !== 'race') break; const cp = Math.cos(c.psi), sn = Math.sin(c.psi), dx = p.x - c.x, dz = p.z - c.z, f = dx * cp - dz * sn, s = dx * sn + dz * cp; if (!p.down) { deep = Math.max(deep, Math.min(2.35 - Math.abs(f), 0.9 - Math.abs(s))); if (p.act === 'stumble') push = true; } if (p.down) { was = p.down; break; } if (f < -4) { met = true; break; } }
  if (out.tried < 3) out.bodies.push({ deep: +deep.toFixed(2), act: p.act, down: p.down, phase: window.TGPIncident ? TGPIncident.phase : '', mode: T.state.mode, d: +Math.hypot(p.x - c.x, p.z - c.z).toFixed(1), v: +Math.hypot(c.vx, c.vy).toFixed(1), t: Math.round(performance.now() - t0), close: (L.close || []).length }); out.tried++; if (deep > 0.15) out.through.push([Math.round(x0), Math.round(z0), +deep.toFixed(2), kmh]); if (p.down) out.down++; else if (push) out.pushed++; else if (Math.hypot(p.x - x0, p.z - z0) > 0.25 && p.act) out.aside++; else out.missed++; }
 if (window.TGPIncident) TGPIncident.reset(); return out; }"""
FALL = r"""async () => { const T = TGP, c = T.car, W = T.W, L = TGPLife, frame = () => new Promise(r => requestAnimationFrame(r)); let n = 0; for (const p of L.state.people) { if (p.x === undefined || p.gone || p.down) continue; if (++n > 12) break; let b = 0, d = 1e9; for (let i = 0; i < W.n; i++) { const q = (W.x[i] - p.x) ** 2 + (W.z[i] - p.z) ** 2; if (q < d) { d = q; b = i; } } const tx = -W.lz[b], tz = W.lx[b];
  TGPIncident.reset(); T.state.mode = 'race'; Object.assign(c, { x: p.x - tx * 6, z: p.z - tz * 6, psi: Math.atan2(-tz, tx), vx: 14, vy: 0, r: 0, gear: 2 }); c.y = L.state.c.H(c.x, c.z) + 0.05; const t0 = performance.now(); while (performance.now() - t0 < 1500 && TGPIncident.phase !== 'scene') await frame(); if (TGPIncident.phase === 'scene') { window.HP = p; return { x: p.x, z: p.z, info: TGPIncident.info }; } } return null; }"""

GAP = r"""async () => { const T = TGP, c = T.car, W = T.W, L = TGPLife, frame = () => new Promise(r => requestAnimationFrame(r)), out = { reachable: 0, down: 0, aside: 0, stopped: 0, past: 0, through: [] }, gaps = []; for (let k = 0; k < W.n; k++) if (!isFinite(W.wallL[k]) || !isFinite(W.wallR[k])) gaps.push(k);
 for (const p of L.state.people) { if (p.x === undefined || p.gone || p.down) continue; const by = gaps.filter(k => Math.hypot(W.x[k] - p.x, W.z[k] - p.z) < 45); if (!by.length) continue; let way = null; for (let k = Math.max(0, by[0] - 15); k < Math.min(W.n, by[by.length - 1] + 15) && !way; k++) { const d = Math.hypot(W.x[k] - p.x, W.z[k] - p.z); if (d > 45 || d < 8) continue; for (let f = 0; f < 1; f += 0.02) { const x = W.x[k] + (p.x - W.x[k]) * f, z = W.z[k] + (p.z - W.z[k]) * f; let b = 0, e = 1e9; for (let i = Math.max(0, k - 40); i < Math.min(W.n, k + 40); i++) { const q = (W.x[i] - x) ** 2 + (W.z[i] - z) ** 2; if (q < e) { e = q; b = i; } } const lat = (x - W.x[b]) * W.lx[b] + (z - W.z[b]) * W.lz[b], w = lat > 0 ? W.wallL : W.wallR, h = lat > 0 ? W.hwL : W.hwR; if (Math.abs(lat) > h[b] + 0.3) { let open = true; for (let j = -2; j <= 2; j++) if (isFinite(w[(b + j + W.n) % W.n])) open = false; if (open) way = [W.x[k], W.z[k], d]; break; } } }
  if (!way || out.reachable >= 5) continue; out.reachable++; const x0 = p.x, z0 = p.z, tx = (p.x - way[0]) / way[2], tz = (p.z - way[1]) / way[2]; TGPIncident.reset(); T.state.mode = 'race'; Object.assign(c, { x: way[0], z: way[1], psi: Math.atan2(-tz, tx), vx: 14, vy: 0, r: 0, gear: 2, delta: 0 }); let deep = -9; const t0 = performance.now(); while (performance.now() - t0 < 5000) { await frame(); const cp = Math.cos(c.psi), sn = Math.sin(c.psi), dx = p.x - c.x, dz = p.z - c.z, f = dx * cp - dz * sn, s = dx * sn + dz * cp; if (p.down || f < -4 || Math.hypot(c.vx, c.vy) < 0.3) break; deep = Math.max(deep, Math.min(2.35 - Math.abs(f), 0.9 - Math.abs(s))); }
  if (deep > 0.15) out.through.push([Math.round(x0), Math.round(z0), +deep.toFixed(2)]); if (p.down) out.down++; else if (Math.hypot(p.x - x0, p.z - z0) > 0.25) out.aside++; else if (Math.hypot(c.vx, c.vy) < 0.3) out.stopped++; else out.past++; }
 TGPIncident.reset(); return out; }"""


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; preset = int(a[0]) if a else 0; n = int(a[1]) if len(a) > 1 else 30; phone = '--phone' in sys.argv; shots = sys.argv[sys.argv.index('--shots') + 1] if '--shots' in sys.argv else None
    if shots and shots in a: a.remove(shots)
    src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'racefolk-{os.getpid()}'); instrument.instrument(src, dst, root); bad = []
    def say(ok, name, v=''):
        print('ok  ' if ok else 'FAIL', name, json.dumps(v, ensure_ascii=False), flush=True)
        if not ok: bad.append(name)
    def shot(g, name):
        g.pg.wait_for_timeout(400) if name.endswith('panel') else None
        if shots: os.makedirs(shots, exist_ok=True); g.pg.screenshot(path=os.path.join(shots, name + '.jpg'), type='jpeg', quality=88)
    try:
        with H.serve(dst) as url, H.chrome(headless=True) as br:
            g = H.Game(br, url, ['W', 'car', 'state', 'setup'], viewport=(844, 390) if phone else (1100, 620), dpr=1); g.open('low' if phone else 'mid'); pg = g.pg; g.taipei(preset); pg.evaluate("()=>{const w=document.querySelector('#walls');w.checked=false;w.dispatchEvent(new Event('input',{bubbles:true}))}"); g.start(until=('lights', 'race', 'preview')); (g.settle() if hasattr(g, 'settle') else pg.wait_for_timeout(15000)); [b.click() for b in pg.query_selector_all('button') if '跳過' in (b.text_content() or '') and b.is_visible()]; pg.wait_for_function("TGP.state.mode==='race'", timeout=60000); pg.wait_for_timeout(500)
            r = pg.evaluate(RUN, [n, preset * 5]); say(r['tried'] >= min(n, 10) and not r['through'] and r['down'] + r['aside'] + r['pushed'] > r['tried'] * .6, 'through', r)
            say(not g.errors, 'no errors so far', g.errors[:2])
            if pg.evaluate("!!TGP.W.folk") and not g.errors:
                f = pg.evaluate(FALL); say(bool(f) and f['info']['race'] and f['info']['kind'] == 'person' and not f['info']['limit'], 'fall', f)
                pg.keyboard.down('ArrowUp'); t0 = time.time(); stop = None; shot(g, f'race{preset}_fall')
                while time.time() - t0 < 45 and pg.evaluate("TGPIncident.phase") != 'panel':
                    if stop is None and pg.evaluate("Math.hypot(TGP.car.vx,TGP.car.vy)<0.3"): stop = round(time.time() - t0, 1); shot(g, f'race{preset}_stop')
                    time.sleep(.1)
                pg.keyboard.up('ArrowUp'); s = pg.evaluate("({phase:TGPIncident.phase,by:TGPIncident.case&&TGPIncident.case.by,police:TGPPolice.state,moved:Math.hypot(TGP.car.x-TGPIncident.info.x,TGP.car.z-TGPIncident.info.z),text:document.querySelector('#incBody').innerText,btn:[...document.querySelectorAll('#incident footer button')].filter(b=>b.offsetParent).map(b=>b.textContent)})"); shot(g, f'race{preset}_panel')
                say(s['phase'] == 'panel' and stop is not None and not s['police'] and '速限' not in s['text'].split('遊戲的物理')[0] and '賽車模式' in s['text'], 'stop', {**s, 'stopped after s': stop, 'panel after s': round(time.time() - t0, 1), 'text': s['text'][:160]})
                pg.wait_for_timeout(700); pg.click('#incident [data-a="go"]'); pg.wait_for_timeout(400); m = pg.evaluate("({mode:TGP.state.mode,pause:!document.querySelector('#pause').hidden,phase:TGPIncident.phase,up:!HP.down&&!HP.gone})"); say(m['mode'] == 'menu' and m['pause'] and m['phase'] == '' and m['up'], 'to the menu', m)
                pg.click('#pResume'); f = pg.evaluate(FALL); pg.wait_for_function("TGPIncident.phase==='panel'", timeout=60000); pg.wait_for_timeout(700); pg.click('#incident [data-a="retry"]'); pg.wait_for_timeout(900); m = pg.evaluate("({mode:TGP.state.mode,phase:TGPIncident.phase,up:!HP.down&&!HP.gone,lap:TGP.state.lap,v:Math.hypot(TGP.car.vx,TGP.car.vy)})"); say(m['mode'] in ('lights', 'race', 'preview') and m['phase'] == '' and m['up'] and m['v'] < 1, 'again', m)
                pg.evaluate("()=>{const w=document.querySelector('#walls');w.checked=true;w.dispatchEvent(new Event('input',{bubbles:true}))}"); pg.evaluate("document.querySelector('#pRestart').click()"); pg.wait_for_function("TGP.setup.walls&&TGP.W.folk!==undefined&&isFinite(TGP.W.wallL[0])&&!TGP.W.later.length", timeout=90000); pg.wait_for_timeout(1500); w = pg.evaluate("({folk:TGP.W.folk,gap:[TGP.W.wallL,TGP.W.wallR].some(a=>a.some(v=>!isFinite(v)))})"); r = pg.evaluate(GAP) if w['folk'] else {'through': []}; say(w['folk'] == w['gap'] and not r['through'], 'walls', {**w, **r})
            say(not g.errors, 'no errors in the page', g.errors[:4])
    finally: instrument.remove_copy(dst, root, src)
    print('ALL PASS' if not bad else f'{len(bad)} FAILED: {bad}', flush=True); os._exit(bool(bad))
main()

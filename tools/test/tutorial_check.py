#!/usr/bin/env python3
"""The first lesson as a newcomer drives it: real time, keys only.

  python3 tools/test/tutorial_check.py [runs]      exit 1 on a failure

gas    only the gas is held, as the first card says: the lesson must come to the next card, and once the car stands against the edge the card must name the reset; R then frees it
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument
LOOK = "()=>({step:document.querySelector('#tutNo').textContent,title:document.querySelector('#tutTitle').textContent,note:document.querySelector('#tutNote').textContent,mode:TGP.state.mode,kmh:Math.round(Math.hypot(TGP.car.vx,TGP.car.vy)*3.6)})"


def main():
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 3; bad = 0
    src = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'tut-{os.getpid()}'); instrument.instrument(src, dst, root)
    try:
        with H.serve(dst) as url, H.chrome(headless=True) as br:
            for n in range(runs):
                g = H.Game(br, url, ['car', 'camera'], viewport=(1280, 720), dpr=1); g.open('low'); pg = g.pg
                pg.evaluate("()=>{document.querySelector('#tutReplay').click()}"); t0 = time.time()
                while time.time() - t0 < 90 and pg.evaluate("TGP.state.mode") != 'race': time.sleep(.1)
                pg.keyboard.down('ArrowUp'); t1 = time.time(); top = 0; next_at = hint_at = None; q = {}
                while time.time() - t1 < 14 and hint_at is None:
                    q = pg.evaluate(LOOK); top = max(top, q['kmh'])
                    if next_at is None and not q['step'].startswith('1/'): next_at = round(time.time() - t1, 1)
                    if '卡住了' in q['note']: hint_at = round(time.time() - t1, 1)
                    time.sleep(.1)
                pg.keyboard.up('ArrowUp'); pg.keyboard.press('r'); time.sleep(.5); pg.keyboard.down('ArrowUp'); time.sleep(1); after = pg.evaluate(LOOK)['kmh']; pg.keyboard.up('ArrowUp')
                ok = next_at is not None and hint_at is not None and after > 10 and not g.errors; bad += not ok
                print('ok  ' if ok else 'FAIL', json.dumps({'next card after s': next_at, 'reset named after s': hint_at, 'top km/h': top, 'km/h 1 s after R': after, 'last': q, 'errors': g.errors}, ensure_ascii=False), flush=True); g.pg.close()
    finally:
        instrument.remove_copy(dst, root, src)
    return bad > 0


if __name__ == '__main__': sys.exit(main())

#!/usr/bin/env python3
"""Camera pitch of the likeness test set, checked against where the ground begins.

  python3 tools/streetview/ruler/pitch_fix.py DIR TAG [--apply]      DIR from match_pairs.py, DIR/TAG shot by street_shots.py

match_pairs.py takes each photo's pitch from Mapillary's computed_rotation. For some runs that pitch is wrong by several
degrees (a whole run on Ren'ai Road is recorded as level while the camera looked 11 to 12 degrees up), so the game was
shot looking at the road instead of the street and the difference was scored as a difference of the street. Here the row
where the ground begins (middle third of the picture) is read from the photo and from the game view; their gap is the
pitch error. Writes DIR/ruler/pitch.json. With --apply, gaps above 3 degrees are added to the pitch in DIR/pairs.json and
DIR/poses<p>.json (the Mapillary value stays as pitch_mly; the first files are kept as *_mly.json), and a second photo of
the same spot whose own framing is more than 6 degrees off is no longer used as the 100 mark. The fix is stored once: it
is not fitted again for each version of the game. Apply once per TAG; shoot again with the new poses before another round.
"""
import json, math, os, shutil, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _lk
FIX, TWIN = 3.0, 6.0
def ground_row(seg):
    """row (0..1 from the top) of the highest ground pixel, median over the columns of the middle third; None when little ground shows"""
    s = seg[:, seg.shape[1] // 3:seg.shape[1] * 2 // 3 + 1]; r = [g[0] for g in (np.where(s[:, c] == 4)[0] for c in range(s.shape[1])) if len(g) > 3]
    return float(np.median(r)) / seg.shape[0] if len(r) > 40 else None
def gap(a, b, fov):
    """degrees the camera of picture a looks up more than that of b (fov: horizontal, 16:9)"""
    if a is None or b is None: return None
    t = math.tan(math.radians(fov / 2)) * 9 / 16; return round(math.degrees(math.atan((a - .5) * 2 * t) - math.atan((b - .5) * 2 * t)), 1)
if __name__ == '__main__':
    D, TAG, apply = sys.argv[1], sys.argv[2], '--apply' in sys.argv[3:]; L = _lk.likeness(D); P = json.load(open(D + '/pairs.json')); out = {}; J = D + '/ruler/pitch.json'
    old = json.load(open(J)) if os.path.exists(J) else {}
    for q in P:
        f = f"{D}/{TAG}/{q['id']}.png"
        if not os.path.exists(f): continue
        a = ground_row(L.feat(f"{D}/photo/{q['id']}.jpg")['seg']); b = ground_row(L.feat(f)['seg']); t = ground_row(L.feat(f"{D}/twin/{q['id']}.jpg")['seg']) if q['twin'] else None
        out[q['id']] = dict(photo=a, game=b, gap=gap(a, b, q['fov']), twin_gap=gap(a, t, q['fov']), pitch=q['pitch'], fov=q['fov'])
    g = np.array([v['gap'] for v in out.values() if v['gap'] is not None]); tg = np.array([v['twin_gap'] for v in out.values() if v['twin_gap'] is not None])
    print('views with the ground in sight on both sides: %d of %d; gap median %.1f, above %g degrees: %d, above 6: %d, above 10: %d' % (len(g), len(out), np.median(g), FIX, (abs(g) > FIX).sum(), (abs(g) > 6).sum(), (abs(g) > 10).sum()))
    print('second photos measured: %d, framing more than %g degrees off: %d' % (len(tg), TWIN, (abs(tg) > TWIN).sum()))
    for k, v in sorted(out.items(), key=lambda kv: -abs(kv[1]['gap'] or 0)):
        if abs(v['gap'] or 0) > FIX or abs(v['twin_gap'] or 0) > TWIN: print(' ', k, v)
    R = dict(tag=TAG, applied=old.get('applied', []), views=out)
    if apply:
        if TAG in R['applied']: sys.exit(f'{TAG} was already applied: shoot again with the new poses first')
        for f in ['pairs.json'] + [f'poses{p}.json' for p in (0, 1, 2)]:
            if not os.path.exists(f'{D}/{f[:-5]}_mly.json'): shutil.copy(f'{D}/{f}', f'{D}/{f[:-5]}_mly.json')
        n = m = 0
        for q in P:
            v = out.get(q['id'])
            if not v: continue
            if v['gap'] is not None and abs(v['gap']) > FIX: q.setdefault('pitch_mly', q['pitch']); q['pitch'] = round(q['pitch'] + v['gap'], 2); n += 1
            if v['twin_gap'] is not None and abs(v['twin_gap']) > TWIN: q['twin_dropped'] = q['twin']; q['twin'] = None; m += 1
        json.dump(P, open(D + '/pairs.json', 'w'), indent=1)
        for p in (0, 1, 2): json.dump([q for q in P if q['preset'] == p], open(f'{D}/poses{p}.json', 'w'))
        R['applied'].append(TAG); print('applied: pitch of %d views changed, %d second photos set aside' % (n, m))
    json.dump(R, open(J, 'w'), indent=1)

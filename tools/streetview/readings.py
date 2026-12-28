"""The facade readings (READING.md) in the model's own metres: one place for the shift, the scale and the edges, used by signs.py and walls.py.

A reader notes coordinates on the scale of the panel he read and, per panel, how far that panel is off (scale first, then shift). load()
applies both to parts, storeys, roof pieces, shops and signs. Where the reader found that the building fits the model ("ok", or "height":
only its height is another), the outer edges of the parts are laid on the ends of the wall, 0 and L.
"""
import copy, glob, json, os

def norm(r, f):
    r = copy.deepcopy(r); L = f['L']; sc = r.get('scale') or {}; sh = r.get('shift') or {}
    def conv(v): k = sc.get(v, 1); a, b = sh.get(v) or (0, 0); return k, a, b
    for s in r.get('segs') or []:
        k, a, b = conv(s.get('v', 'A')); s['u'] = [q * k + a for q in s['u']]; s['top'] = s['top'] * k + b; s['g'] = s['g'] * k + b
        for q in s.get('rows') or []: q['w'] = [[t, w * k] for t, w in q['w']]
        s['shops'] = [[t, w * k] for t, w in s.get('shops') or []]
        if s.get('roof_h'): s['roof_h'] *= k
        if s.get('roof_u'): s['roof_u'] = [q * k + a for q in s['roof_u']]
    for s in r.get('signs') or []: k, a, b = conv(s.get('v', 'street')); s['u'] = [q * k + a for q in s['u']]; s['z'] = [q * k + b for q in s['z']]
    S = r['segs'] = sorted(r.get('segs') or [], key=lambda s: s['u'][0])
    if S and r.get('fit') in ('ok', 'height'):
        lo, hi = S[0]['u'][0], max(s['u'][1] for s in S); t = L / max(hi - lo, .1)
        if .6 < t < 1.7:  # further off, it is no slip of the panel: leave it as read
            for s in S:
                s['u'] = [(q - lo) * t for q in s['u']]
                if s.get('roof_u'): s['roof_u'] = [(q - lo) * t for q in s['roof_u']]
    r['shift'], r['scale'] = {}, {}
    return r

def load(folder, fronts):  # a front read twice counts once: the later file wins
    R = {}
    for p in sorted(glob.glob(os.path.join(folder, '*.json'))):
        for r in json.load(open(p)):
            if r.get('id') in fronts: R[r['id']] = norm(r, fronts[r['id']])
    return R

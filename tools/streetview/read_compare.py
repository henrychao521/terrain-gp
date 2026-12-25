"""How far do two independent readings of the same fronts agree?   read_compare.py <a.json> <b.json> [--signs]"""
import collections, difflib, json, math, sys
def lab(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; c = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]
    X = [sum(m * v for m, v in zip(r, c)) for r in ((.4124, .3576, .1805), (.2126, .7152, .0722), (.0193, .1192, .9505))]; f = [t ** (1 / 3) if t > .008856 else 7.787 * t + 16 / 116 for t in (X[0] / .9505, X[1], X[2] / 1.089)]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])
def at(r, u):  # the part of a reading at u metres of the model wall
    for s in r['segs']:
        d = (r.get('shift') or {}).get(s.get('v', 'A'), [0, 0])[0]
        if s['u'][0] + d <= u <= s['u'][1] + d: return s
def main_win(s, f):
    q = next((q for q in s['rows'] if q['f'][0] <= f <= q['f'][1]), None); c = collections.Counter()
    for k, w in (q or {'w': []})['w']: c[k] += w
    return c.most_common(1)[0][0] if c else None
def main():
    A, B = [{r['id']: r for r in json.load(open(p))} for p in sys.argv[1:3]]; ids = [i for i in A if i in B]; T = collections.defaultdict(list); n = collections.Counter()
    sims = []; lines = []
    for i in ids:
        a, b = A[i], B[i]; n['view same'] += a['view'] == b['view']; n['fit same'] += a['fit'] == b['fit']; la = f"{i}: view {a['view']}/{b['view']} fit {a['fit']}/{b['fit']} parts {len(a['segs'])}/{len(b['segs'])}"
        if a['segs'] and b['segs']:
            L = max(s['u'][1] for s in a['segs']); us = [L * (k + .5) / 12 for k in range(12)]; pr = [(at(a, u), at(b, u)) for u in us]; pr = [p for p in pr if p[0] and p[1]]
            for s, t in pr:
                T['top %'].append(abs(s['top'] - t['top']) / max(s['top'], t['top']) * 100); T['floors'].append(abs(s['floors'] - t['floors'])); T['ground floor m'].append(abs(s['g'] - t['g'])); T['colour dE'].append(math.dist(lab(s['wall']), lab(t['wall']))); T['arcade same'].append(s['arcade'] == t['arcade']); T['material same'].append(s['mat'] == t['mat']); T['roof same'].append(s['roof'] == t['roof'])
                m = max(2, s['floors'] // 2); T['main window same'].append(main_win(s, m) == main_win(t, m))
            la += ' floors ' + '/'.join(','.join(str(s['floors']) for s in r['segs']) for r in (a, b)) + ' top ' + '/'.join(','.join(str(s['top']) for s in r['segs']) for r in (a, b)) + ' wall ' + '/'.join(','.join(s['wall'] for s in r['segs']) for r in (a, b)) + ' arcade ' + '/'.join(','.join(str(s['arcade'])[0] for s in r['segs']) for r in (a, b))
        ua = [s for s in a['signs'] if s['t']]; ub = [s for s in b['signs'] if s['t']]; n['signs with text a'] += len(ua); n['signs with text b'] += len(ub); n['signs a'] += len(a['signs']); n['signs b'] += len(b['signs']); used = set(); ms = []
        for s in ua:
            c = [(difflib.SequenceMatcher(None, s['t'].replace(' ', ''), t['t'].replace(' ', '')).ratio(), k) for k, t in enumerate(ub) if k not in used]; q = max(c, default=(0, -1))
            if q[0] >= .34: used.add(q[1]); sims.append(q[0]); ms.append(f"{s['t']}={ub[q[1]]['t']}" if q[0] < 1 else s['t'])
            else: ms.append(f"{s['t']}=—"); n['only in a'] += 1
        for k, t in enumerate(ub):
            if k not in used: ms.append(f"—={t['t']}"); n['only in b'] += 1
        lines.append(la + ('\n      ' + ' | '.join(ms) if '--signs' in sys.argv else ''))
    print('\n'.join(lines)); print(len(ids), 'fronts', dict(n)); mean = lambda v: sum(v) / max(1, len(v))
    for k, v in T.items(): v = sorted(v); print(f'{k:18s} mean {mean(v):.2f}  median {float(v[len(v) // 2]):.2f}  p90 {float(v[int(len(v) * .9)]):.2f}')
    if sims: print('signs read by both', len(sims), 'identical', sum(s == 1 for s in sims), 'mean likeness %.2f' % mean(sims))
if __name__ == '__main__': main()

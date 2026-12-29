#!/usr/bin/env python3
"""Does it look like this place? Place recognition with the game view as the query.

  python3 tools/streetview/ruler/place.py DIR META THUMB_DIR TAG [TAG...]
      DIR from match_pairs.py with DIR/TAG shot by street_shots.py; META from place_db.py; THUMB_DIR/<id>.jpg the street photos

The database is every street photo we hold of the three districts that is not a panorama, placed by Mapillary. A query is
right when the best match was taken within 25 m of the view (stricter: and within 45 degrees of its heading). Photos of
the run the paired photo came from are left out, so the game is asked the same question as the photo itself: the photo's
own result is the upper mark, and it is well below 100 because some spots have no photo from another run nearby.
Four published models (EigenPlaces, CosPlace, SALAD, BoQ; torch.hub) are averaged: they differ a lot on rendered pictures.
The lowest fifth of every picture (the dashcam's bonnet) is cut. Writes DIR/ruler/place.json; "summary" holds the
headline numbers: recall of each TAG and of the photos (mean of the models, 95% interval over the views), their ratio,
the three districts, and the paired difference between neighbouring TAGs.
"""
import json, os, sys, hashlib, numpy as np, torch
from PIL import Image
D, META, W, TAGS = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]; dev = 'mps' if torch.backends.mps.is_available() else 'cuda' if torch.cuda.is_available() else 'cpu'; OUT = D + '/ruler/place.json'
meta = json.load(open(META)); pairs = json.load(open(D + '/pairs.json')); CACHE = D + '/ruler/vprcache'; os.makedirs(CACHE, exist_ok=True)
def load_models():
    M = {}
    def add(name, size, fn):
        try: M[name] = (fn().eval().to(dev), size); print('loaded', name, flush=True)
        except Exception as e: print('FAILED', name, repr(e)[:300], flush=True)
    add('eigenplaces', 512, lambda: torch.hub.load('gmberton/eigenplaces', 'get_trained_model', backbone='ResNet50', fc_output_dim=2048, trust_repo=True))
    add('cosplace', 512, lambda: torch.hub.load('gmberton/cosplace', 'get_trained_model', backbone='ResNet50', fc_output_dim=2048, trust_repo=True))
    add('salad', 322, lambda: torch.hub.load('serizba/salad', 'dinov2_salad', trust_repo=True))
    add('boq', 322, lambda: torch.hub.load('amaralibey/bag-of-queries', 'get_trained_boq', backbone_name='dinov2', output_dim=12288, trust_repo=True))
    return M
MEAN, STD = torch.tensor([.485, .456, .406])[:, None, None], torch.tensor([.229, .224, .225])[:, None, None]
def prep(path, size):  # the lowest fifth is the dashcam's bonnet in the photos: cut it from every picture, game views too
    im = Image.open(path).convert('RGB'); w, h = im.size; im = im.crop((0, 0, w, int(h * .8))).resize((size, size), Image.BICUBIC)
    return (torch.from_numpy(np.asarray(im).copy()).permute(2, 0, 1).float() / 255 - MEAN) / STD
@torch.no_grad()
def feats(name, model, size, paths):
    key = hashlib.md5((name + '|' + '|'.join(f'{p}:{os.path.getsize(p)}' for p in paths)).encode()).hexdigest(); c = f'{CACHE}/{name}_{key}.npy'
    if os.path.exists(c): return np.load(c)
    out = []
    for i in range(0, len(paths), 16):
        y = model(torch.stack([prep(p, size) for p in paths[i:i + 16]]).to(dev)); y = y[0] if isinstance(y, (tuple, list)) else y
        out.append(torch.nn.functional.normalize(y.float(), dim=-1).cpu().numpy())
    out = np.concatenate(out); np.save(c, out); return out
# database: every non-panorama photo with a position; the paired photos join under their Mapillary ids
db = {i: f'{W}/{i}.jpg' for i, m in meta.items() if not m['pano'] and os.path.exists(f'{W}/{i}.jpg')}
for q in pairs: db.setdefault(q['mapillary_id'], f"{D}/photo/{q['id']}.jpg")
ids = [i for i in db if i in meta]; pos = np.array([[meta[i]['X'], meta[i]['Y']] for i in ids]); head = np.array([meta[i]['h'] for i in ids]); seq = np.array([meta[i]['seq'] for i in ids]); idx = {i: k for k, i in enumerate(ids)}
qpos = np.array([[q['X'], q['Y']] for q in pairs]); qhead = np.array([q['heading'] for q in pairs]); qseq = np.array([meta[q['mapillary_id']]['seq'] for q in pairs]); qself = np.array([idx[q['mapillary_id']] for q in pairs])
dist = np.hypot(qpos[:, None, 0] - pos[None, :, 0], qpos[:, None, 1] - pos[None, :, 1]); dh = np.abs((qhead[:, None] - head[None] + 180) % 360 - 180)
near, strict = dist <= 25, (dist <= 25) & (dh <= 45); other_seq = seq[None] != qseq[:, None]
def score(sim, good, allow):  # sim: queries x database; allow: which database photos a query may see
    r, firsts = dict(n=0, r1=0, r5=0, r10=0), []; per = []
    for k in range(len(sim)):
        a = allow[k]; g = good[k] & a
        if not g.any(): per.append(None); continue
        order = np.argsort(-np.where(a, sim[k], -9)); rank = int(np.argmax(g[order])) + 1; firsts.append(rank); per.append(rank); r['n'] += 1
        for t in (1, 5, 10): r[f'r{t}'] += rank <= t
    n = max(r['n'], 1); rng = np.random.default_rng(3); f = np.array(firsts)
    b = [(f[rng.integers(0, len(f), len(f))] <= 1).mean() for _ in range(4000)] if len(f) else [0]
    return dict(n=r['n'], R1=round(100 * r['r1'] / n, 1), R5=round(100 * r['r5'] / n, 1), R10=round(100 * r['r10'] / n, 1), R1_ci=[round(100 * float(x), 1) for x in np.percentile(b, [2.5, 97.5])], median_rank=float(np.median(f)) if len(f) else None,
                chance_R1=round(100 * float(np.mean([(good[k] & allow[k]).sum() / max(allow[k].sum(), 1) for k in range(len(sim)) if (good[k] & allow[k]).any()])), 2)), per
R = dict(db=len(ids), queries=len(pairs), models={}, positives=dict(near_any=int(near.any(1).sum()), near_other_seq=int((near & other_seq).any(1).sum()), strict_other_seq=int((strict & other_seq).any(1).sum())))
ALL = np.ones_like(near)
for name, (model, size) in load_models().items():
    F = feats(name, model, size, [db[i] for i in ids]); m = R['models'][name] = {}
    # upper mark: the real photo asks, photos of its own sequence may not answer
    s = F[qself] @ F.T; m['photo'] = {}
    m['photo']['other_seq_25m'], pp = score(s, near, other_seq); m['photo']['other_seq_25m_45deg'], _ = score(s, strict, other_seq); m['photo_per'] = pp
    for t in TAGS:
        P = [f"{D}/{t}/{q['id']}.png" for q in pairs]
        if not all(os.path.exists(p) for p in P): continue
        G = feats(name, model, size, P); s = G @ F.T; m[t] = {}
        m[t]['all_25m'], per = score(s, near, ALL); m[t]['all_25m_45deg'], _ = score(s, strict, ALL)
        m[t]['other_seq_25m'], per2 = score(s, near, other_seq); m[t]['other_seq_25m_45deg'], _ = score(s, strict, other_seq); m[t + '_per'] = per; m[t + '_per_other'] = per2
        # the other way round: the photo asks, the game views answer
        gd = np.hypot(qpos[:, None, 0] - qpos[None, :, 0], qpos[:, None, 1] - qpos[None, :, 1]) <= 25
        m[t]['photo_to_game'], _ = score(F[qself] @ G.T, gd, np.ones_like(gd))
    json.dump(R, open(OUT, 'w'), indent=1); print(name, json.dumps({k: v for k, v in m.items() if not k.endswith('_per') and not k.endswith('_per_other')}), flush=True)
R['ids'] = [q['id'] for q in pairs]; M = R['models']; rng = np.random.default_rng(5); n = len(pairs); I = rng.integers(0, n, (10000, n)); pre = np.array([q['preset'] for q in pairs])
hit = lambda key: np.array([[r == 1 for r in m[key]] for m in M.values()]).mean(0) * 100  # per view: share of the models that put a right photo first
ci = lambda v: [round(float(x), 1) for x in (v.mean(), *np.percentile(v[I].mean(1), [2.5, 97.5]))]
ph = hit('photo_per'); S = R['summary'] = dict(models=list(M), photo=ci(ph), photo_by_model={k: m['photo']['other_seq_25m']['R1'] for k, m in M.items()}, photo_by_preset={int(p): round(float(ph[pre == p].mean()), 1) for p in (0, 1, 2)}, tags={}, diff={})
have = [t for t in TAGS if all(t in m for m in M.values())]
for t in have:
    g = hit(t + '_per_other'); r = g[I].mean(1) / ph[I].mean(1) * 100
    S['tags'][t] = dict(place=ci(g), ratio_to_photo=[round(float(x), 1) for x in (g.mean() / ph.mean() * 100, *np.percentile(r, [2.5, 97.5]))], by_model={k: m[t]['other_seq_25m']['R1'] for k, m in M.items()},
                        by_preset={int(p): round(float(g[pre == p].mean()), 1) for p in (0, 1, 2)}, with_heading=round(float(np.mean([m[t]['other_seq_25m_45deg']['R1'] for m in M.values()])), 1), whole_database=round(float(np.mean([m[t]['all_25m']['R1'] for m in M.values()])), 1),
                        no_model_right=[q['id'] for q, v in zip(pairs, g) if v == 0])
for a, b in zip(have, have[1:]):
    d = hit(b + '_per_other') - hit(a + '_per_other'); bs = d[I].mean(1); S['diff'][f'{a}>{b}'] = [round(float(x), 1) for x in (d.mean(), *np.percentile(bs, [2.5, 97.5]))] + [round(float((bs > 0).mean()), 3)]
json.dump(R, open(OUT, 'w'), indent=1); print(json.dumps(S, indent=1))


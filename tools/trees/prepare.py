#!/usr/bin/env python3
"""Leaf, bark and asphalt pictures (tools/trees/raw, AI generated from jobs.json) → models/props/leaves/*.webp.

Leaves: small copies of one spray set along forking twigs with gaps between them, the colour is spread under the transparent
pixels (no dark or white rims in the mip levels). Asphalt and bark: large-scale light evened out, then made seamless.
"""
import os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
D = os.path.dirname(os.path.abspath(__file__)); RAW = D + '/raw/'; OUT = os.path.join(D, '../../models/props/leaves/'); os.makedirs(OUT, exist_ok=True)

def trim(n):
    im = Image.open(RAW + n + '.png').convert('RGBA'); return im.crop(im.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox())

def box(x, r): # mean over (2r + 1)² pixels, edges clamped
    for ax in (0, 1):
        n = x.shape[ax]; c = np.concatenate([np.zeros_like(np.take(x, [0], ax)), np.cumsum(x, ax)], ax); hi = np.minimum(np.arange(n) + r + 1, n); lo = np.maximum(np.arange(n) - r, 0)
        x = (np.take(c, hi, ax) - np.take(c, lo, ax)) / (2 * r + 1)
    return x

def bleed(im):
    a = np.asarray(im).astype(np.float64); al = a[..., 3:] / 255; col = a[..., :3] * al; rgb, seen = a[..., :3].copy(), al > 0.02
    for r in (2, 6, 18, 60, 250):
        c, k = box(col, r), box(al, r); m = ~seen & (k > 1e-5); rgb = np.where(m, c / np.maximum(k, 1e-5), rgb); seen |= m
    return Image.fromarray(np.dstack([rgb, a[..., 3]]).clip(0, 255).astype(np.uint8), 'RGBA')

def branch(n, k, scale, S=512): # a loose bough end: small sprays along forking twigs, sky between them
    src = trim(n); rnd = random.Random(n); im = Image.new('RGBA', (S, S)); d = ImageDraw.Draw(im); spots = []
    for i in range(5): # twigs fan out from the middle, each ends in a few sprays
        t = i / 5 * 2 * np.pi + rnd.uniform(-0.35, 0.35); L = rnd.uniform(0.3, 0.4) * S; p = [(S / 2, S / 2)]
        for q in (0.35, 0.7, 1.0): p.append((S / 2 + np.cos(t + rnd.uniform(-0.25, 0.25)) * L * q, S / 2 + np.sin(t + rnd.uniform(-0.25, 0.25)) * L * q))
        d.line(p, fill=(74, 66, 54, 255), width=4, joint='curve')
        spots += [(x, y, t) for x, y in p[1:]] + [(p[2][0] + rnd.uniform(-1, 1) * 0.15 * S, p[2][1] + rnd.uniform(-1, 1) * 0.15 * S, t + rnd.uniform(-1, 1))]
    rnd.shuffle(spots)
    for i, (x, y, t) in enumerate(spots[:k]):
        q = int(S * scale * rnd.uniform(0.8, 1.2)); s = src.copy(); s.thumbnail((q, q), Image.LANCZOS)
        if rnd.random() < 0.5: s = s.transpose(Image.FLIP_LEFT_RIGHT)
        s = s.rotate(-90 - np.degrees(t) + rnd.uniform(-40, 40), Image.BICUBIC, expand=True)
        v = 0.7 + 0.42 * i / k; r, g, b, a = s.split(); s = Image.merge('RGBA', [c.point(lambda p: int(min(255, p * v))) for c in (r, g, b)] + [a])
        im.alpha_composite(s, (max(0, min(S - s.width, int(x - s.width / 2))), max(0, min(S - s.height, int(y - s.height / 2)))))
    return im

def seamless(n, S, flat=60, grey=None, con=1.0):
    p = RAW + n + '.jpg'; im = Image.open(p).convert('RGB').resize((S, S), Image.LANCZOS); a = np.asarray(im).astype(np.float32)
    low = np.asarray(Image.fromarray(np.tile(a, (3, 3, 1)).astype(np.uint8)).filter(ImageFilter.GaussianBlur(flat))).astype(np.float32)[S:2 * S, S:2 * S]
    mean = a.mean((0, 1)); a = (a - low) * con + (mean if grey is None else np.array([grey] * 3)) # the light falls evenly
    if grey is not None: a = a.mean(-1, keepdims=True).repeat(3, -1)
    for ax in (0, 1): # the picture shifted by half covers its own seam
        b = np.roll(a, S // 2, ax); t = np.abs(np.linspace(-1, 1, S)); w = np.clip((t - 0.55) / 0.35, 0, 1); w = w * w * (3 - 2 * w); w = w[:, None, None] if ax == 0 else w[None, :, None]; a = a * (1 - w) + b * w
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))

for n, k, s in (('leaf_camphor', 15, 0.26), ('leaf_banyan', 18, 0.27), ('leaf_luan', 15, 0.29), ('leaf_tall', 14, 0.29)): bleed(branch(n, k, s)).save(OUT + n + '.webp', quality=82, exact=True)
bleed(trim('frond_palm').resize((256, 512), Image.LANCZOS)).save(OUT + 'frond_palm.webp', quality=84, exact=True)
seamless('bark_tree', 256).save(OUT + 'bark_tree.webp', quality=78)
seamless('asphalt_city', 512, 40, 128, 1.0).save(OUT + 'asphalt_city.webp', quality=82)
seamless('asphalt_worn', 512, 90, 128, 1.0).save(OUT + 'asphalt_worn.webp', quality=80)
for f in sorted(os.listdir(OUT)): print(f, os.path.getsize(OUT + f) // 1024, 'KB')

"""Universities: the buildings that stand on a street, and the edge of the campus (gate, name wall, low wall and railings, stele).

A record is one building or one stretch of edge, so that far away parts of a big campus are not one model. Buildings use the pieces, facades and feats of kit_office.
"edge" is a list of values {"v": {"kind": ...}}, every line and point in the frame of the map:
  fence: a low wall with posts and rails along a line; pierced: a white wall of openwork blocks; panel: a fence of dark metal sheets; wall: a plain wall
  posts: stone gate posts, with lamps; name: a wall with the name; stele: a tall pointed or blade-shaped slab
Every wall and post is also something a car runs into. Openings are simply open: no sliding gates, barriers, cameras or guard posts are drawn.
"""
import math
from . import kit_office
from .core import Frame, block, ccw, wall
from .parts_edge import cut, fence, lantern, name_wall, post, runs
from .parts_office import mix

def stop(k, line, h, t=0.3, gaps=()):
    """colliders along a line"""
    for fr in runs(k, line, 40.0, gaps): k.solid([fr.at(0, t / 2)[:2], fr.at(fr.L, t / 2)[:2], fr.at(fr.L, -t / 2)[:2], fr.at(0, -t / 2)[:2]], h)

def e_fence(k, q):
    fence(k, q['line'], q['low'], q['top'], q['c'], q.get('rc', '#5f6664'), q.get('post', 3.0), q.get('pw', 0.45), q.get('t', 0.25), cope=q.get('cope'), gaps=q.get('gaps') or (), step=q.get('step', 0.6)); stop(k, q['line'], max(q['low'], q['top']), 0.3, q.get('gaps') or ())
def e_pierced(k, q):
    """openwork blocks: a white frame with dark lozenges seen through it from both sides"""
    h, c, d = q['h'], q['c'], q['dark']; b0 = 0.35
    for fr in runs(k, q['line'], 9.6, q.get('gaps') or ()):
        L = fr.L; n = max(1, round(L / 1.2)); w = L / n; m = k.near
        block(m, fr, 0, L, -0.35, h, c, 0.11, -0.11, faces='fb+lr'); block(m, fr, 0, L, h, h + 0.1, c, 0.17, -0.17, faces='fb+-'); wall(k.far, fr, 0, L, -0.35, h, mix(c, d, 0.25)); k.far.quad(mix(c, d, 0.25), fr.at(L, -0.05, -0.35), fr.at(0, -0.05, -0.35), fr.at(0, -0.05, h), fr.at(L, -0.05, h))
        for i in range(n):
            u, z, a, e = w * (i + 0.5), (b0 + h) / 2, w * 0.42, (h - b0) * 0.42
            for s in (1, -1): p = [fr.at(u - a, 0.15 * s, z), fr.at(u, 0.15 * s, z - e), fr.at(u + a, 0.15 * s, z), fr.at(u, 0.15 * s, z + e)]; m.face(d, p if s > 0 else p[::-1])
            with m.fine():
                for s in (1, -1): p = [fr.at(u - a * 0.45, 0.19 * s, z), fr.at(u, 0.19 * s, z - e * 0.45), fr.at(u + a * 0.45, 0.19 * s, z), fr.at(u, 0.19 * s, z + e * 0.45)]; m.face(c, p if s > 0 else p[::-1])
    stop(k, q['line'], h, 0.3, q.get('gaps') or ())
def e_panel(k, q):
    """dark sheets between posts on a low kerb"""
    for fr in runs(k, q['line'], 10.0, q.get('gaps') or ()):
        L = fr.L; n = max(1, round(L / 2.0)); h, lo = q['h'], q['low']; block(k.near, fr, 0, L, -0.35, lo, q['base'], 0.15, -0.15, faces='fb+'); wall(k.far, fr, 0, L, -0.35, h, q['c']); k.far.quad(q['c'], fr.at(L, -0.05, -0.35), fr.at(0, -0.05, -0.35), fr.at(0, -0.05, h), fr.at(L, -0.05, h))
        for i in range(n):
            a, b = L * i / n, L * (i + 1) / n; block(k.near, fr, a + 0.06, b - 0.06, lo + 0.06, h, q['c'], 0.03, -0.03, faces='fb+')
            with k.near.fine(): block(k.near, fr, a - 0.04, a + 0.04, lo, h + 0.05, mix(q['c'], '#8a8d8e', 0.4), 0.05, -0.05, faces='fblr')
    stop(k, q['line'], q['h'], 0.3, q.get('gaps') or ())
def e_wall(k, q): fence(k, q['line'], q['h'], 0.0, q['c'], post=q.get('post', 0), t=q.get('t', 0.35), cope=q.get('cope'), gaps=q.get('gaps') or ()); stop(k, q['line'], q['h'], 0.35, q.get('gaps') or ())
def e_posts(k, q):
    yaw = math.radians(90 - q['az']) - math.pi / 2; w = q['w']; p = w / 2; co, si = math.cos(yaw), math.sin(yaw)
    for x, y in q['at']:
        z = k.ground(x, y); post(k.near, x, y, z, w, q['h'], q['c'], yaw, q.get('cap'), plinth=q.get('plinth')); k.far.box(q['c'], x, y, z - 0.4, w - 0.1, w - 0.1, q['h'] + 0.4, yaw, faces='nesw+')
        if q.get('lamp'): lantern(k.near, x, y, z + q['h'] + 0.16, w * 0.8, q['lamp'])
        k.solid([(x + a * co - b * si, y + a * si + b * co) for a, b in ((-p, -p), (p, -p), (p, p), (-p, p))], q['h'])
def e_name(k, q):
    fr = name_wall(k, q['a'], q['b'], q['h'], q['c'], q.get('text'), q.get('lh', 0.5), q.get('t', 0.5), q.get('cap'), q.get('tc', '#c9a84e'), q.get('z')); t = q.get('t', 0.5); k.solid([fr.at(0, 0)[:2], fr.at(fr.L, 0)[:2], fr.at(fr.L, -t)[:2], fr.at(0, -t)[:2]], q['h'])
def e_stele(k, q):
    """A tall slab from a to b, d deep. tops: its height at a and at b (a blade: one end much higher); peak: a point in the middle instead"""
    a, b = q['a'], q['b']; fr = Frame(a, b, min(k.ground(*a), k.ground(*b))); L, d = fr.L, q['d']; ta, tb = q['tops']; P = fr.at; c, s = q['c'], mix(q['c'], '#6c6a66', 0.25); lean = q.get('lean', 0.0)
    prof = [(0, -0.4), (L, -0.4), (L - lean, tb)] + ([(L / 2, q['peak'])] if q.get('peak') else []) + [(lean * 0, ta)]
    for m in (k.near, k.far):
        m.face(c, [P(u, 0, z) for u, z in prof]); m.face(c, [P(u, -d, z) for u, z in prof][::-1])
        for (u, z), (v, w) in zip(prof, prof[1:] + prof[:1]):
            if z < 0 and w < 0: continue
            m.quad(s, P(u, 0, z), P(u, -d, z), P(v, -d, w), P(v, 0, w))
    if q.get('text'): k.text(q['text'], fr, L / 2, q['z'], q['lh'], q.get('tc', '#c9a84e'), 0.04, q.get('gap', 0.2), down=True)
    k.solid([P(0, 0)[:2], P(L, 0)[:2], P(L, -d)[:2], P(0, -d)[:2]], min(ta, tb))

def build(k, rec, o):
    if rec.get('pieces'): kit_office.build(k, rec, o)
    for q in rec.get('edge') or []: globals()['e_' + q['v']['kind']](k, q['v'])

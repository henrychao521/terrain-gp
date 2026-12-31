"""Small things the own models of package A share: a plan in the building's own coordinates, windows laid on a wall, shrubs."""
import math
from .core import Frame, wall, window

class Plan:
    """u left to right along the front as one looks at it, v into the building: the front looks to -v. axis: [x, y of the origin, degrees from east to u]"""
    def __init__(s, axis): s.x, s.y, s.deg = axis; s.co, s.si = math.cos(math.radians(s.deg)), math.sin(math.radians(s.deg)); s.yaw = math.radians(s.deg)
    def at(s, u, v): return (s.x + s.co * u - s.si * v, s.y + s.si * u + s.co * v)
    def lo(s, p): dx, dy = p[0] - s.x, p[1] - s.y; return dx * s.co + dy * s.si, dy * s.co - dx * s.si
    def ring(s, pts): return [s.at(*p) for p in pts]
    def rect(s, u0, u1, v0, v1): return s.ring([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    def front(s, u0, u1, v): return Frame(s.at(u0, v), s.at(u1, v))  # walls looking to the four sides; u0 < u1, v0 < v1
    def back(s, u0, u1, v): return Frame(s.at(u1, v), s.at(u0, v))
    def right(s, u, v0, v1): return Frame(s.at(u, v0), s.at(u, v1))
    def left(s, u, v0, v1): return Frame(s.at(u, v1), s.at(u, v0))
    def octo(s, u, v, r, ch): return s.ring([(u + a, v + b) for a, b in ((-r + ch, -r), (r - ch, -r), (r, -r + ch), (r, r - ch), (r - ch, r), (-r + ch, r), (-r, r - ch), (-r, -r + ch))])
def frames(ring): return [Frame(a, b) for a, b in zip(ring, ring[1:] + ring[:1])]
def panes(m, fr, H, glass, bar=None, nu=2, nz=2, v=0.07, sill=None, w=0.07):
    """windows laid on a wall, for the sides nobody comes close to"""
    for h in H:
        window(m, fr, *h, glass, bar, nu, nz, v, w)
        if sill: wall(m, fr, h[0] - 0.12, h[1] + 0.12, h[2] - 0.2, h[2], sill, v)
def loft(m, c, A, za, B, zb):
    """the sloping faces between two outlines with the same number of corners"""
    n = len(A)
    for i in range(n): j = (i + 1) % n; m.quad(c, (*A[i], za), (*A[j], za), (*B[j], zb), (*B[i], zb))
def shrub(m, x, y, z, r, h, c='#4d6b35', seg=7): m.lathe(c, x, y, [(r * 0.75, z), (r, z + h * 0.25), (r * 0.72, z + h * 0.65), (0.0, z + h)], seg)  # clipped to a cone
def blob(m, x, y, z, r, h, c='#4d6b35', seg=7): m.lathe(c, x, y, [(0.0, z), (r, z + h * 0.45), (r * 0.7, z + h * 0.85), (0.0, z + h)], seg)  # one cushion of a clipped tree

"""Police and fire stations, their headquarters and metro buildings: blocks with the street fronts read off photographs (data/civic/stations.json). No emblems, no vehicles, no flags."""
from .core import Frame, block
from .parts_service import light_box, service_block
from .roofs import hip_roof

def build(k, rec, o):
    service_block(k, rec)
    for q in rec.get('hips', []):  # tiled roofs: the front line, how deep, eaves, rise
        f = Frame(*q['line']); d, z, h = q['v']
        for g in (k.near, k.far): hip_roof(g, f, 0, f.L, -d, 0, z, h, k.v('colours.tile'), over=0.7, soffit=k.v('colours.wall'))
    for q in rec.get('canopies', []):  # heavy porches and slabs over an entrance
        f = Frame(*q['line']); a, b, z, t, d = q['v']
        for g in (k.near, k.far): block(g, f, a, b, z, z + t, k.v('colours.' + q.get('c', 'wall')), d, faces='flr+-')
        for u in q.get('walls', []): [block(g, f, u - 0.35, u + 0.35, k.foot, z, k.v('colours.' + q.get('c', 'wall')), d * 0.7, faces='flr') for g in (k.near, k.far)]
    for q in rec.get('boxes', []): f = Frame(*q['line']); light_box(k.near, f, *q['v'])  # the lit sign that sticks out of the wall, left plain

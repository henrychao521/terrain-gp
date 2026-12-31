#!/usr/bin/env python3
"""Ordinary buildings of data/taipei.json that stand in the grounds of a school, university, hospital or office: gatehouses, sheds, wings nobody modelled.

  python3 tools/in_grounds.py <taiwan.osm.pbf>        (needs shapely and osmium)

The city model does not say what a building is used for, so build_tile.py gives those without a use shops with shutters and signs along the street. Behind
a school wall that is wrong. This writes data/civic/grounds.json, the buildings with more than half of their outline in such grounds (OSM); they get a plain
ground floor instead. Not markets, stations and halls, which may well have shops. Run it again when buildings were appended to data/taipei.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fill_old_part as F  # noqa: E402
from shapely import STRtree  # noqa: E402


def campuses(pbf):
    """{OSM id: name} of the schools, universities and hospitals that are drawn as an area"""
    import osmium; out = {}
    class H(osmium.SimpleHandler):
        def area(s, a):
            if a.tags.get('amenity') not in ('school', 'university', 'college', 'hospital') or 'building' in a.tags: return
            for r in a.outer_rings():
                n = r[0]
                if 121.47 < n.lon < 121.61 and 24.98 < n.lat < 25.07: out[('w' if a.from_way() else 'r') + str(a.orig_id())] = a.tags.get('name') or a.tags['amenity']
    H().apply_file(pbf, locations=True); return out


def main():
    P = F.P; T = F.J('data/taipei.json'); places = F.J('tools/fill_left_out.json')['places']
    ids = {i: p['name'] for p in places if p['package'] in 'ABCE' and not any(w in p['name'] for w in ('市場', '公園', '郵局', '捷運')) for i in p['osm']}; ids = {**campuses(sys.argv[1]), **ids}
    G = [(F.poly(o['ring']), ids[o['id'].split('#')[0]]) for o in F.outline(sys.argv[1], list(ids)) if 'ring' in o]; st = STRtree([g for g, _ in G]); out = {}
    for i, b in enumerate(T['buildings']):
        g = F.poly(P.rings(b)); k = max(st.query(g), key=lambda k: G[k][0].intersection(g).area, default=None) if g.area else None
        if k is not None and G[k][0].area > 1.5 * g.area and G[k][0].intersection(g).area > .5 * g.area: out.setdefault(G[k][1], []).append(i)
    n = sum(map(len, out.values())); s = ',\n'.join(f'  {json.dumps(k, ensure_ascii=False)}: {json.dumps(v)}' for k, v in sorted(out.items()))
    with open('data/civic/grounds.json', 'w', encoding='utf-8') as f:
        f.write('{\n "note": "Written by tools/in_grounds.py: ordinary buildings (index in data/taipei.json) in the grounds of an institution; build_tile.py draws them without shops. Grounds © OpenStreetMap contributors, ODbL 1.0",\n "inside": {\n' + s + '\n }\n}\n')
    print(f'{n} buildings in the grounds of {len(out)} institutions')


if __name__ == '__main__': main()

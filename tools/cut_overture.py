"""Building outlines a machine read from aerial pictures, out of Overture Maps -> a file for tools/fill_yonghe.py.

  <python with duckdb> tools/cut_overture.py <duckdb file with a table of buildings | parquet files of theme=buildings/type=building> <out.json>

Only those whose source is "East Asian buildings" (doi:10.5281/zenodo.8174931, CC BY 4.0); Overture leaves them out where OpenStreetMap has a building.
Release 2026-12-16.0. {"outlines": [[Overture id, [x, y, ...]], ...]}: outer ring in metres east / north of TWD97 E 299000 / N 2766400.
"""
import duckdb, json, sys
E0, N0, BOX = 299000, 2766400, "xmin(g) > 121.47 and xmin(g) < 121.60 and ymin(g) > 24.97 and ymin(g) < 25.07"
src, out = sys.argv[1:3]; db = src.endswith(".ddb"); c = duckdb.connect(src, read_only=True) if db else duckdb.connect(); c.execute("install spatial; load spatial" if not db else "load spatial")
t = "b" if db else f"(select id, sources, geometry g from read_parquet('{src}', hive_partitioning=1))"
q = c.execute(f"select id, ST_AsGeoJSON(ST_Transform(g, 'EPSG:4326', 'EPSG:3826', always_xy := true)) from {t} where sources[1].dataset = 'doi:10.5281/zenodo.8174931' and " + BOX.replace("xmin(g)", "ST_XMin(g)").replace("ymin(g)", "ST_YMin(g)") + " order by id").fetchall(); L = []
for i, g in q:
    g = json.loads(g); r = g["coordinates"][0] if g["type"] == "Polygon" else max((p[0] for p in g["coordinates"]), key=len); p = [round(v - o, 2) for x, y, *_ in r[:-1] for v, o in ((x, E0), (y, N0))]
    if min(p[::2]) < 9250 and max(p[::2]) > -150 and min(p[1::2]) < 5750 and max(p[1::2]) > -1550: L.append([i, p])
json.dump({"note": "East Asian buildings, doi:10.5281/zenodo.8174931, CC BY 4.0, via Overture Maps", "outlines": L}, open(out, "w"), separators=(",", ":")); print(len(L), "outlines")

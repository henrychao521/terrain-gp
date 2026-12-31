# Schools and public institutions: how to add one

Each institution has a **record** (facts, `data/civic/`) and a **builder** (Python, `tools/blender/civic/`). `build_civic.py` finds both by name, so adding one
means adding files, never editing `core.py`, `roofs.py`, `claims.py`, `build_civic.py`, `build_tile.py`, `civic.js` or `game.js`. Missing something in them: tell their owner.

The pattern to copy: `data/civic/own/zongtongfu.json` and `civic/models/zongtongfu.py`.

## Files

| You add | It is |
|---|---|
| `data/civic/own/<slug>.json` + `civic/models/<slug>.py` | one institution with a model of its own. `"model": "name"` in the record uses `models/name.py` instead; `{"items": [...]}` holds several records |
| `data/civic/<any name>.json` with `{"kind": "school", "items": [...]}` + `civic/kit_school.py` | a kit: one builder, many records. `"kit": "name"` in one record uses `kit_name.py` |
| `civic/parts_<theme>.py` | parts several of your builders share |

Slugs are unique over all files (letters, digits, `_`).

**Commit only those files.** Generated, and written again by package A when the packages are merged: `data/civic/claims.json`, `data/civic/index.json`,
`data/civic/glyphs.json`, everything in `models/taipei/`. You need them locally to test; stage by path (`git add data/civic/own/x.json ...`), never `git add -A`.

## The builder

```python
from ..core import window_grid, cornice, steps, GLASS      # in a kit: from .core import ...
from ..roofs import hip_roof

def build(k, rec, o):
    e = k.v('eave')                        # rec['eave']['v']; k.v('colours.wall'); k.v('bays', 5) with a default
    for f in k.edges():                    # one Frame per wall of the main outline
        window_grid(k.near, f, 0, f.L, k.foot, e, max(1, int(f.L / 4)), k.v('storeys'), k.v('colours.wall'), '#2c3238', '#dddddd')
        k.far.quad(k.v('colours.wall'), f.at(0, 0, k.foot), f.at(f.L, 0, k.foot), f.at(f.L, 0, e), f.at(0, 0, e))
    for m in (k.near, k.far): m.polygon('#8f8b84', o, e, o.holes)
```

- **Coordinates**: x east, y north, metres, as in `data/taipei.json` (TWD97 minus 299000 / 2766400). z is metres above the institution's own ground (`k.z0`, the middle
  height of the terrain along the outline). `k.ground(x, y)` is the terrain there in the same z. Start walls at `k.foot` (below the lowest corner), not at 0, or they float on a slope.
- **Outline** `o`: counter-clockwise points; `o.holes` courtyards; `o.parts[osm_id]` other outlines (each again an outline); `o.c` its centre.
- **Frame** = one wall seen from outside: `u` left to right (0 to `f.L`), `v` out of the wall, `z` up. `f.at(u, v, z)` gives the point, `f.sub(u0, u1, v)` a piece of it moved out,
  `f.side(u, v0, v1)` the wall square to it, `f.yaw` for `box`. `k.edge(i)`, `k.edges()`, or `Frame(a, b)` with a on the left as seen from outside.
- **Meshes** `k.near` and `k.far`, both required. `m.quad(c, a, b, c_, d)`, `m.face(c, pts)` (convex), `m.polygon(c, ring, z, holes)`, `m.box(c, x, y, z, sx, sy, sz, yaw)`,
  `m.cyl(c, x, y, z, r, h, seg, r2)`, `m.lathe(c, x, y, [(r, z), ...], seg)`, `m.prism(c, ring, z0, z1, holes, top=colour)`. Corners go **counter-clockwise seen from outside**:
  the wrong way round a face is invisible in the game. `look` and `tiles` print how many faces look into the building.
- **Parts** take `(m, frame, u0, u1, z0, z1, **parameters)`; a few need less, read the one line. In `core.py`: wall, block, pierced, window, window_grid, arch_wall, arch_ring, arch_pane,
  disc, band, courses, cornice, ring_band, parapet, balustrade, pediment, column, steps, flagpole, canopy, portico. In `roofs.py`: hip_roof, gable_roof, shed_roof, pyramid, mansard,
  dome, cone, ring_roof, ventilator. Upturned roofs belong to `parts_temple.py`. A part reads no globals and draws no random numbers; `k.pick(choices, 'salt')` varies by institution.
- **Bands round a corner**: `turn=(a, b)` of band, courses and cornice lengthens an end (1) where the outline turns outwards, so the corner closes; `convex(ring, i)` tells which corners do.
- **Laid over a wall** (sill, band, sign): at least 0.05 m in front of it. Two faces in one plane flicker. Never two walls in the same place. What is left of that `core.settle` puts right in
  every near mesh: a face lying wholly on a larger one of the same colour goes, any other is moved by some centimetres. Ground drapes lie 0.04 m or more apart.
- **Phones**: put what one can do without inside `with k.near.fine():` (window bars, thin rails, white lines).
- **Other materials**: `with k.near.using(GLASS):` only for real curtain walls; `'tile_blue'`, `tile_gold`, `tile_green`, `tile_orange`, `tile_slate` for glazed roofs (give white `#ffffff`
  as the colour to see the tile as it is; hip_roof and the others set the texture coordinates). Each costs one more draw per tile, so none for ordinary windows.
- **Lettering**: `k.text('北門', f, u, z, h)`: middle at u, foot at z, letters h high; `down=True` writes downwards. Only names in the record's `"text"`; `prep` puts new
  characters into the shared picture, so run `prep` before `look` when a name is new.
- **Colliders**: every outline that stands for a building is one already unless an ordinary building was there. The game keeps no footprint of its landmarks, so an institution in the
  place of one brings its outline although `claims.by` is `none`; `claims.solid: true` asks for the same without a landmark (walks and pavilions of the memorial park). `k.solid(ring, height)` adds others (gate posts, a wall).
- **Far mesh**: silhouette and colours (towers, domes, roof shape, window rows as flat bands), not a plain box. It is hidden while the near one shows.

## The record

Every number and colour is `{"v": 23.4, "how": "photo", "src": "which photo or page", "pm": 0.7}`. `how`: `measured` (map, laser height), `stated` (an official page), `photo` (counted or scaled
in a photo), `estimate`, `default` (a rule for the whole kind). An estimate is called an estimate.

| Field | |
|---|---|
| `id`, `name`, `slug`, `outline: {osm, src}` | required |
| `ring`, `holes` | main outline [[x, y], ...]. `parts: [{id, ring, holes, role}]` for more; only `"role": "building"` parts take over buildings, collide and are tested as walls |
| `at: [x, y]` | decides the 700 m tile when the middle of the ring should not, or when there is no ring |
| `eave`, `top` | tested against the model (0.5 m). `top` with or without the flagpole, say which |
| `claims` | `{"by": "outline"}` takes over ordinary buildings with more than half (`min_overlap`) inside the outlines; `"none"` takes none. `also`/`not`: keys to add or spare. `landmarks`: names in `data/taipei_osm.json`, or `"@x,y"` for an unnamed one at that point |
| `text` | `[{"v": "北門", "how": ..., "src": ...}]`, only what a map or a photo shows |
| `gate` or `gates` | `{"at": [x, y], "az": bearing it looks to, "opening": {"v": 6, ...}}`: tested for 3.5 m and for nothing standing in it |
| `on_outline` | share of the outline that must have a wall (default 0.9). Lower it, with the reason as `src`, where the building really stands back |
| `az`, `poses` | bearing the front looks to; the street views of your photos: `[{"id", "X", "Y", "heading", "pitch", "fov", "eye": 1.5}]`, used by `look` and `game` |
| `size` | which budget below: `own`, `big`, `school`, `campus`, `hospital`, `office`, `station`, `heritage`. Without it the name of the kit (`kit_school.py` has `school`), else `own` |
| `group: "small"` | police, fire, metro entrances: drawn together, one near mesh per tile |
| `near_times` | near distance times this (2 for the few seen from very far) |
| `status` | `"ready"` to be built; anything else leaves the ordinary buildings standing |

**Outlines** come from OpenStreetMap once (r = relation, w = way):

```bash
~/tgp-map2x-base/venv/bin/python tools/blender/civic/claims.py outline --pbf ~/tgp-scale-trial/dl_osm/taiwan-261229.osm.pbf --out /tmp/new.json r206817 w368582924
```

## Colours

Write the colour that the photo shows in even, overcast light. The game's lighting makes it about 8 to 10 % darker and stronger; the export greys it a little against that, and
the occlusion darkens corners. Settled with 總統府: brick `#80443c` in the record appears close to the `#773d36` measured in the photo. So take the photo's sample a touch lighter and no redder,
and do not darken for shade yourself. One factor for all (`CAL.civic` in game.js); do not tune it per building. Pure white and black look wrong: keep between about `#24` and `#e6`.

## Commands (on the Studio, in your own worktree)

```bash
export PATH=/opt/homebrew/bin:$PATH
python3 tools/blender/build_civic.py list               # all records: tile, triangles near / phone / far, or why a model fails. No Blender, 1 s
python3 tools/blender/build_civic.py look <slug>        # one alone: /tmp/civic-look/<slug>/sheet.jpg (front, oblique, back, far, then your poses). 10 to 30 s
python3 tools/blender/build_civic.py prep               # claims, colliders, letters, lists. Uses the building list in ~/tgp-civic-dump (read only)
python3 tools/blender/build_civic.py tiles t_3_5        # the civic tile(s); without a name all of them
python3 tools/blender/build_civic.py game <slug>        # its poses in the game: /tmp/civic-game/<slug>/sheet.jpg. --weather dry|overcast|rain..., --quality low|high
```

`prep` names the **scenery tiles** out of which buildings were taken. Until those are built again both buildings stand in one place:

```bash
echo '[[3,5],[4,4]]' > /tmp/cells-<you>.json; REPO=$PWD ~/tiles.sh /tmp/cells-<you>.json 2
```

Do not commit them. `/tmp/civic-look` and `/tmp/civic-game` are shared: `--out DIR` if two agents could use one slug.

## 永和 and the strip south of Y = 0

```bash
schools_data.py ... --heights more.pkl --out data/civic/schools_south.json     # 24 schools; heights: city 3D model, else DSM - DTM, storeys, a rule
offices_south.py --survey DIR --heights more.pkl                               # 51 offices, stations, halls, hospitals, temples; SPEC in it holds the photographs and colours
off_lanes.py data/civic/schools.json data/civic/schools_south.json             # after each new data/taipei_osm.json: walls and buildings back off streets and named lanes
gates_clear.py                                                                 # then: gates step aside from a neighbour's house, guessed houses are cut where they stand in the way of a gate
```

`more.pkl` (outside the repository) = {"tpe3d": [(ring, height)], "nodes": [(x, y, DSM - DTM)]}. The list "alleys" of `data/taipei_osm.json` (named lanes of 永和) counts as carriageway in
`claims.road_segments`, at its real width. `core.Ground` takes the south edge from "y0" of `data/taipei.json`; the middle of the world stays at x 4550, y 2800. The school kit has a fourth gate, "R": a white arch
over two pillars (秀山國小). No photograph means the defaults of the kit, with "how": "default"; the seven temples (feature "shrine" of the office kit: red posts, leaf doors, lattice windows, a tiled roof with swallow tails) are a **guess** by rule and say so. All 210 places for letters are used: a name with any other character gets no lettering.

## Budgets (near / far triangles, KB)

own 12,000 / 600 / 110; big 18,000 / 1,000 / 160; school 6,000 / 300 / 50; campus 6,000 / 400 / 50; hospital 3,500 / 250 / 30; office 2,500 / 250 / 30; station (police, fire, metro) 900 / 60 / 8;
heritage 5,000 / 400 / 45. A whole tile 60,000 near and 480 KB. Two named exceptions in `civic_check.py` (`SPECIAL`): `t_4_5` 80,000 and 760 KB, six large institutions in one tile;
`t_2_0` 58 KB. What costs: window reveals (`deep`, 8 to 10 triangles each), balusters, arches, column segments. Sides not seen from a road get flat windows.

## Tests

```bash
python3 tools/test/civic_check.py --slug <yours>         # T1 to T8; what each one checks is at its top. No browser
python3 tools/test/civic_run.py --slug <yours>           # in the game, computer and phone: near, far, thrown away, plain box if the file is missing
```

Then look: front, oblique, and from the street at eye height beside the photo. A tile that T4 asks you to rebuild is a scenery tile (see above); T6 "older than the models" means `tiles`.

## How the game shows it (civic.js)

`c_i_j.gltf` loads after the scenery tile `t_i_j` and goes with it. The near mesh shows within 220 m (phone 120 m) of the box, times the quality setting and `near_times`, for at most the 8 nearest
(phone 4); otherwise the far mesh. If the file does not load after three retries a plain box of the eave height stands there. Windows do not light up at night.

`build_tile.py` draws a taken-over building into nothing, so all random numbers and all footprints stay as they were (`TGP_CIVIC=0` switches the takeover off). `claims.json` keeps
area, height and centre of each: if the map changes under a key, the build stops. After such a change the building list has to be made again: `~/tgp-civic-dump/make.sh <new directory>`, then
`prep --dump <new directory>`.

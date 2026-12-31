"""The Taipei map's rectangle, shared by the python tools (import it, do not repeat the numbers).

Data coordinates are metres east / north of TWD97 TM2 (EPSG:3826) E0 / N0: 0 <= X <= SX, Y0 <= Y <= SY.
In the game x = X - SX / 2, z = SY / 2 - Y: the world frame of the map of 0 <= Y <= SY, kept when the map was enlarged to the
south, so that models, circuits and shared links hold. z runs from -SY / 2 (north edge) to SY / 2 - Y0 (south edge).
Tiles t_i_j are TS metres square, i eastwards from X = 0 and j northwards from Y = 0; south of Y = 0 j is negative
(t_3_-1 is Y -700..0): i in range(NI), j in range(NJ0, NJ).
Until 2026-12 the map was 5600 x 4200 m (8 x 6 tiles) from the same origin, then 9100 x 5600 m (13 x 8), and on 2026-12-31 the
strip Y -1400..0 (the south of Yonghe) was added, so every data coordinate and tile name of those maps still holds.
"""
E0, N0 = 299000, 2766400
SX, SY = 9100, 5600  # east and north edge
Y0 = -1400  # south edge
TS = 700
NI, NJ = 13, 8
NJ0 = -2  # first row of tiles
OLD_SX, OLD_SY = 5600, 4200  # the map before it was enlarged

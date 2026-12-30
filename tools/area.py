"""The Taipei map's rectangle, shared by the python tools (import it, do not repeat the numbers).

Data coordinates are metres east / north of TWD97 TM2 (EPSG:3826) E0 / N0: 0 <= X <= SX, 0 <= Y <= SY.
In the game x = X - SX / 2, z = SZ / 2 - Y with SZ = SY. Tiles t_i_j are TS metres square, i eastwards from X = 0 and
j northwards from Y = 0. Until 2026-12 the map was 5600 x 4200 m (8 x 6 tiles) from the same origin, so every data
coordinate and tile name of that map still holds.
"""
E0, N0 = 299000, 2766400
SX, SY = 9100, 5600
TS = 700
NI, NJ = 13, 8
OLD_SX, OLD_SY = 5600, 4200  # the map before it was enlarged

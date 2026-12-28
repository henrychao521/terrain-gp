"""Enlarge part of a panel to read small lettering: crop.py <panel.jpg> x0 y0 x1 y1 <out.jpg> [scale=3]   (x, y in pixels of the panel)"""
import sys
from PIL import Image
p, x0, y0, x1, y1, out = sys.argv[1:7]; k = float(sys.argv[7]) if len(sys.argv) > 7 else 3; im = Image.open(p).convert('RGB').crop(tuple(int(float(v)) for v in (x0, y0, x1, y1)))
k = min(k, 1500 / max(im.size)); im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).save(out, quality=92); print(out, im.size, 'x', round(k, 2))

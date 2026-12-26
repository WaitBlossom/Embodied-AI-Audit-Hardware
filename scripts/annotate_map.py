#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Annotated map preview with world-coordinate grid, to pick the 2m x 2m crop center."""
import sys
from PIL import Image, ImageDraw

src = sys.argv[1] if len(sys.argv) > 1 else '/home/lr/ProjectLab/realcar/maps/realcar_map_005.pgm'
out = sys.argv[2] if len(sys.argv) > 2 else '/mnt/d/ClaudeCode/projects/ProLab/maps/realcar_map_005_annotated.png'
from map_geometry import map_geometry
src, ox, oy, res = map_geometry(src)
im = Image.open(src).convert('L')
w, h = im.size
sc = 12  # px per cell -> 0.05m*12 = 0.6 px/mm
rgb = Image.new('RGB', (w * sc, h * sc), (255, 255, 255))
px = im.load()
d = ImageDraw.Draw(rgb)
for r in range(h):
    for c in range(w):
        v = px[c, r]
        col = (0, 0, 0) if v < 100 else ((190, 190, 190) if v == 205 else (255, 255, 255))
        d.rectangle([c * sc, r * sc, (c + 1) * sc - 1, (r + 1) * sc - 1], fill=col)

def wx(x):
    return int(round((x - ox) / res * sc))
def wy(y):
    return int(round(h * sc - (y - oy) / res * sc))

# grid every 0.5 m
k = -6.0
while k <= 7.0:
    x = k
    X = wx(x)
    if 0 <= X < w * sc:
        d.line([(X, 0), (X, h * sc)], fill=(120, 170, 255), width=1)
        d.text((X + 2, 2), '%.1f' % x, fill=(0, 90, 200))
    y = k
    Y = wy(y)
    if 0 <= Y < h * sc:
        d.line([(0, Y), (w * sc, Y)], fill=(120, 170, 255), width=1)
        d.text((2, Y + 2), 'y=%.1f' % y, fill=(0, 90, 200))
    k += 0.5
# axes
d.line([(wx(0), 0), (wx(0), h * sc)], fill=(255, 0, 0), width=1)
d.line([(0, wy(0)), (w * sc, wy(0))], fill=(255, 0, 0), width=1)
rgb.save(out)
print('saved', out, rgb.size)

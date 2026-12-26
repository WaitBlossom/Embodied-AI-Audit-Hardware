#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查 2m 地图上给定位姿/点的可通行性与离最近障碍的距离。用法: goal_clearance.py x y [x y ...]"""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

import math
from map_geometry import map_geometry
MAP, OX, OY, RES = map_geometry()
a = np.array(Image.open(MAP))
h, w = a.shape
occ = a < 100
dist = distance_transform_edt(~occ) * RES

args = sys.argv[1:]
for k in range(0, len(args), 2):
    x, y = float(args[k]), float(args[k + 1])
    col = math.floor(round((x - OX) / RES, 10))
    row = h - 1 - math.floor(round((y - OY) / RES, 10))
    inb = (OX <= x < OX + w * RES and OY <= y < OY + h * RES
           and 0 <= col < w and 0 <= row < h)
    if inb:
        v = a[row, col]
        kind = 'occupied' if v < 100 else ('free' if v >= 245 else 'unknown')
        d = dist[row, col]
    else:
        kind, d = 'OUT', float('nan')
    print('point (%.3f, %.3f): cell=(%d,%d) %s clearance=%.2f m' % (x, y, col, row, kind, d))

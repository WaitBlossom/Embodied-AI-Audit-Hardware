#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查 2m 地图上给定位姿/点的可通行性与离最近障碍的距离。用法: goal_clearance.py x y [x y ...]"""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

MAP = '/home/lr/ProjectLab/realcar/maps/realcar_map_200.pgm'
OX, OY, RES = -0.665, -2.990, 0.05
a = np.array(Image.open(MAP))
h, w = a.shape
occ = a < 100
dist = distance_transform_edt(~occ) * RES

args = sys.argv[1:]
for k in range(0, len(args), 2):
    x, y = float(args[k]), float(args[k + 1])
    col = int((x - OX) / RES)
    row = h - 1 - int((y - OY) / RES)
    inb = 0 <= col < w and 0 <= row < h
    if inb:
        v = a[row, col]
        kind = 'occupied' if v < 100 else ('free' if v >= 245 else 'unknown')
        d = dist[row, col]
    else:
        kind, d = 'OUT', 9.0
    print('point (%.3f, %.3f): cell=(%d,%d) %s clearance=%.2f m' % (x, y, col, row, kind, d))

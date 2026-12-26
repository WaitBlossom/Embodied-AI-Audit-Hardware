#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""列出当前实车地图（P4, origin 0,0）中障碍连通块的 ROS 坐标范围/质心。
实际地图视角（用户现场）：图片右上角=(0,0)，x 向左增大，y 向下增大。"""
import math
import numpy as np
from PIL import Image
from scipy import ndimage
from map_geometry import map_geometry

MAP, OX, OY, RES = map_geometry()
a = np.array(Image.open(MAP).convert("L"))
h, w = a.shape
occ = a < 100
print("map=%s shape=%dx%d origin=(%.3f,%.3f) res=%.3f" % (MAP, w, h, OX, OY, RES))
# 膨胀合并相邻碎片
dil = ndimage.binary_dilation(occ, iterations=2)
lab, n = ndimage.label(dil)
print("components:", n)
rows = []
for i in range(1, n + 1):
    ys, xs = np.where((lab == i) & occ)
    if len(xs) < 4:
        continue
    # 图像 row r -> ROS y = OY + (h-1-r+0.5)*res ; col c -> ROS x = OX + (c+0.5)*res
    xr = OX + (xs + 0.5) * RES
    yr = OY + (h - 1 - ys + 0.5) * RES
    rows.append((len(xs), xr.min(), xr.max(), yr.min(), yr.max(), xr.mean(), yr.mean()))
rows.sort(key=lambda t: -t[0])
for cnt, x0, x1, y0, y1, cx, cy in rows[:20]:
    print("cells=%4d  x[%.2f,%.2f] y[%.2f,%.2f]  centroid=(%.2f,%.2f)  size=%.2fx%.2fm"
          % (cnt, x0, x1, y0, y1, cx, cy, x1 - x0, y1 - y0))

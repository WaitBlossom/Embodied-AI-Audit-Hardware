#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查重采样后的 0.05 图与 0.03 原图在世界坐标下是否一致。"""
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

OX, OY = -3.0, -4.85


def load(path, res):
    a = np.array(Image.open(path))
    h, w = a.shape
    ys, xs = np.where(a < 100)
    W = np.column_stack([OX + (xs + 0.5) * res, OY + (h - 1 - ys + 0.5) * res])
    return W


W3 = load('/home/lr/ProjectLab/realcar/maps/realcar_map.pgm', 0.03)
W5 = load('/home/lr/ProjectLab/realcar/maps/realcar_map_005.pgm', 0.05)
t3 = cKDTree(W3)
d, _ = t3.query(W5, k=1)
print('005 occupied cells:', len(W5), ' -> distance to nearest 003 occupied: median=%.1f cm  p90=%.1f cm  <8cm: %.0f%%' % (
    np.median(d) * 100, np.percentile(d, 90) * 100, (d < 0.08).mean() * 100))

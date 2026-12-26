#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 pgm 地图转成彩色预览 png（白=free 灰=unknown 黑=occupied）。用法: make_map_preview.py in.pgm out.png [scale]"""
import sys
import numpy as np
from PIL import Image

src = sys.argv[1]
out = sys.argv[2]
sc = int(sys.argv[3]) if len(sys.argv) > 3 else 4
a = np.array(Image.open(src))
rgb = np.full(a.shape + (3,), 255, np.uint8)
rgb[a < 100] = (0, 0, 0)
rgb[a == 205] = (200, 200, 200)
im = Image.fromarray(rgb).resize((a.shape[1] * sc, a.shape[0] * sc), Image.NEAREST)
im.save(out)
print('saved', out, a.shape, 'scale', sc)

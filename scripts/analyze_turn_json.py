#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, math
import numpy as np
from scipy.spatial import cKDTree

d = json.load(open('/tmp/turn_test.json'))
print('n scans', len(d))
t0 = d[0]['stamp']
ref_pts = []
n_ref = sum(1 for s in d if s['phase'] == 'REF')
for s in d[:n_ref]:
    ref_pts.extend(s['pts'])
tree = cKDTree(np.asarray(ref_pts))
print('n_ref', n_ref, 'ref pts', len(ref_pts))
print('idx phase  t(s)   base_x base_y base_yaw(deg) | raw_med_cm')
for i, s in enumerate(d):
    P = np.asarray(s['pts'])
    dist, _ = tree.query(P, k=1)
    print('%3d %s %6.2f  %+.3f %+.3f %+8.2f | %6.1f' % (
        i, s['phase'], (s['stamp'] - t0) / 1e9, s['base'][0], s['base'][1],
        math.degrees(s['base'][2]), float(np.median(dist)) * 100))

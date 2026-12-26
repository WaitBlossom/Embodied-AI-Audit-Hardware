#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ICP-align selected turn-test scans to the stationary reference cloud to see
whether the map-frame discrepancy is a rigid offset (slip / odom) or deformation."""
import json, math
import numpy as np
from scipy.spatial import cKDTree

d = json.load(open('/tmp/turn_test.json'))
n_ref = sum(1 for s in d if s['phase'] == 'REF')
ref = np.asarray([p for s in d[:n_ref] for p in s['pts']])
tree = cKDTree(ref)


def icp(P0, init=(0.0, 0.0, 0.0), iters=60, max_dist=0.4):
    dx, dy, dyaw = init
    P = P0.copy()
    for it in range(iters):
        a = dyaw
        c, s = math.cos(a), math.sin(a)
        Q = np.column_stack([c * P[:, 0] - s * P[:, 1] + dx, s * P[:, 0] + c * P[:, 1] + dy])
        dist, idx = tree.query(Q, k=1)
        m = dist < max_dist
        if m.sum() < 20:
            break
        src = P[m]
        dst = ref[idx[m]]
        cs, cd = src.mean(0), dst.mean(0)
        H = (src - cs).T @ (dst - cd)
        U, S, Vt = np.linalg.svd(H)
        R = Vt.T @ U.T
        if np.linalg.det(R) < 0:
            Vt[-1, :] *= -1
            R = Vt.T @ U.T
        ang = math.atan2(R[1, 0], R[0, 0])
        t = cd - R @ cs
        # compose with current transform
        c2, s2 = math.cos(dyaw), math.sin(dyaw)
        R0 = np.array([[c2, -s2], [s2, c2]])
        R_new = R @ R0
        dyaw = math.atan2(R_new[1, 0], R_new[0, 0])
        t0 = np.array([dx, dy])
        t_new = R @ t0 + t
        dx, dy = t_new
    a = dyaw
    c, s = math.cos(a), math.sin(a)
    Q = np.column_stack([c * P0[:, 0] - s * P0[:, 1] + dx, s * P0[:, 0] + c * P0[:, 1] + dy])
    dist, _ = tree.query(Q, k=1)
    return dx, dy, dyaw, float(np.median(dist)), float(np.percentile(dist, 90)), float((dist < 0.05).mean())


for idx in (40, 44, 48, 52, 55, 58, 62, 67):
    s = d[idx]
    P0 = np.asarray(s['pts'])
    base = s['base']
    # init: use robot base yaw change from first scan as dyaw guess? Try several inits.
    best = None
    for init_yaw in (0.0, -0.5, 0.5, math.radians(20), math.radians(-20), math.radians(40), math.radians(-40)):
        r = icp(P0, (0.0, 0.0, init_yaw))
        if best is None or r[3] < best[3]:
            best = r
    dx, dy, dyaw, med, p90, inl = best
    print('scan %2d t=%.2f base_yaw=%.1fdeg -> ICP(dx=%+.3fm dy=%+.3fm dyaw=%+.2fdeg) med=%.1fcm p90=%.1fcm inlier(<5cm)=%.0f%%' % (
        idx, s['stamp'] / 1e9, math.degrees(s['base'][2]), dx, dy, math.degrees(dyaw), med * 100, p90 * 100, inl * 100))

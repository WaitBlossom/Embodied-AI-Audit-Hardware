#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Global correlative match of the settled turn-test scan cloud against the stationary
reference cloud: search yaw + translation freely to find the true rigid offset between
what the robot saw after rotating vs the odom/map-frame transform used by SLAM."""
import json, math
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.signal import fftconvolve
from scipy.spatial import cKDTree

RES = 0.025
LIM = 3.2
N = int(2 * LIM / RES)
d = json.load(open('/tmp/turn_test.json'))
n_ref = sum(1 for s in d if s['phase'] == 'REF')
ref = np.asarray([p for s in d[:n_ref] for p in s['pts']], dtype=float)
tree = cKDTree(ref)


def raster(pts, sigma=1.5):
    img = np.zeros((N, N), dtype=np.float32)
    ix = np.clip(((pts[:, 0] + LIM) / RES).astype(int), 0, N - 1)
    iy = np.clip(((pts[:, 1] + LIM) / RES).astype(int), 0, N - 1)
    np.add.at(img, (ix, iy), 1.0)
    return gaussian_filter(img, sigma)


ref_img = raster(ref)


def match(pts, thetas_deg):
    best = None
    P0 = np.asarray(pts, dtype=float)
    for th in thetas_deg:
        a = math.radians(th)
        c, s = math.cos(a), math.sin(a)
        Q = np.column_stack([c * P0[:, 0] - s * P0[:, 1], s * P0[:, 0] + c * P0[:, 1]])
        img = raster(Q)
        corr = fftconvolve(ref_img, img[::-1, ::-1], mode='same')
        # peak gives shift of probe relative to ref: probe needs translation (dx,dy)
        k = np.unravel_index(np.argmax(corr), corr.shape)
        dx = (k[0] - N // 2) * RES
        dy = (k[1] - N // 2) * RES
        score = float(corr[k])
        if best is None or score > best[0]:
            best = (score, th, dx, dy)
    return best


def residual(pts, th, dx, dy):
    P = np.asarray(pts, dtype=float)
    a = math.radians(th)
    c, s = math.cos(a), math.sin(a)
    Q = np.column_stack([c * P[:, 0] - s * P[:, 1] + dx, s * P[:, 0] + c * P[:, 1] + dy])
    dist, _ = tree.query(Q, k=1)
    return float(np.median(dist)) * 100, float(np.percentile(dist, 90)) * 100, float((dist < 0.05).mean()) * 100


th_grid = np.arange(-130.0, 20.1, 1.0)
for idx in (40, 44, 48, 52, 55, 58, 62, 67):
    s = d[idx]
    sc, th, dx, dy = match(s['pts'], th_grid)
    # refine yaw
    sc2, th2, dx2, dy2 = match(s['pts'], np.arange(th - 1.0, th + 1.01, 0.1))
    if sc2 > sc:
        th, dx, dy = th2, dx2, dy2
    med, p90, inl = residual(s['pts'], th, dx, dy)
    odom_dyaw = math.degrees(s['base'][2] - d[0]['base'][2])
    print('scan %2d  odom_dyaw=%+7.2f deg | matched: dyaw=%+7.2f deg dx=%+.3f dy=%+.3f | residual med=%.1fcm p90=%.1fcm inlier=%.0f%%' % (
        idx, odom_dyaw, th, dx, dy, med, p90, inl))

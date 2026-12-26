#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在 2m multiview 图上做全局扫描配准（FFT 相关，0..360° × 平移），用于上电 odom 归零后重新定位。
用法: global_match_200.py [map.yaml]"""
import math, sys, time
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.signal import fftconvolve
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from map_geometry import map_geometry

MAP, OX, OY, RES = map_geometry(sys.argv[1] if len(sys.argv) > 1 else None)
SIG = 1.4
R = int(2.6 / RES) + 2

rclpy.init()
node = rclpy.create_node('gm200')
holder = []
node.create_subscription(LaserScan, '/scan_ros', lambda m: holder.append(m), 10)
t0 = time.time()
while time.time() - t0 < 8 and not holder:
    rclpy.spin_once(node, timeout_sec=0.1)
s = holder[-1]
P = []
for i, r in enumerate(s.ranges):
    if math.isfinite(r) and 0.12 < r < 2.5:
        a = s.angle_min + i * s.angle_increment
        P.append((r * math.cos(a), r * math.sin(a)))
P = np.asarray(P)
node.destroy_node(); rclpy.shutdown()
print('map', MAP, 'scan points', len(P))

a = np.array(Image.open(MAP))
h, w = a.shape
occ = (a < 100).astype(np.float32)
PAD = R + 2
M_pad = np.zeros((h + 2 * PAD, w + 2 * PAD), np.float32)
M_pad[PAD:PAD + h, PAD:PAD + w] = occ
M_s = gaussian_filter(M_pad, SIG)

res = []
for yaw in np.arange(0.0, 360.0, 2.0):
    c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    X = c * P[:, 0] - sn * P[:, 1]
    Y = sn * P[:, 0] + c * P[:, 1]
    tmpl = np.zeros((2 * R + 1, 2 * R + 1), np.float32)
    col = np.round(X / RES).astype(int) + R
    row = np.round(-Y / RES).astype(int) + R
    ok = (col >= 0) & (col <= 2 * R) & (row >= 0) & (row <= 2 * R)
    np.add.at(tmpl, (row[ok], col[ok]), 1.0)
    tmpl = gaussian_filter(tmpl, SIG)
    corr = fftconvolve(M_s, tmpl[::-1, ::-1], mode='same')
    k = np.unravel_index(np.argmax(corr), corr.shape)
    score = float(corr[k])
    row_m = k[0] - PAD
    col_m = k[1] - PAD
    x = OX + (col_m + 0.5) * RES
    y = OY + (h - 1 - row_m + 0.5) * RES
    res.append((score, yaw, x, y))
res.sort(reverse=True)
seen = []
for sc, yaw, x, y in res:
    if any(abs(((yaw - s0 + 180) % 360) - 180) < 10 and math.hypot(x - x0, y - y0) < 0.15 for s0, x0, y0 in seen):
        continue
    seen.append((yaw, x, y))
    print('score=%6.1f yaw=%5.1f x=%+.3f y=%+.3f' % (sc, yaw, x, y))
    if len(seen) >= 6:
        break

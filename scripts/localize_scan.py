#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对当前 /scan_ros 做局部扫描配准（基于 REALCAR_MAP 默认 multiview 图），与 AMCL 位姿对比。
用法: localize_scan.py x y yaw_deg"""
import math, sys, time
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from map_geometry import map_geometry

MAP, OX, OY, RES = map_geometry()
cx, cy, cyaw = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])

rclpy.init()
node = rclpy.create_node('loc_scan')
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

a = np.array(Image.open(MAP))
h, w = a.shape
occ = a < 100
dist = distance_transform_edt(~occ) * RES

def score(x, y, yaw_deg):
    c, sn = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    X = c * P[:, 0] - sn * P[:, 1] + x
    Y = sn * P[:, 0] + c * P[:, 1] + y
    col = np.floor((X - OX) / RES).astype(int)
    row = h - 1 - np.floor((Y - OY) / RES).astype(int)
    ok = (col >= 0) & (col < w) & (row >= 0) & (row < h)
    if ok.sum() < 20:
        return 0.0, 9.0
    d = dist[row[ok], col[ok]]
    return float(np.mean(d < 0.06)), float(np.median(d))

print('init  : (%.3f, %.3f, %.1f)  hit=%.2f med=%.1fcm' % ((cx, cy, cyaw) + score(cx, cy, cyaw)))
for step_xy, step_yaw in ((0.04, 2.0), (0.01, 0.5), (0.004, 0.2)):
    best = None
    for yaw in np.arange(cyaw - 3 * step_yaw, cyaw + 3.001 * step_yaw, step_yaw):
        for dx in np.arange(-3 * step_xy, 3.001 * step_xy, step_xy):
            for dy in np.arange(-3 * step_xy, 3.001 * step_xy, step_xy):
                hit, med = score(cx + dx, cy + dy, yaw)
                if best is None or (hit, -med) > (best[0], -best[1]):
                    best = (hit, med, cx + dx, cy + dy, yaw)
    cx, cy, cyaw = best[2], best[3], best[4]
print('refine: (%.3f, %.3f, %.1f)  hit=%.2f med=%.1fcm' % ((cx, cy, cyaw) + score(cx, cy, cyaw)))

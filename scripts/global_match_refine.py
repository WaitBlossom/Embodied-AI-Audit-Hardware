#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在候选位姿附近用 0.03 原图距离变换细化 (x,y,yaw)。"""
import math, time, sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan

MAP = '/home/lr/ProjectLab/realcar/maps/realcar_map.pgm'
OX, OY, RES = -3.0, -4.85, 0.03

rclpy.init()
node = rclpy.create_node('gm2')
holder = []
node.create_subscription(LaserScan, '/scan_ros', lambda m: holder.append(m), 10)
t0 = time.time()
while time.time() - t0 < 8 and not holder:
    rclpy.spin_once(node, timeout_sec=0.1)
s = holder[-1]
pts = []
for i, r in enumerate(s.ranges):
    if math.isfinite(r) and 0.12 < r < 2.5:
        a = s.angle_min + i * s.angle_increment
        pts.append((r * math.cos(a), r * math.sin(a)))
P = np.asarray(pts)
node.destroy_node(); rclpy.shutdown()

a = np.array(Image.open(MAP))
h, w = a.shape
occ = (a < 100)
dist = distance_transform_edt(~occ)   # 到最近 occupied 的距离（像素）

def score(x, y, yaw_deg):
    c, sn = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    X = c * P[:, 0] - sn * P[:, 1] + x
    Y = sn * P[:, 0] + c * P[:, 1] + y
    col = np.round((X - OX) / RES - 0.5).astype(int)
    row = np.round(h - 1 - ((Y - OY) / RES - 0.5)).astype(int)
    ok = (col >= 0) & (col < w) & (row >= 0) & (row < h)
    d = dist[row[ok], col[ok]] * RES
    return float(np.mean(d < 0.08)), float(np.median(d))

# 从候选出发多轮逐级细化
cx = float(sys.argv[1]) if len(sys.argv) > 1 else 0.325
cy = float(sys.argv[2]) if len(sys.argv) > 2 else -1.975
cyaw = float(sys.argv[3]) if len(sys.argv) > 3 else 262.0
for step_xy, step_yaw in ((0.02, 1.0), (0.005, 0.25), (0.0025, 0.1)):
    best = None
    for yaw in np.arange(cyaw - 3 * step_yaw, cyaw + 3.001 * step_yaw, step_yaw):
        for dx in np.arange(-3 * step_xy, 3.001 * step_xy, step_xy):
            for dy in np.arange(-3 * step_xy, 3.001 * step_xy, step_xy):
                hit, med = score(cx + dx, cy + dy, yaw)
                if best is None or (hit, -med) > (best[0], -best[1]):
                    best = (hit, med, cx + dx, cy + dy, yaw)
    cx, cy, cyaw = best[2], best[3], best[4]
    print('step xy=%.4f yaw=%.2f -> hit=%.3f med=%.1fcm  x=%+.4f y=%+.4f yaw=%+.2f' % (
        step_xy, step_yaw, best[0], best[1] * 100, cx, cy, cyaw))

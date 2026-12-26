#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""调试：对给定位姿，分别用 0.03 原图和 0.05 图计算扫描点到最近 occupied 的距离。"""
import math, time
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan

OX, OY = -3.0, -4.85
rclpy.init()
node = rclpy.create_node('dbg')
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

for path, res in (('/home/lr/ProjectLab/realcar/maps/realcar_map.pgm', 0.03),
                  ('/home/lr/ProjectLab/realcar/maps/realcar_map_005.pgm', 0.05)):
    a = np.array(Image.open(path))
    h, w = a.shape
    ys, xs = np.where(a < 100)
    W = np.column_stack([OX + (xs + 0.5) * res, OY + (h - 1 - ys + 0.5) * res])
    tree = cKDTree(W)
    for (x, y, yaw) in ((0.915, -3.060, 25.5), (0.945, -2.820, 53.0)):
        c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        Q = np.column_stack([x + c * P[:, 0] - sn * P[:, 1], y + sn * P[:, 0] + c * P[:, 1]])
        d, _ = tree.query(Q, k=1)
        print('%s res=%.2f pose=(%.3f,%.3f,%.1f): med=%.1fcm hit<8cm=%.0f%%' % (
            path.split('/')[-1], res, x, y, yaw, np.median(d) * 100, (d < 0.08).mean() * 100))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用射线投射(raycast)得分在两个候选位姿附近做精细搜索：对每束激光沿地图找第一个 occupied 栅格，
与实测距离比较，命中(<0.10m)比例越高越可信。"""
import math, time
import numpy as np
from PIL import Image
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan

MAP = '/home/lr/ProjectLab/realcar/maps/realcar_map_005.pgm'
OX, OY, RES = -3.0, -4.85, 0.05

rclpy.init()
node = rclpy.create_node('gmr')
holder = []
node.create_subscription(LaserScan, '/scan_ros', lambda m: holder.append(m), 10)
t0 = time.time()
while time.time() - t0 < 8 and not holder:
    rclpy.spin_once(node, timeout_sec=0.1)
s = holder[-1]
beams = []   # (angle_world_offset_in_laser_frame, range)
for i, r in enumerate(s.ranges):
    if math.isfinite(r) and 0.12 < r < 2.5:
        beams.append((s.angle_min + i * s.angle_increment, r))
node.destroy_node(); rclpy.shutdown()
print('beams:', len(beams))

a = np.array(Image.open(MAP))
h, w = a.shape
occ = a < 100

def ray_first_hit(x0, y0, ang, max_d=2.8, step=0.02):
    c, sn = math.cos(ang), math.sin(ang)
    d = 0.05
    while d < max_d:
        wx = x0 + c * d; wy = y0 + sn * d
        col = int((wx - OX) / RES); row = h - 1 - int((wy - OY) / RES)
        if 0 <= col < w and 0 <= row < h:
            if occ[row, col]:
                return d
        else:
            return None
        d += step
    return None

def eval_pose(x, y, yaw_deg):
    yaw = math.radians(yaw_deg)
    hits = 0; tot = 0; errs = []
    for (a_rel, r) in beams:
        e = ray_first_hit(x, y, yaw + a_rel)
        tot += 1
        if e is not None and abs(e - r) < 0.10:
            hits += 1
        if e is not None:
            errs.append(abs(e - r))
    return hits / tot, (float(np.median(errs)) if errs else 9.0)

cands = [(1.025, -2.900, 54.0), (0.875, -3.100, 25.5)]
for (bx, by, byaw) in cands:
    best = None
    for yaw in np.arange(byaw - 5.0, byaw + 5.01, 0.5):
        for dx in np.arange(-0.08, 0.081, 0.04):
            for dy in np.arange(-0.08, 0.081, 0.04):
                sc, med = eval_pose(bx + dx, by + dy, yaw)
                if best is None or sc > best[0]:
                    best = (sc, med, bx + dx, by + dy, yaw)
    print('cand (%.3f,%.3f,%.0f) -> hit=%.2f med_err=%.3fm  at x=%+.3f y=%+.3f yaw=%+.1f' % (
        bx, by, byaw, best[0], best[1], best[2], best[3], best[4]))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把当前 /scan_ros 点云按给定 (x,y,yaw_deg) 画到 0.03 原图/0.05 图上，生成对比图。
用法: overlay_pose.py name x y yaw_deg [map.pgm]"""
import math, sys, time
import numpy as np
from PIL import Image, ImageDraw
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan

name = sys.argv[1]
x, y, yaw_deg = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
MAP = sys.argv[5] if len(sys.argv) > 5 else '/home/lr/ProjectLab/realcar/maps/realcar_map_005.pgm'
OUT = '/mnt/d/ClaudeCode/projects/ProLab/maps/ov_%s.png' % name
# 地图元数据（0.03 原图 / 0.05 图相同 origin=-3,-4.85）
OX, OY = -3.0, -4.85
a = np.array(Image.open(MAP))
RES = 0.05 if '005' in MAP else 0.03

rclpy.init()
node = rclpy.create_node('ov')
holder = []
node.create_subscription(LaserScan, '/scan_ros', lambda m: holder.append(m), 10)
t0 = time.time()
while time.time() - t0 < 8 and not holder:
    rclpy.spin_once(node, timeout_sec=0.1)
s = holder[-1]
node.destroy_node(); rclpy.shutdown()

h, w = a.shape
sc = 8
im = Image.new('RGB', (w * sc, h * sc), (255, 255, 255))
dic = ImageDraw.Draw(im)
px = a.tolist()
for r in range(h):
    for c in range(w):
        v = px[r][c]
        col = (0, 0, 0) if v < 100 else ((200, 200, 200) if v == 205 else (255, 255, 255))
        dic.rectangle([c * sc, r * sc, (c + 1) * sc - 1, (r + 1) * sc - 1], fill=col)

yaw = math.radians(yaw_deg)
c, sn = math.cos(yaw), math.sin(yaw)
for i, rr in enumerate(s.ranges):
    if not math.isfinite(rr) or rr < 0.12 or rr > 2.5:
        continue
    ang = s.angle_min + i * s.angle_increment
    lx, ly = rr * math.cos(ang), rr * math.sin(ang)
    wx = x + c * lx - sn * ly
    wy = y + sn * lx + c * ly
    col = (wx - OX) / RES
    row = h - (wy - OY) / RES
    X, Y = col * sc, row * sc
    dic.ellipse([X - 3, Y - 3, X + 3, Y + 3], fill=(255, 0, 0))
rx = (x - OX) / RES * sc
ry = h * sc - (y - OY) / RES * sc
dic.ellipse([rx - 7, ry - 7, rx + 7, ry + 7], fill=(0, 160, 0))
dic.line([(rx, ry), (rx + c * 60, ry - sn * 60)], fill=(0, 160, 0), width=4)
im.save(OUT)
print('saved', OUT, 'map', MAP)

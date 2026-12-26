#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""验证 AMCL 定位：把最新 /scan_ros 用 TF map->laser_frame 变到 map 系，看与地图静态障碍的吻合度。"""
import math, time, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
import rclpy
from rclpy.node import Node
from rclpy.duration import Duration
from sensor_msgs.msg import LaserScan
import tf2_ros

MAP = '/home/lr/ProjectLab/realcar/maps/realcar_map_005.pgm'
OUT = '/mnt/d/ClaudeCode/projects/ProLab/maps/amcl_check.png'
OX, OY, RES = -3.0, -4.85, 0.05


def quat_yaw(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


class P(Node):
    def __init__(self):
        super().__init__('verify_amcl')
        from geometry_msgs.msg import PoseWithCovarianceStamped
        self.scan = None
        self.pose = None
        self.create_subscription(LaserScan, '/scan_ros', self.cb, 10)
        self.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', self.pcb, 10)

    def cb(self, m):
        self.scan = m

    def pcb(self, m):
        self.pose = m


def main():
    a = np.array(Image.open(MAP))
    h, w = a.shape
    occ = a < 100
    ys, xs = np.where(occ)
    pts = np.column_stack([OX + (xs + 0.5) * RES, OY + (h - 1 - ys + 0.5) * RES])
    tree = cKDTree(pts)

    rclpy.init()
    n = P()
    t0 = time.time()
    while time.time() - t0 < 10 and (n.scan is None or n.pose is None):
        rclpy.spin_once(n, timeout_sec=0.1)
    if n.scan is None or n.pose is None:
        print('no scan or no amcl_pose'); return
    # map->base from amcl_pose，再乘静态 base->laser (-0.005, +0.005, yaw 0)
    tyaw = quat_yaw(n.pose.pose.pose.orientation)
    bx, by = n.pose.pose.pose.position.x, n.pose.pose.pose.position.y
    lx, ly = -0.005, 0.005
    tx = bx + math.cos(tyaw) * lx - math.sin(tyaw) * ly
    ty = by + math.sin(tyaw) * lx + math.cos(tyaw) * ly
    yaw = tyaw
    s = n.scan
    c, sn = math.cos(yaw), math.sin(yaw)
    P2 = []
    for i, r in enumerate(s.ranges):
        if not math.isfinite(r) or r < 0.12 or r > 2.5:
            continue
        ang = s.angle_min + i * s.angle_increment
        x, y = r * math.cos(ang), r * math.sin(ang)
        P2.append((tx + c * x - sn * y, ty + sn * x + c * y))
    P2 = np.array(P2)
    d, _ = tree.query(P2, k=1)
    print('laser pose in map: x=%.3f y=%.3f yaw=%.1f' % (tx, ty, math.degrees(yaw)))
    print('scan points=%d  NN to map-occupied: median=%.1f cm  p90=%.1f cm  inlier(<10cm)=%.0f%%' % (
        len(P2), np.median(d) * 100, np.percentile(d, 90) * 100, (d < 0.1).mean() * 100))

    # overlay
    sc = 8
    im = Image.new('RGB', (w * sc, h * sc), (255, 255, 255))
    dic = ImageDraw.Draw(im)
    px = a.tolist()
    for r in range(h):
        for cc in range(w):
            v = px[r][cc]
            col = (0, 0, 0) if v < 100 else ((190, 190, 190) if v == 205 else (255, 255, 255))
            dic.rectangle([cc * sc, r * sc, (cc + 1) * sc - 1, (r + 1) * sc - 1], fill=col)
    for (x, y) in P2:
        cx = (x - OX) / RES
        cy = h - (y - OY) / RES
        X, Y = cx * sc, cy * sc
        dic.ellipse([X - 3, Y - 3, X + 3, Y + 3], fill=(255, 0, 0))
    # robot
    rx = (tx - OX) / RES * sc
    ry = h * sc - (ty - OY) / RES * sc
    dic.ellipse([rx - 6, ry - 6, rx + 6, ry + 6], fill=(0, 160, 0))
    dic.line([(rx, ry), (rx + math.cos(yaw) * 50, ry - math.sin(yaw) * 50)], fill=(0, 160, 0), width=4)
    im.save(OUT)
    print('saved', OUT)


if __name__ == '__main__':
    main()

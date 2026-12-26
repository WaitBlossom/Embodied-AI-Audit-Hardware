#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""离线全局扫描匹配：用当前 /scan_ros 在静态地图里找最佳位姿 (x,y,yaw)，作为 AMCL 初始位姿。"""
import math, time
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.signal import fftconvolve
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan

MAP = '/home/lr/ProjectLab/realcar/maps/realcar_map_005.pgm'
OX, OY, RES = -3.0, -4.85, 0.05
R = int(2.6 / RES) + 2          # 模板半宽（像素）
SIG = 1.2


def make_template(P, yaw_deg):
    """返回 (2R+1,2R+1) 模板：机器人位于中心像素 (R,R)，点向四周展开。
    col 向右 = +x, row 向上 = +y，与地图像素一致（row 0 = y_max）。"""
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    X = c * P[:, 0] - s * P[:, 1]
    Y = s * P[:, 0] + c * P[:, 1]
    t = np.zeros((2 * R + 1, 2 * R + 1), np.float32)
    col = np.round(X / RES).astype(int) + R
    row = np.round(-Y / RES).astype(int) + R
    ok = (col >= 0) & (col <= 2 * R) & (row >= 0) & (row <= 2 * R)
    np.add.at(t, (row[ok], col[ok]), 1.0)
    return gaussian_filter(t, SIG)


def build_corr_func(M_pad):
    def f(t):
        # 相关：M_pad 与模板 t 对齐；结果图与 M_pad 同尺寸，峰位置 = 模板中心对齐到的 map 像素
        return fftconvolve(M_pad, t[::-1, ::-1], mode='same')
    return f


def main():
    # --- 合成自检 ---
    M = np.zeros((31, 41), np.float32); M[10, 20] = 1.0
    tp = np.zeros((2 * R + 1, 2 * R + 1), np.float32); tp[R + 3, R - 4] = 1.0   # 点位于 robot 像素偏移 (dr=-4, dc=+3)
    c = fftconvolve(M, tp[::-1, ::-1], mode='same')
    k = np.unravel_index(np.argmax(c), c.shape)
    print('self-test peak row=%d col=%d (expect row=%d col=%d)' % (k[0], k[1], 10 + 3, 20 - 4))

    rclpy.init()
    node = rclpy.create_node('gm_scan')
    holder = []
    node.create_subscription(LaserScan, '/scan_ros', lambda m: holder.append(m), 10)
    t0 = time.time()
    while time.time() - t0 < 8 and not holder:
        rclpy.spin_once(node, timeout_sec=0.1)
    if not holder:
        print('no scan'); return
    s = holder[-1]
    pts = []
    for i, r in enumerate(s.ranges):
        if math.isfinite(r) and 0.12 < r < 2.5:
            a = s.angle_min + i * s.angle_increment
            pts.append((r * math.cos(a), r * math.sin(a)))
    P = np.asarray(pts)
    print('scan points:', len(P))
    node.destroy_node(); rclpy.shutdown()

    a = np.array(Image.open(MAP))
    h, w = a.shape
    occ = (a < 100).astype(np.float32)
    PAD = R + 2
    M_pad = np.zeros((h + 2 * PAD, w + 2 * PAD), np.float32)
    M_pad[PAD:PAD + h, PAD:PAD + w] = occ
    M_s = gaussian_filter(M_pad, SIG)

    res = []
    for yaw in np.arange(0.0, 360.0, 2.0):
        tmpl = make_template(P, yaw)
        corr = fftconvolve(M_s, tmpl[::-1, ::-1], mode='same')
        k = np.unravel_index(np.argmax(corr), corr.shape)
        score = float(corr[k])
        # 峰位置 (row_m, col_m) 是机器人中心在 M_pad 中的像素
        row_m = k[0] - PAD        # 在原始地图中的行
        col_m = k[1] - PAD        # 在原始地图中的列
        x = OX + (col_m + 0.5) * RES
        y = OY + (h - 1 - row_m + 0.5) * RES
        res.append((score, yaw, x, y))
    res.sort(reverse=True)
    for sc, yaw, x, y in res[:10]:
        print('score=%6.2f  yaw=%6.1f  x=%+.3f  y=%+.3f' % (sc, yaw, x, y))


if __name__ == '__main__':
    main()

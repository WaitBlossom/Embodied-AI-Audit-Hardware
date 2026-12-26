#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Direct experiment: rotate in place via /cmd_vel, compare odom yaw change with the
true rotation measured from raw laser scans in the laser/body frame (no TF involved)."""
import math, os, sys, time, threading
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.signal import fftconvolve
import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist


def quat_to_yaw(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


class Exp(Node):
    def __init__(self):
        super().__init__('exp_rot_sign')
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.create_subscription(LaserScan, '/scan_ros', self.on_scan, 10)
        self.create_subscription(Odometry, '/odom_ros', self.on_odom, 50)
        self.scans = []
        self.odoms = []
        self.lock = threading.Lock()
        self.collect = False

    def on_scan(self, m):
        if not self.collect:
            return
        a = m.angle_min
        inc = m.angle_increment
        pts = []
        for i, r in enumerate(m.ranges):
            if math.isfinite(r) and 0.12 < r < 2.5:
                pts.append((r * math.cos(a + i * inc), r * math.sin(a + i * inc)))
        with self.lock:
            self.scans.append(pts)

    def on_odom(self, m):
        if not self.collect:
            return
        with self.lock:
            self.odoms.append(quat_to_yaw(m.pose.pose.orientation))

    def cmd(self, wz):
        t = Twist()
        t.angular.z = float(wz)
        self.pub.publish(t)


RES, LIM = 0.025, 3.2
N = int(2 * LIM / RES)


def raster(pts, sigma=1.5):
    img = np.zeros((N, N), dtype=np.float32)
    P = np.asarray(pts, dtype=float)
    ix = np.clip(((P[:, 0] + LIM) / RES).astype(int), 0, N - 1)
    iy = np.clip(((P[:, 1] + LIM) / RES).astype(int), 0, N - 1)
    np.add.at(img, (ix, iy), 1.0)
    return gaussian_filter(img, sigma)


def main():
    rclpy.init()
    n = Exp()
    ex = MultiThreadedExecutor(num_threads=3)
    ex.add_node(n)
    threading.Thread(target=ex.spin, daemon=True).start()
    time.sleep(1.5)

    n.collect = True
    t0 = time.time()
    while time.time() - t0 < 2.0:          # stationary reference
        n.cmd(0.0); time.sleep(0.03)
    with n.lock:
        n_ref = len(n.scans)
        yaw0 = n.odoms[-1] if n.odoms else 0.0
    WZ = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
    DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
    t1 = time.time()
    while time.time() - t1 < DUR:          # rotate CCW (wz > 0)
        n.cmd(WZ); time.sleep(0.03)
    for _ in range(5):
        n.cmd(0.0); time.sleep(0.03)
    time.sleep(2.0)                        # settle
    t2 = time.time()
    while time.time() - t2 < 2.0:          # stationary final
        n.cmd(0.0); time.sleep(0.03)
    n.collect = False
    time.sleep(0.2)
    with n.lock:
        scans = list(n.scans)
        odoms = list(n.odoms)

    print('scans=%d (ref=%d) odom msgs=%d' % (len(scans), n_ref, len(odoms)))
    dy_odom = math.degrees(math.atan2(math.sin(odoms[-1] - odoms[0]), math.cos(odoms[-1] - odoms[0])))
    print('odom yaw change: %+.2f deg (commanded wz=%+.2f for %.1fs -> expected %+.1f deg)' % (
        dy_odom, WZ, DUR, math.degrees(WZ * DUR)))

    ref = [p for s in scans[:max(1, n_ref // 2)] for p in s]
    fin = [p for s in scans[-max(1, n_ref // 2):] for p in s]
    ref_img = raster(ref)
    best = None
    for th in np.arange(-90.0, 90.01, 0.5):
        a = math.radians(th)
        c, s = math.cos(a), math.sin(a)
        P = np.asarray(fin, dtype=float)
        Q = np.column_stack([c * P[:, 0] - s * P[:, 1], s * P[:, 0] + c * P[:, 1]])
        img = raster(Q)
        corr = fftconvolve(ref_img, img[::-1, ::-1], mode='same')
        k = np.unravel_index(np.argmax(corr), corr.shape)
        sc = float(corr[k])
        if best is None or sc > best[0]:
            best = (sc, th, (k[0] - N // 2) * RES, (k[1] - N // 2) * RES)
    sc, th, dx, dy = best
    # residual
    from scipy.spatial import cKDTree
    tree = cKDTree(np.asarray(ref))
    a = math.radians(th); c, s = math.cos(a), math.sin(a)
    P = np.asarray(fin)
    Q = np.column_stack([c * P[:, 0] - s * P[:, 1], s * P[:, 0] + c * P[:, 1]])
    d, _ = tree.query(Q, k=1)
    print('laser-measured true rotation (align after->before in body frame): %+.2f deg  (shift dx=%+.3f dy=%+.3f)' % (th, dx, dy))
    print('residual med=%.1f cm p90=%.1f cm inlier(<5cm)=%.0f%%' % (
        np.median(d) * 100, np.percentile(d, 90) * 100, (d < 0.05).mean() * 100))
    if abs(th) > 5.0:
        print('RATIO odom/true = %.4f' % (dy_odom / th))
    sys.stdout.flush()
    os._exit(0)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Turning test: rotate in place via /cmd_vel, transform each /scan_ros into map frame
using TF map->laser_frame at the scan timestamp, and measure how stable the map-frame
laser points are versus the stationary reference scans.
Callbacks run in a background executor thread; TF lookups happen in the main thread so
no scan is dropped while waiting for a transform."""
import math
import sys
import threading
import time

import rclpy
from rclpy.node import Node
from rclpy.duration import Duration
from rclpy.executors import MultiThreadedExecutor
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist
import tf2_ros

CELL = 0.15


def quat_to_yaw(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def transform_points(ang_min, inc, ranges, tf):
    tx, ty = tf.transform.translation.x, tf.transform.translation.y
    yaw = quat_to_yaw(tf.transform.rotation)
    c, s = math.cos(yaw), math.sin(yaw)
    pts = []
    for i, r in enumerate(ranges):
        if not math.isfinite(r) or r < 0.12 or r > 2.5:
            continue
        ang = ang_min + i * inc
        x = r * math.cos(ang)
        y = r * math.sin(ang)
        pts.append((tx + c * x - s * y, ty + s * x + c * y))
    return pts


def make_grid(pts, cell=CELL):
    g = {}
    for x, y in pts:
        g.setdefault((int(math.floor(x / cell)), int(math.floor(y / cell))), []).append((x, y))
    return g


def nn_dist(g, x, y, cell=CELL):
    cx, cy = int(math.floor(x / cell)), int(math.floor(y / cell))
    best = 1e9
    for dx in (-2, -1, 0, 1, 2):
        for dy in (-2, -1, 0, 1, 2):
            for (px, py) in g.get((cx + dx, cy + dy), ()):
                d = math.hypot(px - x, py - y)
                if d < best:
                    best = d
    return best


def pct(v, p):
    s = sorted(v)
    return s[min(len(s) - 1, int(p * len(s)))] if s else 0.0


class Tester(Node):
    def __init__(self):
        super().__init__('turn_stability')
        self.buf = tf2_ros.Buffer()
        self.tl = tf2_ros.TransformListener(self.buf, self)
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.create_subscription(LaserScan, '/scan_ros', self.on_scan, 10)
        self.create_subscription(Odometry, '/odom_ros', self.on_odom, 50)
        self.pending = []   # (arrival, stamp, frame, ang_min, inc, ranges)
        self.done = []      # (arrival, stamp, pts or None, err)
        self.odom = []      # (arrival, yaw)
        self.lock = threading.Lock()
        self.collect = False

    def now(self):
        return self.get_clock().now().nanoseconds

    def on_scan(self, m):
        if not self.collect:
            return
        st = int(m.header.stamp.sec) * 10**9 + int(m.header.stamp.nanosec)
        with self.lock:
            self.pending.append((self.now(), st, m.header.frame_id, m.angle_min, m.angle_increment, list(m.ranges)))

    def on_odom(self, m):
        if not self.collect:
            return
        with self.lock:
            self.odom.append((self.now(), quat_to_yaw(m.pose.pose.orientation)))

    def cmd(self, vx, wz):
        t = Twist()
        t.linear.x = float(vx)
        t.angular.z = float(wz)
        self.pub.publish(t)

    def drain(self):
        with self.lock:
            todo = self.pending
            self.pending = []
        for (arr, st, frame, amin, inc, ranges) in todo:
            pts, err = None, ''
            try:
                from builtin_interfaces.msg import Time as RosTime
                tt = rclpy.time.Time(nanoseconds=st)
                tf = self.buf.lookup_transform('map', frame, tt, Duration(seconds=1.5))
                pts = transform_points(amin, inc, ranges, tf)
            except Exception as e:
                err = str(e)[:120]
            with self.lock:
                self.done.append((arr, st, pts, err))


def main():
    rclpy.init()
    n = Tester()
    ex = MultiThreadedExecutor(num_threads=4)
    ex.add_node(n)
    th = threading.Thread(target=ex.spin, daemon=True)
    th.start()
    time.sleep(1.0)

    WZ = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
    T_REF = 3.0
    T_TURN = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0
    T_SETTLE = 2.0

    t0 = time.time()
    n.collect = True
    while time.time() - t0 < T_REF:
        n.cmd(0.0, 0.0)
        time.sleep(0.02)
        n.drain()
    with n.lock:
        n_ref = len(n.done)
    print('stationary reference %.1fs: %d scans' % (T_REF, n_ref))

    print('rotating %.1fs at wz=%.2f ...' % (T_TURN, WZ))
    ts = time.time()
    while time.time() - ts < T_TURN:
        n.cmd(0.0, WZ)
        time.sleep(0.02)
        n.drain()
    for _ in range(5):
        n.cmd(0.0, 0.0)
        time.sleep(0.03)
    t_stop = time.time()
    yaw_at_stop = n.odom[-1][1] if n.odom else 0.0
    with n.lock:
        n_turn = len(n.done)
    while time.time() - t_stop < T_SETTLE:
        n.cmd(0.0, 0.0)
        time.sleep(0.02)
        n.drain()
    n.collect = False
    time.sleep(0.3)
    n.drain()
    time.sleep(0.2)

    with n.lock:
        done = list(n.done)
        odom = list(n.odom)

    ok = [s for s in done if s[2]]
    print('scans total=%d ok=%d fail=%d  (ref=%d, turn+settle=%d)' % (
        len(done), len(ok), len(done) - len(ok), n_ref, len(done) - n_ref))
    for s in done:
        if s[3]:
            print('  TF fail:', s[3])

    if len(odom) >= 2:
        y0 = odom[0][1]
        y1 = odom[-1][1]
        dy = math.atan2(math.sin(y1 - y0), math.cos(y1 - y0))
        print('odom yaw change over whole test: %.1f deg (%.2f rad), odom msgs=%d' % (math.degrees(dy), dy, len(odom)))

    ref_pts = []
    for s in ok[:n_ref]:
        ref_pts.extend(s[2])
    if not ref_pts:
        print('no reference points')
        return
    grid = make_grid(ref_pts)
    print('reference points: %d (cells %d)' % (len(ref_pts), len(grid)))

    print('--- per-scan stability: map-frame NN distance to stationary reference ---')
    print(' idx  phase   npts   med_cm  p90_cm  max_cm')
    turn_med = []
    for idx, s in enumerate(ok):
        phase = 'REF' if idx < n_ref else 'TURN'
        d = [nn_dist(grid, x, y) for (x, y) in s[2]]
        d = [v for v in d if v < 0.9]
        if not d:
            continue
        med, p90, mx = pct(d, .5) * 100, pct(d, .9) * 100, max(d) * 100
        if phase == 'TURN':
            turn_med.append(med)
        print('%4d  %s  %5d   %5.1f   %5.1f  %5.1f' % (idx, phase, len(s[2]), med, p90, mx))
    if turn_med:
        print('TURN-phase median NN distance: p50=%.1f cm p90=%.1f cm max=%.1f cm (n=%d scans)' % (
            pct(turn_med, .5), pct(turn_med, .9), max(turn_med), len(turn_med)))
    n.collect = False
    n.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

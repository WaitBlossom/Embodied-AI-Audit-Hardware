#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Turn test v2: rotate in place, record scans in map frame + robot pose, then analyze:
  - per-scan NN distance to stationary reference (raw)
  - best-fit yaw correction about the robot pose that aligns each scan to reference
  - consecutive-scan NN distance
  - robot pose in map frame vs odom yaw (map->odom correction trend)
"""
import faulthandler
import json
import math
import os
import sys
import threading
import time

import numpy as np
from scipy.spatial import cKDTree

import rclpy
from rclpy.node import Node
from rclpy.duration import Duration
from rclpy.executors import MultiThreadedExecutor
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist
import tf2_ros


def quat_to_yaw(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def pct(v, p):
    s = sorted(v)
    return s[min(len(s) - 1, int(p * len(s)))] if s else 0.0


class Tester(Node):
    def __init__(self):
        super().__init__('turn_stability2')
        self.buf = tf2_ros.Buffer()
        self.tl = tf2_ros.TransformListener(self.buf, self)
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.create_subscription(LaserScan, '/scan_ros', self.on_scan, 10)
        self.create_subscription(Odometry, '/odom_ros', self.on_odom, 50)
        self.pending = []
        self.done = []
        self.odom = []   # (arrival, stamp, x, y, yaw)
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
        st = int(m.header.stamp.sec) * 10**9 + int(m.header.stamp.nanosec)
        p = m.pose.pose.position
        with self.lock:
            self.odom.append((self.now(), st, p.x, p.y, quat_to_yaw(m.pose.pose.orientation)))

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
            rec = {'arr': arr, 'stamp': st, 'ok': False, 'err': ''}
            try:
                tt = rclpy.time.Time(nanoseconds=st)
                tf = self.buf.lookup_transform('map', frame, tt, Duration(seconds=1.5))
                tx, ty = tf.transform.translation.x, tf.transform.translation.y
                yaw = quat_to_yaw(tf.transform.rotation)
                c, s = math.cos(yaw), math.sin(yaw)
                pts = []
                for i, r in enumerate(ranges):
                    if not math.isfinite(r) or r < 0.12 or r > 2.5:
                        continue
                    ang = amin + i * inc
                    x = r * math.cos(ang)
                    y = r * math.sin(ang)
                    pts.append([tx + c * x - s * y, ty + s * x + c * y])
                rec['pts'] = pts
                # robot pose in map frame
                tfb = self.buf.lookup_transform('map', 'base_footprint', tt, Duration(seconds=1.0))
                rec['base'] = [tfb.transform.translation.x, tfb.transform.translation.y,
                               quat_to_yaw(tfb.transform.rotation)]
                rec['ok'] = True
            except Exception as e:
                rec['err'] = str(e)[:120]
            with self.lock:
                self.done.append(rec)


def best_yaw_align(pts, ref_tree, pivot, rng=(-12.0, 12.0)):
    """Find yaw (deg) about pivot that minimizes median NN distance of pts to reference."""
    P = np.asarray(pts)
    rx, ry = pivot

    def cost(deg):
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        dx, dy = P[:, 0] - rx, P[:, 1] - ry
        X = rx + c * dx - s * dy
        Y = ry + s * dx + c * dy
        d, _ = ref_tree.query(np.column_stack([X, Y]), k=1)
        return float(np.median(d)), float(np.percentile(d, 90))

    best = None
    d = rng[0]
    while d <= rng[1] + 1e-9:
        m, p90 = cost(d)
        if best is None or m < best[0]:
            best = (m, d, p90)
        d += 0.5
    # refine
    d0 = best[1]
    d = d0 - 0.5
    while d <= d0 + 0.5 + 1e-9:
        m, p90 = cost(d)
        if m < best[0]:
            best = (m, d, p90)
        d += 0.05
    return best


def main():
    faulthandler.dump_traceback_later(25, repeat=True, file=sys.stderr)
    rclpy.init()
    n = Tester()
    ex = MultiThreadedExecutor(num_threads=4)
    ex.add_node(n)
    threading.Thread(target=ex.spin, daemon=True).start()
    time.sleep(1.0)

    WZ = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
    T_REF = 3.0
    T_TURN = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0
    T_SETTLE = 2.5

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
    with n.lock:
        n_at_stop = len(n.done)
    while time.time() - t_stop < T_SETTLE:
        n.cmd(0.0, 0.0)
        time.sleep(0.02)
        n.drain()
    n.collect = False
    time.sleep(0.4)
    n.drain()
    time.sleep(0.2)

    with n.lock:
        done = list(n.done)
        odom = list(n.odom)

    ok = [s for s in done if s['ok']]
    print('scans total=%d ok=%d fail=%d (ref=%d, turn=%d, settle=%d)' % (
        len(done), len(ok), len(done) - len(ok), n_ref, n_at_stop - n_ref, len(done) - n_at_stop))
    for s in done:
        if not s['ok']:
            print('  TF fail:', s['err'])

    ref_pts = []
    for s in ok[:n_ref]:
        ref_pts.extend(s['pts'])
    ref = np.asarray(ref_pts)
    tree = cKDTree(ref)
    print('reference points: %d' % len(ref))

    if len(odom) >= 2:
        dy = math.atan2(math.sin(odom[-1][4] - odom[0][4]), math.cos(odom[-1][4] - odom[0][4]))
        print('odom yaw change: %.1f deg' % math.degrees(dy))

    print('idx phase  npts  raw_med raw_p90 | best_dyaw  aligned_med aligned_p90 | robot_map(x,y,yaw) | odom_yaw')
    prev = None
    rows = []
    for idx, s in enumerate(ok):
        phase = 'REF' if idx < n_ref else ('TURN' if idx < n_at_stop else 'SETL')
        P = np.asarray(s['pts'])
        d, _ = tree.query(P, k=1)
        raw_med, raw_p90 = float(np.median(d)), float(np.percentile(d, 90))
        pivot = (s['base'][0], s['base'][1])
        m, dyaw, p90a = best_yaw_align(s['pts'], tree, pivot)
        consec = ''
        if prev is not None:
            dd, _ = cKDTree(prev).query(P, k=1)
            consec = '%.1f' % (float(np.median(dd)) * 100)
        prev = P
        rows.append((idx, phase, raw_med, raw_p90, dyaw, m, p90a, consec, s['base']))
        print('%3d %s %5d  %5.1f  %5.1f | %+6.2f   %6.1f   %6.1f | (%+.3f,%+.3f,%+.1fdeg) | %s' % (
            idx, phase, len(P), raw_med * 100, raw_p90 * 100, dyaw, m * 100, p90a * 100,
            s['base'][0], s['base'][1], math.degrees(s['base'][2]), consec))

    # map->odom yaw correction: robot map yaw - interpolated odom yaw at same time
    if odom:
        o_t = np.array([o[0] for o in odom])
        o_yaw = np.array([o[4] for o in odom])
        print('--- map->base yaw minus odom yaw (map<-odom correction, deg) ---')
        out = []
        for s in ok:
            j = int(np.argmin(np.abs(o_t - s['arr'])))
            corr = math.degrees(s['base'][2] - o_yaw[j])
            corr = math.degrees(math.atan2(math.sin(math.radians(corr)), math.cos(math.radians(corr))))
            out.append((s['arr'], corr, s['base'][0], s['base'][1]))
        c0 = out[0][1]
        for k in range(0, len(out), max(1, len(out) // 16)):
            print('  t=%+.2fs corr=%+.2f deg  robot=(%+.3f,%+.3f)' % (
                (out[k][0] - out[0][0]) / 1e9, out[k][1] - c0, out[k][2], out[k][3]))
        print('  last  corr=%+.2f deg (delta %.2f deg) robot=(%+.3f,%+.3f)' % (
            out[-1][1] - c0, out[-1][1] - out[0][1], out[-1][2], out[-1][3]))

    dump = [{'idx': i, 'phase': r[1], 'pts': ok[i]['pts'], 'base': ok[i]['base'], 'stamp': ok[i]['stamp']} for i, r in enumerate(rows)]
    with open('/tmp/turn_test.json', 'w') as f:
        json.dump(dump, f)
    print('dumped /tmp/turn_test.json')
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)   # executor 线程还在 spin，正常 destroy/shutdown 偶发卡死，直接退出


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AMCL 收敛检查：
  - 可选调用 /reinitialize_global_localization
  - 原地慢转一小段（触发 AMCL 更新），并收集 /amcl_pose
  - 打印位姿、协方差、odom yaw 变化
用法: python3 loc_check.py [--global] [--wz 0.2] [--dur 1.5] [--keep 3.0]
"""
import argparse, math, time, threading
import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
from geometry_msgs.msg import Twist, PoseWithCovarianceStamped
from nav_msgs.msg import Odometry
from std_srvs.srv import Empty


def yaw_deg(q):
    return math.degrees(math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)))


class LocCheck(Node):
    def __init__(self):
        super().__init__('loc_check')
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.poses = []
        self.odom = []
        self.lock = threading.Lock()
        self.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', self.on_pose, 10)
        self.create_subscription(Odometry, '/odom_ros', self.on_odom, 50)
        self.cli = self.create_client(Empty, '/reinitialize_global_localization')

    def on_pose(self, m):
        p = m.pose.pose
        c = m.pose.covariance
        with self.lock:
            self.poses.append((time.time(), p.position.x, p.position.y, yaw_deg(p.orientation),
                               math.sqrt(max(c[0], 0)), math.sqrt(max(c[7], 0)), math.degrees(math.sqrt(max(c[35], 0)))))

    def on_odom(self, m):
        with self.lock:
            self.odom.append((time.time(), yaw_deg(m.pose.pose.orientation)))

    def cmd(self, wz):
        t = Twist(); t.angular.z = float(wz)
        self.pub.publish(t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--global', dest='glob', action='store_true')
    ap.add_argument('--wz', type=float, default=0.2)
    ap.add_argument('--dur', type=float, default=1.5)
    ap.add_argument('--keep', type=float, default=3.0)
    a = ap.parse_args()

    rclpy.init()
    n = LocCheck()
    ex = MultiThreadedExecutor(num_threads=3)
    ex.add_node(n)
    th = threading.Thread(target=ex.spin, daemon=True); th.start()
    # 等 DDS 发现 + 第一条 odom，最多 10s
    t0 = time.time()
    while time.time() - t0 < 10.0:
        with n.lock:
            if n.odom:
                break
        time.sleep(0.1)
    with n.lock:
        print('odom samples after discovery: %d' % len(n.odom))

    if a.glob:
        t0 = time.time()
        while not n.cli.service_is_ready() and time.time() - t0 < 5:
            time.sleep(0.1)
        fut = n.cli.call_async(Empty.Request())
        t0 = time.time()
        while not fut.done() and time.time() - t0 < 5:
            time.sleep(0.05)
        print('global reinit:', 'done' if fut.done() else 'TIMEOUT')
        time.sleep(0.5)

    with n.lock:
        n_od0 = len(n.odom)
        y0 = n.odom[-1][1] if n.odom else None
    print('rotating wz=%.2f dur=%.1fs ...' % (a.wz, a.dur))
    ts = time.time()
    while time.time() - ts < a.dur:
        n.cmd(a.wz); time.sleep(0.02)
    for _ in range(10):
        n.cmd(0.0); time.sleep(0.02)
    tk = time.time()
    while time.time() - tk < a.keep:
        n.cmd(0.0); time.sleep(0.1)

    with n.lock:
        poses = list(n.poses)
        od = list(n.odom)
    if y0 is not None and len(od) > n_od0:
        dy = od[-1][1] - od[n_od0][1]
        dy = math.degrees(math.atan2(math.sin(math.radians(dy)), math.cos(math.radians(dy))))
        print('odom yaw change during test: %+.1f deg (samples %d)' % (dy, len(od) - n_od0))
    print('amcl_pose msgs collected:', len(poses))
    for k in range(max(0, len(poses) - 6), len(poses)):
        t, x, y, yw, sx, sy, syw = poses[k]
        print('  t=%.2f pos=(%+.3f,%+.3f) yaw=%+.1f  std=(%.2f m, %.2f m, %.1f deg)' % (
            t - (tk - a.keep - a.dur), x, y, yw, sx, sy, syw))
    if poses:
        t, x, y, yw, sx, sy, syw = poses[-1]
        print('LAST amcl pose: x=%.3f y=%.3f yaw=%.1f  std=(%.2f, %.2f, %.1f deg)' % (x, y, yw, sx, sy, syw))
    else:
        print('NO amcl_pose received!')
    import os
    os._exit(0)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Per-message-type raw delay (arrival - board stamp) and bridge offset check."""
import time
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu, LaserScan


def ns(t):
    return int(t.sec) * 10**9 + int(t.nanosec)


def pct(v, p):
    s = sorted(v)
    return s[min(len(s) - 1, int(p * len(s)))] if s else 0.0


class Probe(Node):
    def __init__(self):
        super().__init__('time_bridge_probe3')
        be = QoSProfile(depth=50, reliability=ReliabilityPolicy.BEST_EFFORT)
        rel = QoSProfile(depth=200, reliability=ReliabilityPolicy.RELIABLE)
        self.raw = {'odom': [], 'scan': [], 'imu': []}
        self.ros = {'odom': [], 'scan': []}
        self.create_subscription(Odometry, '/odom', lambda m: self.raw['odom'].append((self.now(), ns(m.header.stamp))), rel)
        self.create_subscription(LaserScan, '/scan', lambda m: self.raw['scan'].append((self.now(), ns(m.header.stamp))), rel)
        self.create_subscription(Imu, '/imu', lambda m: self.raw['imu'].append((self.now(), ns(m.header.stamp))), be)
        self.create_subscription(Odometry, '/odom_ros', lambda m: self.ros['odom'].append((self.now(), ns(m.header.stamp))), 200)
        self.create_subscription(LaserScan, '/scan_ros', lambda m: self.ros['scan'].append((self.now(), ns(m.header.stamp))), 200)

    def now(self):
        return self.get_clock().now().nanoseconds


def main():
    rclpy.init()
    n = Probe()
    end = time.time() + 12.0
    while time.time() < end:
        rclpy.spin_once(n, timeout_sec=0.02)

    allmin = None
    for k in ('odom', 'scan', 'imu'):
        v = n.raw[k]
        if not v:
            print(k, 'no data')
            continue
        offs = [(a - s_) / 1e6 for (a, s_) in v]
        m = min(offs)
        allmin = m if allmin is None else min(allmin, m)
        print('%-4s n=%4d  raw off=arrival-board(ms): min=%.1f p10=%.1f p50=%.1f p90=%.1f max=%.1f' % (
            k, len(v), m, pct(offs, .1), pct(offs, .5), pct(offs, .9), max(offs)))
        # last 8 samples
        print('     last8 off:', ['%.0f' % o for o in offs[-8:]])
    print('global min raw off ms: %.1f' % allmin)

    # board clock consistency: odom stamp minus scan stamp for adjacent arrivals
    o = n.raw['odom']
    s = n.raw['scan']
    print('=== board-stamp gap (latest odom board stamp - scan board stamp) at each scan arrival, ms ===')
    gaps = []
    for (ta, ts) in s:
        prev = [x for x in o if x[0] <= ta]
        if prev:
            gaps.append((prev[-1][1] - ts) / 1e6)
    print('n=%d  p10=%.1f p50=%.1f p90=%.1f min=%.1f max=%.1f' % (
        len(gaps), pct(gaps, .1), pct(gaps, .5), pct(gaps, .9), min(gaps), max(gaps)))

    for k in ('odom', 'scan'):
        v = n.ros[k]
        if not v:
            print('ros', k, 'no data')
            continue
        offs = [(a - s_) / 1e6 for (a, s_) in v]
        print('ros  %-4s n=%4d arrival-stamp(ms): min=%.1f p50=%.1f p90=%.1f max=%.1f' % (
            k, len(v), min(offs), pct(offs, .5), pct(offs, .9), max(offs)))
        print('     last8:', ['%.0f' % x for x in offs[-8:]])
    n.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

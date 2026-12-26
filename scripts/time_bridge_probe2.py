#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Measure how long after a scan arrives its TF (from odom_ros) becomes available."""
import time
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan


def ns(t):
    return int(t.sec) * 10**9 + int(t.nanosec)


class Probe(Node):
    def __init__(self):
        super().__init__('time_bridge_probe2')
        self.odom_ros = []   # (arrival, stamp)
        self.scan_ros = []   # (arrival, stamp)
        self.odom_raw = []
        self.scan_raw = []
        self.create_subscription(LaserScan, '/scan_ros', self.on_scan, 10)
        self.create_subscription(Odometry, '/odom_ros', self.on_odom, 10)
        be = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(LaserScan, '/scan', self.on_scan_raw, be)
        self.create_subscription(Odometry, '/odom', self.on_odom_raw, be)

    def now(self):
        return self.get_clock().now().nanoseconds

    def on_scan(self, m):
        self.scan_ros.append((self.now(), ns(m.header.stamp)))

    def on_odom(self, m):
        self.odom_ros.append((self.now(), ns(m.header.stamp)))

    def on_scan_raw(self, m):
        self.scan_raw.append((self.now(), ns(m.header.stamp)))

    def on_odom_raw(self, m):
        self.odom_raw.append((self.now(), ns(m.header.stamp)))


def pct(v, p):
    if not v:
        return 0.0
    s = sorted(v)
    return s[min(len(s) - 1, int(p * len(s)))]


def main():
    rclpy.init()
    n = Probe()
    end = time.time() + 30.0
    while time.time() < end:
        rclpy.spin_once(n, timeout_sec=0.02)

    T0 = min(n.odom_ros[0][0], n.scan_ros[0][0])
    print('duration s: %.1f  scans=%d odoms=%d' % ((max(n.odom_ros[-1][0], n.scan_ros[-1][0]) - T0) / 1e9, len(n.scan_ros), len(n.odom_ros)))

    # odom inter-arrival gaps
    gaps = [(n.odom_ros[i + 1][0] - n.odom_ros[i][0]) / 1e6 for i in range(len(n.odom_ros) - 1)]
    print('odom_ros inter-arrival ms: p50=%.1f p95=%.1f p99=%.1f max=%.1f  gaps>100ms=%d >200ms=%d >300ms=%d' % (
        pct(gaps, .5), pct(gaps, .95), pct(gaps, .99), max(gaps),
        sum(1 for g in gaps if g > 100), sum(1 for g in gaps if g > 200), sum(1 for g in gaps if g > 300)))

    # same for raw odom (before bridge)
    rgaps = [(n.odom_raw[i + 1][0] - n.odom_raw[i][0]) / 1e6 for i in range(len(n.odom_raw) - 1)]
    print('odom_raw inter-arrival ms: p50=%.1f p95=%.1f p99=%.1f max=%.1f  gaps>100ms=%d >200ms=%d >300ms=%d' % (
        pct(rgaps, .5), pct(rgaps, .95), pct(rgaps, .99), max(rgaps),
        sum(1 for g in rgaps if g > 100), sum(1 for g in rgaps if g > 200), sum(1 for g in rgaps if g > 300)))

    # scan inter-arrival
    sgaps = [(n.scan_ros[i + 1][0] - n.scan_ros[i][0]) / 1e6 for i in range(len(n.scan_ros) - 1)]
    print('scan_ros inter-arrival ms: p50=%.1f p95=%.1f max=%.1f' % (pct(sgaps, .5), pct(sgaps, .95), max(sgaps)))

    # for each scan: how long after scan arrival does an odom_ros with stamp >= scan stamp arrive?
    waits = []
    lead = []
    for (ta, ts) in n.scan_ros:
        # earlier odom (arrived before scan) stamp
        prev = [o for o in n.odom_ros if o[0] <= ta]
        if prev:
            lead.append((ts - prev[-1][1]) / 1e6)
        # earliest odom arriving after ta with stamp >= ts
        w = None
        for (oa, os_) in n.odom_ros:
            if oa >= ta and os_ >= ts:
                w = (oa - ta) / 1e6
                break
        if w is not None:
            waits.append(w)
    print('scan_stamp - latest_odom_stamp(before arrival) ms: p50=%.1f p95=%.1f max=%.1f  (>0 means scan ahead of TF)' % (
        pct(lead, .5), pct(lead, .95), max(lead)))
    print('wait until first TF with stamp>=scan_stamp ms: p50=%.1f p90=%.1f p95=%.1f p99=%.1f max=%.1f' % (
        pct(waits, .5), pct(waits, .90), pct(waits, .95), pct(waits, .99), max(waits)))
    print('wait > 50ms: %d/%d   >100ms: %d   >160ms: %d   >320ms: %d' % (
        sum(1 for w in waits if w > 50), len(waits),
        sum(1 for w in waits if w > 100), sum(1 for w in waits if w > 160), sum(1 for w in waits if w > 320)))

    # offset stability: arrival - stamp for odom_ros and scan_ros
    od = [(a - s_) / 1e6 for (a, s_) in n.odom_ros]
    sd = [(a - s_) / 1e6 for (a, s_) in n.scan_ros]
    print('odom_ros arrival-stamp ms: min=%.1f p50=%.1f p95=%.1f max=%.1f' % (min(od), pct(od, .5), pct(od, .95), max(od)))
    print('scan_ros arrival-stamp ms: min=%.1f p50=%.1f p95=%.1f max=%.1f' % (min(sd), pct(sd, .5), pct(sd, .95), max(sd)))
    n.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

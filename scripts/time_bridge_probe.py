#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inspect clock_bridge / TF timing: are scan stamps transformable in odom frame?"""
import time
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
import tf2_ros


def ns(t):
    return int(t.sec) * 10**9 + int(t.nanosec)


class Probe(Node):
    def __init__(self):
        super().__init__('time_bridge_probe')
        self.buf = tf2_ros.Buffer()
        self.tl = tf2_ros.TransformListener(self.buf, self)
        be = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(LaserScan, '/scan', self.on_scan_raw, 10)
        self.create_subscription(LaserScan, '/scan_ros', lambda m: self.on_scan_ros(m), 10)
        self.create_subscription(Odometry, '/odom', self.on_odom_raw, 10)
        self.create_subscription(Odometry, '/odom_ros', self.on_odom_ros, 10)
        self.scan_raw = []   # (arrival, stamp)
        self.scan_ros = []   # (arrival, stamp, tf_ok, err, tf_avail)
        self.odom_raw = []
        self.odom_ros = []
        self.tf_stamps = []
        self.tf_missing = 0
        self.last_frame = None

    def now_ns(self):
        return self.get_clock().now().nanoseconds

    def on_scan_raw(self, m):
        self.scan_raw.append((self.now_ns(), ns(m.header.stamp), m.header.frame_id))

    def on_odom_raw(self, m):
        self.odom_raw.append((self.now_ns(), ns(m.header.stamp)))

    def on_odom_ros(self, m):
        self.odom_ros.append((self.now_ns(), ns(m.header.stamp)))
        self.last_frame = m.header.frame_id

    def on_scan_ros(self, m):
        t_arr = self.now_ns()
        st = ns(m.header.stamp)
        ok, err = True, ''
        try:
            self.buf.lookup_transform('odom', m.header.frame_id, m.header.stamp, rclpy.duration.Duration(seconds=0.0))
        except Exception as e:
            ok, err = False, str(e)[:120]
        self.scan_ros.append((t_arr, st, ok, err))

    def report(self):
        import statistics as st
        print('=== counts ===')
        print('raw scan:', len(self.scan_raw), ' raw odom:', len(self.odom_raw),
              ' ros scan:', len(self.scan_ros), ' ros odom:', len(self.odom_ros))
        if self.scan_ros:
            ok = sum(1 for x in self.scan_ros if x[2])
            print('scan_ros TF(odom<-laser) lookup at stamp: ok=%d fail=%d' % (ok, len(self.scan_ros) - ok))
            fails = [x[3] for x in self.scan_ros if not x[2]]
            for e in fails[:3]:
                print('  fail sample:', e)
            # stamp - arrival (should be slightly negative: latency implied)
            d = [(x[0] - x[1]) / 1e6 for x in self.scan_ros]
            print('scan_ros (arrival - stamp) ms: min=%.1f max=%.1f mean=%.1f' % (min(d), max(d), st.mean(d)))
            # time now - stamp at arrival = bridge latency
            now_at = self.scan_ros[-1][0]
            lag = [(now_at - x[1]) / 1e6 for x in self.scan_ros[-5:]]
            print('last 5 scan_ros stamp lag vs final-now ms:', ['%.1f' % v for v in lag])
        if self.scan_raw and self.scan_ros:
            dr = [(self.scan_raw[i][1], self.scan_ros[i][1]) for i in range(min(len(self.scan_raw), len(self.scan_ros)))]
            # raw board stamps are uptime; compare consecutive deltas
            raw_d = [(dr[i + 1][0] - dr[i][0]) / 1e6 for i in range(len(dr) - 1)]
            ros_d = [(dr[i + 1][1] - dr[i][1]) / 1e6 for i in range(len(dr) - 1)]
            print('scan inter-arrival board ms:', ['%.1f' % v for v in raw_d[:10]])
            print('scan inter-arrival ros   ms:', ['%.1f' % v for v in ros_d[:10]])
        if self.scan_ros and self.odom_ros:
            # compare scan stamp to latest odom_ros stamp received before scan arrival
            diffs = []
            for (ta, ts, ok, err) in self.scan_ros:
                prev = [o for o in self.odom_ros if o[0] <= ta]
                if prev:
                    diffs.append((ts - prev[-1][1]) / 1e6)
            if diffs:
                print('scan_stamp - latest_odom_ros_stamp(before arrival) ms: min=%.1f max=%.1f mean=%.1f' % (min(diffs), max(diffs), st.mean(diffs)))
        if self.odom_ros:
            d = [(x[0] - x[1]) / 1e6 for x in self.odom_ros]
            print('odom_ros (arrival - stamp) ms: min=%.1f max=%.1f mean=%.1f' % (min(d), max(d), st.mean(d)))
        if self.odom_raw and self.odom_ros:
            print('odom raw first/last board stamps (s):', self.odom_raw[0][1] / 1e9, self.odom_raw[-1][1] / 1e9)
            print('odom ros first/last ros stamps   (s):', self.odom_ros[0][1] / 1e9, self.odom_ros[-1][1] / 1e9)
        if self.scan_raw and self.odom_raw:
            print('scan raw last board stamp (s):', self.scan_raw[-1][1] / 1e9, ' odom raw last (s):', self.odom_raw[-1][1] / 1e9)
        # TF odom->base_footprint latest stamp
        try:
            tf = self.buf.lookup_transform('odom', 'base_footprint', rclpy.time.Time())
            print('latest TF odom->base_footprint stamp:', tf.header.stamp.sec, tf.header.stamp.nanosec)
        except Exception as e:
            print('latest TF lookup failed:', str(e)[:120])


def main():
    rclpy.init()
    n = Probe()
    end = time.time() + 10.0
    while time.time() < end:
        rclpy.spin_once(n, timeout_sec=0.05)
    n.report()
    n.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inspect tf2 buffer state: latest/earliest odom transform stamps and scan lookup results."""
import time
import rclpy
from rclpy.node import Node
from rclpy.duration import Duration
from sensor_msgs.msg import LaserScan
import tf2_ros


def ns(t):
    return int(t.sec) * 10**9 + int(t.nanosec)


class Probe(Node):
    def __init__(self):
        super().__init__('time_bridge_probe4')
        self.buf = tf2_ros.Buffer()
        self.tl = tf2_ros.TransformListener(self.buf, self)
        self.scans = []
        self.create_subscription(LaserScan, '/scan_ros', self.on_scan, 10)

    def now(self):
        return self.get_clock().now().nanoseconds

    def on_scan(self, m):
        self.scans.append((self.now(), ns(m.header.stamp)))


def main():
    rclpy.init()
    n = Probe()
    end = time.time() + 6.0
    while time.time() < end:
        rclpy.spin_once(n, timeout_sec=0.02)

    now = n.now()
    print('now                 = %.3f' % (now / 1e9))
    tf = n.buf.lookup_transform('odom', 'base_footprint', rclpy.time.Time())
    print('latest TF odom->base_footprint stamp = %.3f   (now - tf = %.0f ms)' % (
        ns(tf.header.stamp) / 1e9, (now - ns(tf.header.stamp)) / 1e6))
    for back in (0.1, 0.5, 1.0, 2.0, 5.0, 9.0, 15.0, 25.0):
        t = now - int(back * 1e9)
        try:
            r = n.buf.lookup_transform('odom', 'base_footprint', rclpy.time.Time(nanoseconds=t), Duration(seconds=0.0))
            print('lookup at now-%.1fs: OK (tf stamp now-%.0f ms)' % (back, (now - ns(r.header.stamp)) / 1e6))
        except Exception as e:
            print('lookup at now-%.1fs: FAIL %s' % (back, str(e)[:110]))

    print('--- scan lookups at arrival ---')
    ok = 0
    for (ta, ts) in n.scans:
        try:
            r = n.buf.lookup_transform('odom', 'laser_frame', rclpy.time.Time(nanoseconds=ts), Duration(seconds=0.0))
            ok += 1
            res = 'OK'
        except Exception as e:
            res = str(e)[:130]
        print('scan stamp=now%+.0fms  ->  %s' % ((ts - ta) / 1e6, res))
    print('ok=%d/%d' % (ok, len(n.scans)))
    n.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

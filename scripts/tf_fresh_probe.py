#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""4 秒内统计 /tf 中 map->odom 的发布频率与时间戳新鲜度。"""
import time
import rclpy
from tf2_msgs.msg import TFMessage

rclpy.init()
n = rclpy.create_node('tf_fresh_probe')
seen = []
def cb(m):
    for tr in m.transforms:
        if tr.header.frame_id == 'map' and tr.child_frame_id == 'odom':
            seen.append((time.time(), tr.header.stamp.sec + tr.header.stamp.nanosec * 1e-9,
                         tr.transform.translation.x, tr.transform.translation.y))
n.create_subscription(TFMessage, '/tf', cb, 100)
t0 = time.time()
while time.time() - t0 < 4.0:
    rclpy.spin_once(n, timeout_sec=0.05)
now = time.time()
print('map->odom msgs in 4s:', len(seen))
if seen:
    for t, s, x, y in seen[:3] + seen[-3:]:
        print('  recv=%.2f stamp=%.3f age_at_recv=%+.2fs pos=(%.3f,%.3f)' % (t - t0, s - t0, t - s, x, y))
    print('  last age now: %.1fs' % (now - seen[-1][1]))
else:
    print('  (no map->odom)')

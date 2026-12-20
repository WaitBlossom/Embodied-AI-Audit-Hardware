#!/usr/bin/env python3
"""抓一帧 /scan，按角度区间统计有效点距离，确认扫描数据形态合理。

用法(WSL, 需 source ROS): python3 scan_summary.py [超时秒数]
"""
import math
import sys
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import LaserScan

QOS = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT,
                 history=HistoryPolicy.KEEP_LAST)


class P(Node):
    def __init__(self):
        super().__init__('scan_summary_probe')
        self.msg = None
        self.count = 0
        self.create_subscription(LaserScan, '/scan', self.cb, QOS)
        self.t0 = time.time()
        self.t1 = None

    def cb(self, m):
        self.count += 1
        if self.t1 is None:
            self.t1 = time.time()
        self.msg = m
        self.t_last = time.time()


rclpy.init()
n = P()
wait = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
end = time.time() + wait
while time.time() < end:
    rclpy.spin_once(n, timeout_sec=0.2)
n.destroy_node()
rclpy.shutdown()

m = n.msg
if m is None:
    print('no /scan received')
    sys.exit(1)
rs = list(m.ranges)
inc = m.angle_increment
nz = [(i, r) for i, r in enumerate(rs) if r > 0.0 and math.isfinite(r)]
print(f'scans_received={n.count} in {wait:.1f}s (~{n.count / wait:.2f} Hz)')
print(f'frame_id={m.header.frame_id} bins={len(rs)} valid={len(nz)} '
      f'range=[{min(r for _, r in nz):.3f}, {max(r for _, r in nz):.3f}] m')
# 每 30° 一个扇区
print('sector(deg rel angle_min) | valid | min(m) | max(m) | mean(m)')
for s in range(0, 360, 30):
    i0 = s
    i1 = min(len(rs), s + 30)
    vals = [r for i, r in nz if i0 <= i < i1]
    if vals:
        print(f'  {s:3d}..{s+30:3d} | {len(vals):3d} | {min(vals):.3f} | {max(vals):.3f} | {sum(vals)/len(vals):.3f}')
    else:
        print(f'  {s:3d}..{s+30:3d} |   0 |   -   |   -   |   -')
# 打印所有有效点 (索引, 角度°, 距离m) 的前 30 个
print('first valid points (idx, angle_deg_from_angle_min, range_m):')
for i, r in nz[:30]:
    print(f'  {i:3d}  {(m.angle_min + i * inc) * 180.0 / math.pi:7.1f}  {r:.3f}')

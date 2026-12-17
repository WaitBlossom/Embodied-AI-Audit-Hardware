#!/usr/bin/env python3
import rclpy, math
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import LaserScan

QOS = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT,
                 history=HistoryPolicy.KEEP_LAST)

class P(Node):
    def __init__(self):
        super().__init__('scan_probe')
        self.done = False
        self.create_subscription(LaserScan, '/scan', self.cb, QOS)
    def cb(self, m):
        rs = list(m.ranges)
        nz = [r for r in rs if r > 0]
        nan = sum(1 for r in rs if math.isnan(r))
        inf = sum(1 for r in rs if math.isinf(r))
        print('len', len(rs), 'angle_min', m.angle_min, 'angle_max', m.angle_max,
              'inc', m.angle_increment, 'range_min', m.range_min, 'range_max', m.range_max)
        print('first 20:', [round(float(x), 3) for x in rs[:20]])
        print('nonzero', len(nz), 'nan', nan, 'inf', inf)
        self.done = True

rclpy.init()
n = P()
import time
t0 = time.time()
while not n.done and time.time() - t0 < 8:
    rclpy.spin_once(n, timeout_sec=0.2)
if not n.done:
    print('no scan received')
n.destroy_node(); rclpy.shutdown()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import time, threading
import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import PoseWithCovarianceStamped

rclpy.init()
n = rclpy.create_node('debug_sub')
cnt = {'scan': 0, 'amcl': 0}
n.create_subscription(LaserScan, '/scan_ros', lambda m: cnt.__setitem__('scan', cnt['scan'] + 1), 10)
n.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', lambda m: cnt.__setitem__('amcl', cnt['amcl'] + 1), 10)
ex = MultiThreadedExecutor(num_threads=2); ex.add_node(n)
threading.Thread(target=ex.spin, daemon=True).start()
for k in range(8):
    time.sleep(1.5)
    print('t=%.1fs scan=%d amcl=%d' % ((k + 1) * 1.5, cnt['scan'], cnt['amcl']), flush=True)
import os; os._exit(0)

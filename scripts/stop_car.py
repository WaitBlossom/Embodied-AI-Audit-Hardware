#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""持续发布零速度 /cmd_vel 1 秒，确保小车停稳。"""
import time
import rclpy
from geometry_msgs.msg import Twist

rclpy.init()
n = rclpy.create_node('stop_car')
pub = n.create_publisher(Twist, '/cmd_vel', 10)
t = Twist()
end = time.time() + 1.5
while time.time() < end:
    pub.publish(t)
    time.sleep(0.02)
for _ in range(5):
    rclpy.spin_once(n, timeout_sec=0.02)
print('stop published')
n.destroy_node()
rclpy.shutdown()

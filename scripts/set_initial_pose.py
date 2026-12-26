#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""向 /initialpose 发布 AMCL 初始位姿。用法: set_initial_pose.py x y yaw_deg [std_m std_yaw_deg]"""
import math, sys, time
import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped

x, y, yaw_deg = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
std_xy = float(sys.argv[4]) if len(sys.argv) > 4 else 0.08
std_yaw = math.radians(float(sys.argv[5])) if len(sys.argv) > 5 else math.radians(8.0)

rclpy.init()
n = rclpy.create_node('set_initial_pose')
pub = n.create_publisher(PoseWithCovarianceStamped, '/initialpose', 10)
msg = PoseWithCovarianceStamped()
msg.header.frame_id = 'map'
msg.header.stamp = n.get_clock().now().to_msg()
msg.pose.pose.position.x = x
msg.pose.pose.position.y = y
msg.pose.pose.orientation.z = math.sin(math.radians(yaw_deg) / 2.0)
msg.pose.pose.orientation.w = math.cos(math.radians(yaw_deg) / 2.0)
cov = [0.0] * 36
cov[0] = std_xy * std_xy
cov[7] = std_xy * std_xy
cov[35] = std_yaw * std_yaw
msg.pose.covariance = cov
# 等 AMCL 订阅端匹配上再发，持续 2.5 s
t0 = time.time()
while pub.get_subscription_count() < 1 and time.time() - t0 < 8.0:
    rclpy.spin_once(n, timeout_sec=0.1)
print('subscribers:', pub.get_subscription_count())
end = time.time() + 2.5
while time.time() < end:
    pub.publish(msg)
    rclpy.spin_once(n, timeout_sec=0.05)
    time.sleep(0.1)
print('published /initialpose x=%.3f y=%.3f yaw=%.1f deg' % (x, y, yaw_deg))
n.destroy_node()
rclpy.shutdown()

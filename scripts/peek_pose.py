#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""打印 4 秒内 /odom_ros、/amcl_pose 的变化，判断车是否静止、定位是否稳定。"""
import math, time
import rclpy
from nav_msgs.msg import Odometry
from geometry_msgs.msg import PoseWithCovarianceStamped


def yaw_of(q):
    return math.degrees(math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)))


od, am = [], []
rclpy.init()
n = rclpy.create_node('peek_pose')
n.create_subscription(Odometry, '/odom_ros', lambda m: od.append((time.time(), m.pose.pose.position.x, m.pose.pose.position.y, yaw_of(m.pose.pose.orientation))), 50)
n.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', lambda m: am.append((time.time(), m.pose.pose.position.x, m.pose.pose.position.y, yaw_of(m.pose.pose.orientation), m.pose.covariance[0], m.pose.covariance[7], m.pose.covariance[35])), 10)
t0 = time.time()
while time.time() - t0 < 5.0:
    rclpy.spin_once(n, timeout_sec=0.05)

print('odom_ros samples:', len(od), 'amcl_pose samples:', len(am))
if od:
    for k in (0, len(od) // 2, len(od) - 1):
        t, x, y, yw = od[k]
        print('  odom t=%.2f pos=(%+.3f,%+.3f) yaw=%.1f' % (t - t0, x, y, yw))
if am:
    for k in range(len(am)):
        t, x, y, yw, cxx, cyy, cyaw = am[k]
        print('  amcl t=%.2f pos=(%+.3f,%+.3f) yaw=%.1f  std=(%.2f,%.2f,%.1fdeg)' % (
            t - t0, x, y, yw, math.sqrt(max(cxx, 0)), math.sqrt(max(cyy, 0)), math.degrees(math.sqrt(max(cyaw, 0)))))

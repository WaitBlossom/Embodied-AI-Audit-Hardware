#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Quick check: publish /cmd_vel (wz) for a few seconds and report odom yaw change."""
import math
import sys
import time
import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist


def yaw_of(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


class T(Node):
    def __init__(self):
        super().__init__('cmd_yaw_test')
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.yaw = None
        self.n = 0
        self.create_subscription(Odometry, '/odom_ros', self.on_odom, 50)

    def on_odom(self, m):
        self.yaw = yaw_of(m.pose.pose.orientation)
        self.x = m.pose.pose.position.x
        self.y = m.pose.pose.position.y
        self.n += 1


def spin_for(node, dur, wz=0.0, publish=False):
    t = Twist()
    t.angular.z = float(wz)
    end = time.time() + dur
    while time.time() < end:
        if publish:
            node.pub.publish(t)
        rclpy.spin_once(node, timeout_sec=0.02)
    if publish:
        # 结束时必须发零速度：固件保持最后一次 cmd_vel，不发 0 会一直转
        z = Twist()
        for _ in range(10):
            node.pub.publish(z)
            time.sleep(0.02)
            rclpy.spin_once(node, timeout_sec=0.01)


def main():
    rclpy.init()
    n = T()
    t_wait = time.time() + 8.0
    while n.yaw is None and time.time() < t_wait:
        rclpy.spin_once(n, timeout_sec=0.05)
    if n.yaw is None:
        print('no /odom_ros received in 8s')
        n.destroy_node()
        rclpy.shutdown()
        return
    spin_for(n, 1.0)
    y0 = n.yaw
    n0 = n.n
    print('before: yaw=%.4f odom_msgs=%d' % (y0, n0))
    wz = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
    dur = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    print('publishing wz=%.2f for %.1fs' % (wz, dur))
    spin_for(n, dur, wz=wz, publish=True)
    spin_for(n, 1.0)
    dy = math.atan2(math.sin(n.yaw - y0), math.cos(n.yaw - y0))
    print('after : yaw=%.4f  dyaw=%.2f deg  odom_msgs_delta=%d  pos=(%.3f,%.3f)' % (
        n.yaw, math.degrees(dy), n.n - n0, n.x, n.y))
    n.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""检查 domain 20 下 /odom /imu /scan /battery 是否有数据（best_effort 订阅）。"""
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu, LaserScan
from std_msgs.msg import Float32

QOS = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT,
                 history=HistoryPolicy.KEEP_LAST)


class Probe(Node):
    def __init__(self):
        super().__init__('topic_probe')
        self.counts = {'odom': 0, 'imu': 0, 'scan': 0, 'battery': 0}
        self.last = {}
        self.create_subscription(Odometry, '/odom', self.on_odom, QOS)
        self.create_subscription(Imu, '/imu', self.on_imu, QOS)
        self.create_subscription(LaserScan, '/scan', self.on_scan, QOS)
        self.create_subscription(Float32, '/battery', self.on_batt, QOS)

    def on_odom(self, m):
        self.counts['odom'] += 1
        self.last['odom'] = (m.pose.pose.position.x, m.pose.pose.position.y,
                             m.twist.twist.linear.x, m.twist.twist.angular.z)

    def on_imu(self, m):
        self.counts['imu'] += 1
        self.last['imu'] = (m.orientation.z, m.orientation.w, m.angular_velocity.z)

    def on_scan(self, m):
        self.counts['scan'] += 1
        rs = [r for r in m.ranges if r > 0.0]
        self.last['scan'] = (len(m.ranges), len(rs),
                             min(rs) if rs else 0.0, max(rs) if rs else 0.0,
                             m.header.frame_id)

    def on_batt(self, m):
        self.counts['battery'] += 1
        self.last['battery'] = m.data


def main():
    rclpy.init()
    n = Probe()
    import time
    t0 = time.time()
    while time.time() - t0 < 6.0:
        rclpy.spin_once(n, timeout_sec=0.1)
    print('counts in 6s:', n.counts)
    for k in ['odom', 'imu', 'scan', 'battery']:
        print(k, '->', n.last.get(k))
    n.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""抓一帧相机画面 (/espRos/esp32camera, sensor_msgs/CompressedImage) 存成文件。

用法(WSL, 需 source ROS): python3 grab_camera.py <输出文件.jpg> [超时秒数] [最多抓几帧后退出]
"""
import sys
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import CompressedImage

out = sys.argv[1] if len(sys.argv) > 1 else '/mnt/d/ClaudeCode/projects/ProLab/evidence/camera_frame.jpg'
wait_s = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
want = int(sys.argv[3]) if len(sys.argv) > 3 else 1
TOPIC = '/espRos/esp32camera'

QOS = QoSProfile(depth=5, reliability=ReliabilityPolicy.BEST_EFFORT,
                 history=HistoryPolicy.KEEP_LAST)


class Grabber(Node):
    def __init__(self):
        super().__init__('camera_grab_probe')
        self.n = 0
        self.t0 = time.time()
        self.sizes = []
        self.create_subscription(CompressedImage, TOPIC, self.cb, QOS)

    def cb(self, m):
        self.n += 1
        data = bytes(m.data)
        self.sizes.append(len(data))
        if self.n == 1:
            with open(out, 'wb') as f:
                f.write(data)
            print(f'GOT frame#1 len={len(data)} format={m.format!r} '
                  f'stamp={m.header.stamp.sec}.{m.header.stamp.nanosec:09d} frame_id={m.header.frame_id!r} -> {out}', flush=True)
        elif self.n <= 5:
            print(f'frame#{self.n} len={len(data)} stamp={m.header.stamp.sec}.{m.header.stamp.nanosec:09d}', flush=True)


rclpy.init()
g = Grabber()
end = time.time() + wait_s
while time.time() < end and g.n < want:
    rclpy.spin_once(g, timeout_sec=0.1)
el = time.time() - g.t0
print(f'frames={g.n} in {wait_s:.1f}s (~{g.n / max(el, 1e-6):.1f} Hz) sizes={g.sizes[:10]}')
g.destroy_node()
rclpy.shutdown()
sys.exit(0 if g.n > 0 else 1)

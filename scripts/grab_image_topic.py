#!/usr/bin/env python3
"""抓一帧 sensor_msgs/Image 存 PNG（用法: python3 grab_image_topic.py <topic> <out.png> [秒])"""
import sys, time, rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
import cv2, numpy as np

topic = sys.argv[1] if len(sys.argv) > 1 else '/esp32_img'
out = sys.argv[2] if len(sys.argv) > 2 else '/mnt/d/ClaudeCode/projects/ProLab/evidence/esp32_img.png'
wait_s = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0

class G(Node):
    def __init__(self):
        super().__init__('img_grab_probe')
        self.n = 0
        self.create_subscription(Image, topic, self.cb, 10)
    def cb(self, m):
        self.n += 1
        if self.n == 1:
            arr = np.frombuffer(bytes(m.data), dtype=np.uint8)
            img = arr.reshape(m.height, m.width, -1) if m.encoding.startswith('bgr') else arr.reshape(m.height, m.width)
            if img.shape[2] == 4: img = img[:, :, :3]
            cv2.imwrite(out, img)
            print(f'GOT {m.width}x{m.height} enc={m.encoding} step={m.step} -> {out}', flush=True)

rclpy.init(); g = G(); end = time.time() + wait_s
while time.time() < end and g.n < 1:
    rclpy.spin_once(g, timeout_sec=0.1)
print(f'frames={g.n}'); g.destroy_node(); rclpy.shutdown(); sys.exit(0 if g.n else 1)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发送 NavigateToPose 目标并跟踪反馈/结果。
用法: nav2_goal.py x y yaw_deg [--cancel-after SEC] [--timeout SEC]"""
import argparse, math, time, threading
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.executors import MultiThreadedExecutor
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from nav_msgs.msg import Odometry
from nav2_msgs.action import NavigateToPose


class GoalNode(Node):
    def __init__(self):
        super().__init__('nav2_goal_cli')
        self.cli = ActionClient(self, NavigateToPose, '/navigate_to_pose')
        self.amcl = None
        self.odom = None
        self.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', self.on_amcl, 10)
        self.create_subscription(Odometry, '/odom_ros', self.on_odom, 50)
        self.feedback = []
        self.result_future = None

    def on_amcl(self, m):
        p = m.pose.pose
        self.amcl = (p.position.x, p.position.y, math.degrees(math.atan2(2 * (p.orientation.w * p.orientation.z), 1 - 2 * p.orientation.z ** 2)))

    def on_odom(self, m):
        p = m.pose.pose.position
        self.odom = (p.x, p.y)

    def fb_cb(self, msg):
        f = msg.feedback
        self.feedback.append((time.time(), f.distance_remaining, f.number_of_recoveries))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('x', type=float); ap.add_argument('y', type=float); ap.add_argument('yaw', type=float)
    ap.add_argument('--cancel-after', type=float, default=None)
    ap.add_argument('--timeout', type=float, default=60.0)
    a = ap.parse_args()

    rclpy.init()
    n = GoalNode()
    ex = MultiThreadedExecutor(num_threads=3)
    ex.add_node(n)
    threading.Thread(target=ex.spin, daemon=True).start()

    # 等服务端 + 等 amcl 位姿
    t0 = time.time()
    while not n.cli.server_is_ready() and time.time() - t0 < 15:
        time.sleep(0.2)
    t0 = time.time()
    while n.amcl is None and time.time() - t0 < 8:
        time.sleep(0.1)
    print('server_ready=%s  amcl_now=%s' % (n.cli.server_is_ready(), n.amcl))

    goal = NavigateToPose.Goal()
    goal.pose = PoseStamped()
    goal.pose.header.frame_id = 'map'
    goal.pose.header.stamp = n.get_clock().now().to_msg()
    goal.pose.pose.position.x = a.x
    goal.pose.pose.position.y = a.y
    yaw = math.radians(a.yaw)
    goal.pose.pose.orientation.z = math.sin(yaw / 2.0)
    goal.pose.pose.orientation.w = math.cos(yaw / 2.0)

    sf = n.cli.send_goal_async(goal, feedback_callback=n.fb_cb)
    t0 = time.time()
    while not sf.done() and time.time() - t0 < 10:
        time.sleep(0.05)
    if not sf.done() or sf.result() is None or not sf.result().accepted:
        print('goal rejected/timeout'); return
    gh = sf.result()
    print('goal accepted, going to (%.3f, %.3f, yaw=%.1f deg)' % (a.x, a.y, a.yaw))

    t_start = time.time()
    cancelled = False
    while time.time() - t_start < a.timeout:
        time.sleep(0.5)
        if a.cancel_after is not None and not cancelled and time.time() - t_start >= a.cancel_after:
            print('>> cancel requested at t=%.1fs' % (time.time() - t_start))
            cf = gh.cancel_goal_async()
            cancelled = True
        if gh.status == 4:  # STATUS_EXECUTING
            pass
        # 检查 get_result_async future 是否已完成
        if n.result_future is None and gh.status == 4:
            pass
        if n.result_future is None and (gh.status in (2, 3, 5, 6) or n.feedback):
            # 在开始后有反馈/状态时请求 result
            if n.result_future is None:
                n.result_future = gh.get_result_async()
        if n.result_future is not None and n.result_future.done():
            break
    else:
        print('TIMEOUT waiting result')

    if n.result_future is None:
        n.result_future = gh.get_result_async()
        t0 = time.time()
        while not n.result_future.done() and time.time() - t0 < 10:
            time.sleep(0.1)

    status = gh.status
    names = {1: 'ACCEPTED', 2: 'EXECUTING', 3: 'CANCELING', 4: 'SUCCEEDED', 5: 'CANCELED', 6: 'ABORTED'}
    if n.result_future is not None and n.result_future.done():
        res = n.result_future.result()
        print('result status=%s (%s)' % (res.status, names.get(res.status, '?')))
    print('goal handle status=', status, names.get(status, '?'))
    if n.feedback:
        print('feedback count=%d  last: dist_remaining=%.3f recoveries=%d' % (
            len(n.feedback), n.feedback[-1][1], n.feedback[-1][2]))
    time.sleep(0.5)
    print('amcl_now=%s odom_now=%s' % (n.amcl, n.odom))
    import os
    os._exit(0)


if __name__ == '__main__':
    main()

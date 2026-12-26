#!/bin/bash
# 取消 Nav2 全部活动目标（UUID 全零 + 未来时间戳 = 取消所有），并检查车是否停下
set +u
source /opt/ros/humble/setup.bash >/dev/null 2>&1
export ROS_DOMAIN_ID=20
REQ='{goal_info: {goal_id: {uuid: [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]}, stamp: {sec: 2147483647, nanosec: 0}}}'
timeout 10 ros2 service call /navigate_to_pose/_action/cancel_goal action_msgs/srv/CancelGoal "$REQ" 2>&1 | tail -2 | cut -c1-200
sleep 2
cd /home/lr/ProjectLab/lab10_11
.venv/bin/python /mnt/d/ClaudeCode/projects/ProLab/scripts/peek_pose.py 2>&1 | grep odom

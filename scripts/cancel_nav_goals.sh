#!/bin/bash
# 取消 Nav2 全部活动导航目标，并补发零速确保停车
set +u
source /opt/ros/humble/setup.bash >/dev/null 2>&1
export ROS_DOMAIN_ID=20
echo '--- cancel all goals'
timeout 4 ros2 service call /navigate_to_pose/_action/cancel_goal action_msgs/srv/CancelGoal "{}" 2>&1 | head -6
echo '--- zero cmd_vel x3'
for i in 1 2 3; do
  timeout 2 ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{}" >/dev/null 2>&1
  sleep 0.3
done
echo done

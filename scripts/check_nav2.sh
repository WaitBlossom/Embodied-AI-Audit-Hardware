#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo '--- nav2 nodes ---'
ros2 node list 2>/dev/null | grep -E 'planner|controller|bt_navigator|behavior|smoother|velocity|waypoint|amcl|map_server' | sort
echo '--- lifecycle ---'
for n in planner_server controller_server bt_navigator behavior_server smoother_server velocity_smoother; do
  printf '%-20s ' "$n"
  timeout 6 ros2 lifecycle get "/$n" 2>&1 | tail -1
done
echo '--- navigate_to_pose action ---'
timeout 8 ros2 action info /navigate_to_pose 2>&1 | head -4
echo '--- cmd_vel info ---'
timeout 8 ros2 topic info /cmd_vel -v 2>/dev/null | grep -E 'Publisher count|Subscription count|Node name|Reliability' | head -14
echo '--- costmap drop reasons ---'
grep -a 'Message Filter dropping' /tmp/nav2_navigation.log | tail -4 | cut -c1-240

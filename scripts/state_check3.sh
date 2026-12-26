#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo '--- /cmd_vel one sample ---'
timeout 5 ros2 topic echo /cmd_vel --once 2>&1 | head -14
echo '--- odom_ros pose now ---'
timeout 5 ros2 topic echo /odom_ros --once --field pose.pose 2>&1 | head -18
echo '--- odom_ros twist ---'
timeout 5 ros2 topic echo /odom_ros --once --field twist.twist 2>&1 | head -14
echo '--- scan_ros hz ---'
timeout 4 ros2 topic hz /scan_ros 2>&1 | tail -1
echo '--- who publishes cmd_vel ---'
timeout 8 ros2 topic info /cmd_vel -v 2>/dev/null | grep -E 'Node name|Publisher count|Subscription count' | head -14
echo '--- amcl log tail ---'
tail -n 3 /tmp/nav2_localization.log | cut -c1-170

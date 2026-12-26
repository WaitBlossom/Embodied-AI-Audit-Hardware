#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo '--- scan_ros hz ---'
timeout 4 ros2 topic hz /scan_ros 2>&1 | tail -2
echo '--- odom_ros hz ---'
timeout 4 ros2 topic hz /odom_ros 2>&1 | tail -1
echo '--- tf2_echo map base_footprint ---'
timeout 6 ros2 run tf2_ros tf2_echo map base_footprint 2>&1 | grep -E 'Translation|RPY \(degree\)' | tail -4
echo '--- amcl_pose once ---'
timeout 5 ros2 topic echo /amcl_pose --once --field pose.pose.position 2>&1 | head -4
echo '--- /map metadata ---'
timeout 6 ros2 topic echo /map_metadata --once 2>&1 | grep -E 'resolution|width|height' | head -4
echo '--- amcl log tail ---'
tail -n 2 /tmp/nav2_localization.log | cut -c1-170

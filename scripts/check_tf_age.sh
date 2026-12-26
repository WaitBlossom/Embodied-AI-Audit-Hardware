#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo "now=$(date +%s)"
timeout 5 ros2 run tf2_ros tf2_echo map odom 2>&1 | grep 'At time' | head -4
echo '--- amcl log tail ---'
tail -n 5 /tmp/nav2_localization.log | cut -c1-170

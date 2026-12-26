#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo '--- /map metadata (should be 40x40 @0.05) ---'
timeout 6 ros2 topic echo /map_metadata --once 2>&1 | grep -E 'resolution|width|height|sec' | head -5
echo '--- amcl pose ---'
timeout 5 ros2 topic echo /amcl_pose --once --field pose.pose.position 2>&1 | head -4
echo '--- nav log drop count / first last ---'
grep -c 'Message Filter dropping' /tmp/nav2_navigation.log
grep 'Message Filter dropping' /tmp/nav2_navigation.log | head -1 | cut -c1-80
grep 'Message Filter dropping' /tmp/nav2_navigation.log | tail -1 | cut -c1-80
date +%s
echo '--- cmd_vel subscribers ---'
timeout 8 ros2 topic info /cmd_vel -v 2>/dev/null | grep -A4 'Subscription count\|SUBSCRIPTION' | head -30

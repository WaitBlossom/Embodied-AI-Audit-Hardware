#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo '--- relay ---'
tail -n 2 /mnt/d/ClaudeCode/projects/ProLab/logs/udp_relay.log
echo '--- demux ---'
tail -n 1 /tmp/wsl_udp_demux.log
sleep 2
tail -n 1 /tmp/wsl_udp_demux.log
echo '--- agents ---'
pgrep -af 'udp4 --port 1000[12]' | cut -c1-90
echo '--- scan_ros / odom_ros hz ---'
timeout 4 ros2 topic hz /scan_ros 2>&1 | tail -1
timeout 4 ros2 topic hz /odom_ros 2>&1 | tail -1
echo '--- camera topic hz ---'
timeout 5 ros2 topic hz /espRos/esp32camera 2>&1 | tail -2
echo '--- 8080 stats ---'
curl -s --max-time 4 http://127.0.0.1:8080/stats; echo
echo '--- tf map->base ---'
timeout 5 ros2 run tf2_ros tf2_echo map base_footprint 2>&1 | grep -E 'Translation|RPY \(degree\)' | tail -2
echo '--- amcl log tail ---'
tail -n 3 /tmp/nav2_localization.log | cut -c1-170
echo '--- nav log tail ---'
tail -n 3 /tmp/nav2_navigation.log | cut -c1-170

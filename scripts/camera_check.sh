#!/bin/bash
set +u
s1=$(stat -c %s /tmp/wsl_udp_demux.log)
sleep 3
s2=$(stat -c %s /tmp/wsl_udp_demux.log)
echo "demux log size $s1 -> $s2"
tail -n 1 /tmp/wsl_udp_demux.log
sleep 3
tail -n 1 /tmp/wsl_udp_demux.log
echo '--- relay tail ---'
tail -n 2 /mnt/d/ClaudeCode/projects/ProLab/logs/udp_relay.log
echo '--- demux non-stat last 2 ---'
grep -av '^\[stat\]' /tmp/wsl_udp_demux.log | tail -2
echo '--- espRos/esp32camera ---'
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
timeout 6 ros2 topic hz /espRos/esp32camera 2>&1 | tail -2
echo '--- 8080 stats ---'
curl -s --max-time 4 http://127.0.0.1:8080/stats; echo

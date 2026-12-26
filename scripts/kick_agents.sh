#!/bin/bash
# 重启 demux（重置其 connect 到 agent 的 UDP socket）并让看门狗重拉两个 micro-ROS agent
set +u
for p in $(pgrep -f 'micro_ros_agent udp4 --port 1000[12]'); do kill -9 "$p" 2>/dev/null; done
sleep 1
bash /mnt/d/ClaudeCode/projects/ProLab/scripts/restart_demux.sh
sleep 6
echo '--- agents ---'
pgrep -af 'micro_ros_agent udp4 --port 1000[12]' | cut -c1-90
echo '--- watchdog ---'
tail -n 4 /tmp/agent_watchdog.log
echo '--- relay stat ---'
tail -n 3 /mnt/d/ClaudeCode/projects/ProLab/logs/udp_relay.log
echo '--- raw scan ---'
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
timeout 5 ros2 topic echo /scan --once --field header.stamp 2>&1 | head -3

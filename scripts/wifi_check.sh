#!/bin/bash
# WiFi 链路验证辅助（当前拓扑：Windows 9999 -> WSL demux -> agents 10001 相机 / 10002 板子）
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo "=== UDP listeners (9999 demux / 10001 camera / 10002 board)"
ss -lun | grep -E ':(9999|10001|10002)\b' || echo 'no listener'
echo "=== demux log tail"
tail -n 6 /tmp/wsl_udp_demux.log 2>/dev/null
echo "=== agent 10002 (board) log tail"
sed 's/\x1b\[[0-9;]*m//g' /tmp/agent_10002.log 2>/dev/null | grep -av '^[0-9A-F]\{4\}:' | tail -n 10
echo "=== agent 10001 (camera) log tail"
sed 's/\x1b\[[0-9;]*m//g' /tmp/agent_10001.log 2>/dev/null | grep -av '^[0-9A-F]\{4\}:' | tail -n 6
echo "=== ros2 node list"
timeout 8 ros2 node list --no-daemon 2>&1
echo "=== ros2 topic list -t"
timeout 8 ros2 topic list -t --no-daemon 2>&1
if [ -n "$1" ]; then
  echo "=== topic hz $1 (6 s)"
  timeout 6 ros2 topic hz "$1" 2>&1 | tail -n 8
fi

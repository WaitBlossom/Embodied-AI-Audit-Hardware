#!/bin/bash
# 在 WSL 里启动 micro-ROS agent（UDP）：
#   10001 -> ROS-WiFi 相机模块（经 Windows 中转源端口 42001 / WSL 9999 demux）
#   10002 -> MicroROS-V2 控制板（经 Windows 中转源端口 42002 / WSL 9999 demux）
# 两个 agent 共用 ROS_DOMAIN_ID=20（亚博 V2 固件/相机默认域）。
# 覆盖 ~/.bashrc 里的 ROS_DOMAIN_ID=0。
set +u
source /opt/ros/humble/setup.bash
source /home/lr/microros_ws/install/setup.bash

export ROS_DOMAIN_ID=20
AGENT=/home/lr/microros_ws/install/micro_ros_agent/lib/micro_ros_agent/micro_ros_agent
PORTS="${PORTS:-10001 10002}"

for p in $(pgrep -f 'micro[_-]ros[_-]agent .*udp4'); do kill "$p" 2>/dev/null; done
sleep 1

for port in $PORTS; do
  log="/tmp/agent_${port}.log"
  : > "$log"
  setsid nohup "$AGENT" udp4 --port "$port" -v3 >> "$log" 2>&1 < /dev/null &
  echo "started agent udp4 --port $port (ROS_DOMAIN_ID=$ROS_DOMAIN_ID) log=$log"
done
sleep 2
for port in $PORTS; do
  ss -lun | grep -q ":$port\b" || echo "[!] no UDP listener on $port"
done

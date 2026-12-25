#!/bin/bash
# 守护 micro-ROS agent（10001 相机 / 10002 板子），崩了自动拉起。
#
# 注意：相机 agent 崩后，相机模块仍需断电重上电（它留旧会话不会自连）；
# 本脚本只保证 agent 进程存活，避免 demux 一直往死 agent 发包。
#
# 用法（WSL 里跑）：
#   setsid nohup bash /mnt/d/ClaudeCode/projects/ProLab/scripts/agent_watchdog2.sh \
#       > /tmp/agent_watchdog2.out 2>&1 < /dev/null &
set +u
AGENT=/home/lr/microros_ws/install/micro_ros_agent/lib/micro_ros_agent/micro_ros_agent
source /opt/ros/humble/setup.bash 2>/dev/null
source /home/lr/microros_ws/install/setup.bash 2>/dev/null
export ROS_DOMAIN_ID=20
LOG=/tmp/agent_watchdog2.log

watch() {
  local port=$1
  while true; do
    if ! pgrep -f "micro_ros_agent udp4 --port ${port}" >/dev/null 2>&1; then
      echo "[$(date '+%F %T')] agent ${port} 不在，拉起" >> "$LOG"
      setsid nohup "$AGENT" udp4 --port "$port" -v3 >> "/tmp/agent_${port}.log" 2>&1 < /dev/null &
    fi
    sleep 5
  done
}

echo "[$(date '+%F %T')] watchdog 启动，守护 10001/10002" >> "$LOG"
watch 10001 &
watch 10002 &
wait

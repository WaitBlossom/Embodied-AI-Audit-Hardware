#!/bin/bash
# agent_watchdog.sh —— 看门狗：micro-ROS agent 被坏包打崩(BadParamException)后 1~2 秒自动重拉
set +u
source /opt/ros/humble/setup.bash
source /home/lr/microros_ws/install/setup.bash
export ROS_DOMAIN_ID=20
AGENT=/home/lr/microros_ws/install/micro_ros_agent/lib/micro_ros_agent/micro_ros_agent
PROFILE=/home/lr/ProjectLab/realcar/fastdds_udp_only.xml
while true; do
  if ! pgrep -f 'micro_ros_agent udp4 --port 10001' >/dev/null; then
    echo "[watchdog $(date +%T)] restart agent 10001 (camera)"
    setsid nohup "$AGENT" udp4 --port 10001 -v3 >> /tmp/agent_10001.log 2>&1 < /dev/null &
  fi
  if ! pgrep -f 'micro_ros_agent udp4 --port 10002' >/dev/null; then
    echo "[watchdog $(date +%T)] restart agent 10002 (board)"
    FASTRTPS_DEFAULT_PROFILES_FILE="$PROFILE" setsid nohup "$AGENT" udp4 --port 10002 -v3 >> /tmp/agent_10002.log 2>&1 < /dev/null &
  fi
  sleep 1
done

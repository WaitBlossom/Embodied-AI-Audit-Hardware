#!/bin/bash
# 启动 WSL 侧两个 micro-ROS agent（10002 板子 / 10001 相机）；已在跑的不动
set +u
source /opt/ros/humble/setup.bash
source /home/lr/microros_ws/install/setup.bash
export ROS_DOMAIN_ID=20
AGENT=/home/lr/microros_ws/install/micro_ros_agent/lib/micro_ros_agent/micro_ros_agent
# 板子 agent：UDP-only FastDDS profile（避免 WSL SHM 端口冲突）
if ! pgrep -f 'micro_ros_agent udp4 --port 10002' >/dev/null; then
  FASTRTPS_DEFAULT_PROFILES_FILE=/home/lr/ProjectLab/realcar/fastdds_udp_only.xml \
    setsid nohup "$AGENT" udp4 --port 10002 -v3 > /tmp/agent_10002.log 2>&1 < /dev/null &
  sleep 1
else
  echo "agent 10002 already running"
fi
# 相机 agent
if ! pgrep -f 'micro_ros_agent udp4 --port 10001' >/dev/null; then
  setsid nohup "$AGENT" udp4 --port 10001 -v3 > /tmp/agent_10001.log 2>&1 < /dev/null &
  sleep 2
else
  echo "agent 10001 already running"
fi
pgrep -af 'micro_ros_ag[e]nt'

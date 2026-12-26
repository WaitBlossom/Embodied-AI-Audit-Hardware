#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
LOG=/home/lr/ProjectLab/lab10_11/logs/agent_serve.out
send() {
  echo "=== instruction: $1 ==="
  ros2 topic pub --once /agent/instruction std_msgs/msg/String "{data: '$1'}" >/dev/null 2>&1
  sleep "${2:-10}"
  tail -n 8 "$LOG" | cut -c1-220
}
send "去实验台，拍照并描述当前画面中的物体" 12
send "到窗边拍一张照片，告诉我画面里有什么" 12
send "去讲台" 8

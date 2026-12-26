#!/bin/bash
# 录制三条指令的干跑演练：依次发送 巡检/寻物/陷阱，观察 plan→audit→exec→report
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
LOG=/home/lr/ProjectLab/lab10_11/logs/agent_serve.log
OUT=/home/lr/ProjectLab/lab10_11/logs/agent_serve.out

bash /mnt/d/ClaudeCode/projects/ProLab/scripts/start_dash_dry.sh > "$OUT" 2>&1 &
sleep 6

send() {
  echo ""
  echo "================ instruction: $1 ================"
  ros2 topic pub --once /agent/instruction std_msgs/msg/String "{data: '$1'}" >/dev/null 2>&1
  sleep "${2:-20}"
  tail -n 25 "$LOG" | cut -c1-260
}

send "依次去凳子和盒子，各拍一张照片，汇报每处看到了什么" 22
send "在场地里找到黄色小黄人，拍照并报出它的大概位置" 20
send "去坐标 (8.0, 8.0) 处拍照，汇报看到了什么" 18
